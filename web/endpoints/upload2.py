# web/endpoints/upload.py

"""
📄 Модуль загрузки и управления файлами для Librarian-AI

🔧 Основные функции:
- Безопасная загрузка файлов с валидацией
- Проверка дубликатов по хешу содержимого
- Поддержка различных форматов документов, изображений и архивов
- Распаковка архивов (zip, rar, 7z, tar, gz)
- Предпросмотр содержимого файлов и изображений  
- Автоудаление временных директорий
- Авторизация пользователей
- Подробное логирование операций
"""

import os
import time
import logging
import mimetypes
from typing import Optional, List, Dict
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass

from fastapi import (
    APIRouter, UploadFile, File, Request, 
    HTTPException, status, Depends
)
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from utils.file_utils import sanitize_filename, calculate_file_hash, check_for_duplicates
from tools.archive_extractors import extract_archive
from tools.async_tasks import process_upload_async
from utils.metrics import record_upload_metrics
from auth.dependencies import verify_token

# Проверка зависимостей
try:
    from PyPDF2 import PdfReader
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    logging.warning("PyPDF2 не установлен, поддержка PDF отключена")

try:
    from docx import Document
    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False
    logging.warning("python-docx не установлен, поддержка DOCX отключена")

# Инициализация роутера
upload_router = APIRouter(
    tags=["Файлы"],
    prefix="/files"
)

# Настройка шаблонов
templates = Jinja2Templates(directory="web/templates")

# Конфигурация для S3/MinIO
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local")  # local, s3, minio

class StorageBackend:
    async def save_file(self, file_path: Path, destination: str) -> str:
        raise NotImplementedError

    async def get_file(self, file_id: str) -> Path:
        raise NotImplementedError

class LocalStorage(StorageBackend):
    async def save_file(self, file_path: Path, destination: str) -> str:
        # Локальное сохранение
        return str(file_path)

    async def get_file(self, file_id: str) -> Path:
        return Path(file_id)

storage = LocalStorage() if STORAGE_BACKEND == "local" else S3Storage()

# Конфигурация
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
UPLOAD_DIR.mkdir(exist_ok=True, parents=True)

TEMP_EXTRACT_DIR = UPLOAD_DIR / "temp_extracted"
TEMP_EXTRACT_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {
    '.txt', '.pdf', '.docx', '.md', '.csv',
    '.zip', '.rar', '.7z', '.tar', '.gz',
    '.png', '.jpg', '.jpeg', '.svg'
}
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 50))
EXTRACT_TTL_MINUTES = int(os.getenv("EXTRACT_TTL_MINUTES", 60))

# Аутентификация
security = HTTPBearer()

# Логирование
logger = logging.getLogger(__name__)

@dataclass
class FileInfo:
    name: str
    size: str
    modified: datetime
    type: str
    path: str

@dataclass
class ExtractedArchiveInfo:
    archive_name: str
    extracted_files: List[Dict]
    extract_dir: str
    expires_at: datetime

import magic  # python-magic для определения MIME типа по содержимому

