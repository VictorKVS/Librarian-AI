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
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass
from fastapi import (
    APIRouter, UploadFile, File, Request, 
    HTTPException, status, Depends, Form, Query
)
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from core.tools.archive_extractors import extract_archive, ExtractedArchiveInfo
from core.tools.async_tasks import process_upload_async
from core.tools.metrics import record_upload_metrics
from auth.dependencies import verify_token

# Инициализация роутера
upload_router = APIRouter(tags=["Файлы"], prefix="/files")

# Шаблоны
templates = Jinja2Templates(directory="web/templates")

# Директории
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
UPLOAD_DIR.mkdir(exist_ok=True, parents=True)
TEMP_EXTRACT_DIR = UPLOAD_DIR / "temp_extracted"
TEMP_EXTRACT_DIR.mkdir(exist_ok=True)

# Настройки
ALLOWED_EXTENSIONS = {'.txt', '.pdf', '.docx', '.md', '.csv', '.zip', '.rar', '.7z', '.tar', '.gz', '.png', '.jpg', '.jpeg', '.svg'}
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 50))
EXTRACT_TTL_MINUTES = int(os.getenv("EXTRACT_TTL_MINUTES", 60))

# Аутентификация
security = HTTPBearer()
logger = logging.getLogger(__name__)

# PDF/DOCX поддержка
try:
    from PyPDF2 import PdfReader
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

try:
    from docx import Document
    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False

@dataclass
class FileInfo:
    name: str
    size: str
    modified: datetime
    type: str
    path: str

upload_progress = {}

@upload_router.get("/upload", response_class=HTMLResponse)
async def show_upload_form(request: Request):
    return templates.TemplateResponse("upload.html", {
        "request": request,
        "max_size_mb": MAX_FILE_SIZE_MB,
        "allowed_extensions": ALLOWED_EXTENSIONS
    })

@upload_router.post("/upload", response_class=RedirectResponse)
async def handle_file_upload(
    request: Request,
    file: UploadFile = File(...),
    overwrite: bool = False,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    verify_token(token)
    from core.tools.file_utils import sanitize_filename, calculate_file_hash, check_for_duplicates
    file_path = await save_uploaded_file(file, overwrite, token.credentials)
    if file_path.suffix.lower() in {'.zip', '.rar', '.7z', '.tar', '.gz'}:
        return JSONResponse({
            "message": "Файл успешно загружен",
            "file": file_path.name,
            "suggest_extract": True,
            "extract_url": f"/files/extract/{file_path.name}"
        })
    return RedirectResponse(url=f"/files/{file_path.name}", status_code=303)

@upload_router.post("/extract/{file_name}")
async def handle_archive_extraction(
    file_name: str,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """Обработка распаковки архива"""
    verify_token(token)
    file_path = UPLOAD_DIR / file_name
    try:
        extract_info = await extract_archive(file_path, TEMP_EXTRACT_DIR)
        return {
            "status": "success",
            "archive": extract_info.archive_name,
            "extracted_files": extract_info.extracted_files,
            "extract_dir": extract_info.extract_dir,
            "expires_at": extract_info.expires_at.isoformat()
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Ошибка распаковки: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при распаковке архива"
        )

@upload_router.post("/upload/progress")
async def upload_with_progress(
    request: Request,
    file: UploadFile = File(...),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    verify_token(token)
    import uuid
    upload_id = str(uuid.uuid4())
    upload_progress[upload_id] = {"filename": file.filename, "uploaded_bytes": 0, "status": "uploading"}
    import asyncio
    asyncio.create_task(process_upload_async(file, upload_id, token.credentials))
    return JSONResponse({"upload_id": upload_id, "progress_url": f"/files/upload/progress/{upload_id}"})

@upload_router.get("/upload/progress/{upload_id}")
async def get_upload_progress(upload_id: str):
    if upload_id not in upload_progress:
        raise HTTPException(status_code=404, detail="Загрузка не найдена")
    return JSONResponse(upload_progress[upload_id])

@upload_router.get("/list", response_class=HTMLResponse)
async def list_uploaded_files(
    request: Request,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, le=100)
):
    all_files = [f for f in UPLOAD_DIR.glob("*") if f.is_file()]
    start = (page - 1) * per_page
    files = all_files[start:start + per_page]
    file_infos = [FileInfo(name=f.name, size=f"{f.stat().st_size/1024:.1f} KB", modified=datetime.fromtimestamp(f.stat().st_mtime), type=f.suffix, path=str(f)) for f in files]
    return templates.TemplateResponse("file_list.html", {"request": request, "files": file_infos})

@upload_router.get("/{file_name}", response_class=HTMLResponse)
async def view_file_details(request: Request, file_name: str):
    file_path = UPLOAD_DIR / file_name
    if not file_path.exists():
        return templates.TemplateResponse("error.html", {"request": request, "error": "Файл не найден"}, status_code=404)
    preview = None
    if file_path.suffix.lower() == '.pdf' and PDF_SUPPORT:
        preview = PdfReader(file_path).pages[0].extract_text()[:500]
    elif file_path.suffix.lower() == '.docx' and DOCX_SUPPORT:
        preview = "\n".join(p.text for p in Document(file_path).paragraphs[:5])
    elif file_path.suffix.lower() in {'.txt', '.md', '.csv'}:
        preview = file_path.read_text(encoding='utf-8', errors='ignore')[:1000]
    elif file_path.suffix.lower() in {'.png', '.jpg', '.jpeg', '.svg'}:
        preview = f"/files/preview/{file_name}"
    return templates.TemplateResponse("file_detail.html", {"request": request, "file": {"name": file_name, "preview": preview}})

@upload_router.get("/preview/{file_name}")
async def get_file_preview(file_name: str):
    file_path = UPLOAD_DIR / file_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Файл не найден")
    return FileResponse(file_path)