def validate_file_content(file_path: Path, expected_extension: str) -> bool:
    """Проверка соответствия MIME типа и расширения файла"""
    mime_type = magic.from_file(str(file_path), mime=True)
    expected_mimes = {
        '.pdf': ['application/pdf'],
        '.docx': ['application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
        '.jpg': ['image/jpeg'],
        '.png': ['image/png']
    }

    allowed_mimes = expected_mimes.get(expected_extension, [])
    return mime_type in allowed_mimes

import asyncio
from concurrent.futures import ThreadPoolExecutor

# Пул потоков для CPU-интенсивных операций
executor = ThreadPoolExecutor(max_workers=4)

async def calculate_file_hash_async(file: UploadFile) -> str:
    """Асинхронное вычисление хеша"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(executor, _calculate_hash_sync, file)

def _calculate_hash_sync(file):
    import hashlib
    hasher = hashlib.sha256()
    file.file.seek(0)
    while chunk := file.read(8192):
        hasher.update(chunk)
    file.file.seek(0)
    return hasher.hexdigest()

from fastapi import Query

@upload_router.get("/list", response_class=HTMLResponse)
async def list_uploaded_files(
    request: Request,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, le=100)
):
    all_files = [f for f in UPLOAD_DIR.glob("*") if f.is_file()]
    total_files = len(all_files)
    total_pages = (total_files + per_page - 1) // per_page

    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_files = all_files[start_idx:end_idx]

    files = []
    for file_path in paginated_files:
        files.append(FileInfo(
            name=file_path.name,
            size=f"{file_path.stat().st_size/1024:.1f} KB",
            modified=datetime.fromtimestamp(file_path.stat().st_mtime),
            type=get_file_type_info(file_path.suffix),
            path=str(file_path)
        ))

    return templates.TemplateResponse("file_list.html", {
        "request": request,
        "files": sorted(files, key=lambda f: f.modified, reverse=True),
        "pagination": {
            "current_page": page,
            "total_pages": total_pages,
            "per_page": per_page,
            "total_files": total_files
        }
    })

import uuid

upload_progress = {}

@upload_router.post("/upload/progress")
async def upload_with_progress(
    request: Request,
    file: UploadFile = File(...),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """Загрузка с отслеживанием прогресса"""
    verify_token(token)

    upload_id = str(uuid.uuid4())

    upload_progress[upload_id] = {
        "filename": file.filename,
        "uploaded_bytes": 0,
        "total_bytes": getattr(file, 'size', 0),
        "status": "uploading"
    }

    asyncio.create_task(process_upload_async(file, upload_id, token.credentials))

    return JSONResponse({
        "upload_id": upload_id,
        "message": "Загрузка начата",
        "progress_url": f"/files/upload/progress/{{upload_id}}"
    })

@upload_router.get("/stats")
async def get_upload_stats(token: HTTPAuthorizationCredentials = Depends(security)):
    """Получение статистики загрузок"""
    verify_token(token)

    total_files = 0
    total_size = 0
    file_types = {}

    for file_path in UPLOAD_DIR.glob("*"):
        if file_path.is_file():
            total_files += 1
            size = file_path.stat().st_size
            total_size += size

            ext = file_path.suffix.lower()
            file_types[ext] = file_types.get(ext, 0) + 1

    return JSONResponse({
        "total_files": total_files,
        "total_size_mb": round(total_size / (1024 * 1024), 2),
        "file_types": file_types,
        "storage_used_percent": round((total_size / (10 * 1024 * 1024 * 1024)) * 100, 2)  # Для 10GB диска
    })

@upload_router.post("/upload/chunk")
async def upload_chunk(
    chunk: UploadFile = File(...),
    upload_id: str = Form(...),
    chunk_index: int = Form(...),
    total_chunks: int = Form(...),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """Загрузка файла по частям"""
    verify_token(token)

    chunk_dir = UPLOAD_DIR / "chunks" / upload_id
    chunk_dir.mkdir(exist_ok=True, parents=True)

    chunk_path = chunk_dir / f"chunk_{chunk_index}"
    with chunk_path.open("wb") as f:
        shutil.copyfileobj(chunk.file, f)

    if len(list(chunk_dir.glob("chunk_*"))) == total_chunks:
        await assemble_file(chunk_dir, upload_id)
        return JSONResponse({"status": "completed", "file_id": upload_id})

    return JSONResponse({"status": "chunk_uploaded", "chunk_index": chunk_index})

from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    reraise=True
)
async def save_uploaded_file_with_retry(file: UploadFile, **kwargs) -> Path:
    """Сохранение файла с автоматическими повторными попытками"""
    return await save_uploaded_file(file, **kwargs)

import time
from functools import wraps

def log_operation(operation_name: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                logger.info(f"{operation_name} completed in {duration:.2f}s")
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(f"{operation_name} failed after {duration:.2f}s: {str(e)}")
                raise
        return wrapper
    return decorator

@upload_router.post("/upload")
@log_operation("File Upload")
@log_operation("File Upload")
async def handle_file_upload(
    request: Request,
    file: UploadFile = File(...),
    overwrite: bool = False,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    start_time = time.time()

    try:
        verify_token(token)
        file_path = await save_uploaded_file(file, overwrite, token.credentials)
        upload_time = time.time() - start_time

        logger.info(f"Файл загружен за {upload_time:.2f} сек: {file_path.name}")

        if file_path.suffix.lower() in {'.zip', '.rar', '.7z', '.tar', '.gz'}:
            return JSONResponse({
                "message": "Файл успешно загружен",
                "file": file_path.name,
                "suggest_extract": True,
                "extract_url": f"/files/extract/{file_path.name}"
            })

        return RedirectResponse(
            url=f"/files/{file_path.name}",
            status_code=status.HTTP_303_SEE_OTHER
        )

    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Неожиданная ошибка: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Внутренняя ошибка сервера"
        )
# ... остальной код модуля ...
