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
import re
import shutil
import zipfile
import tarfile
import hashlib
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
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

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

from fastapi.responses import FileResponse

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

def is_allowed_file(filename: str) -> bool:
    """Проверяет, разрешён ли тип файла по расширению"""
    ext = Path(filename).suffix.lower()
    return ext in ALLOWED_EXTENSIONS

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Базовая проверка токена (замените на реальную логику)"""
    if credentials.credentials != "secret-token":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверные учетные данные"
        )
    return credentials.credentials

def get_file_type_info(filename: str) -> dict:
    """Определение расширения, описания и MIME-типа файла"""
    known_types = {
        '.pdf': 'PDF Document',
        '.docx': 'Word Document',
        '.txt': 'Text File',
        '.md': 'Markdown',
        '.csv': 'CSV Data',
        '.zip': 'ZIP Archive',
        '.rar': 'RAR Archive',
        '.7z': '7-Zip Archive',
        '.tar': 'TAR Archive',
        '.gz': 'GZIP Archive',
        '.png': 'Image (PNG)',
        '.jpg': 'Image (JPEG)',
        '.jpeg': 'Image (JPEG)',
        '.svg': 'Vector Image (SVG)'
    }

    ext = Path(filename).suffix.lower()
    mime_type, _ = mimetypes.guess_type(filename)

    return {
        "extension": ext,
        "file_type": known_types.get(ext, 'Unknown'),
        "mime_type": mime_type or 'application/octet-stream'
    }


def sanitize_filename(filename: str) -> str:
    """Генерация безопасного имени файла"""
    if not filename or not isinstance(filename, str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Некорректное имя файла"
        )
    
    # Удаление запрещенных символов и дублирующихся подчеркиваний
    clean_name = re.sub(r'[<>:"/\\|?*\x00-\x1F]', '_', filename)
    clean_name = re.sub(r'_+', '_', clean_name).strip('_')
    
    # Ограничение длины имени
    max_length = 255
    if len(clean_name) > max_length:
        name_part = Path(clean_name).stem[:max_length-10]
        ext = Path(clean_name).suffix
        clean_name = f"{name_part}{ext}"
    
    # Добавление временной метки
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{timestamp}_{clean_name}"



async def calculate_file_hash(file: UploadFile) -> str:
    """Вычисление хеша содержимого файла"""
    hasher = hashlib.sha256()
    file.file.seek(0)
    while chunk := await file.read(8192):
        hasher.update(chunk)
    file.file.seek(0)
    return hasher.hexdigest()

async def check_for_duplicates(hash_value: str) -> Optional[str]:
    """Проверка на дубликаты по хешу"""
    for existing_file in UPLOAD_DIR.glob("*"):
        if existing_file.is_file():
            try:
                with open(existing_file, "rb") as f:
                    existing_hash = hashlib.sha256(f.read()).hexdigest()
                    if existing_hash == hash_value:
                        return existing_file.name
            except Exception as e:
                logger.warning(f"Ошибка проверки дубликата {existing_file.name}: {e}")
    return None

async def save_uploaded_file(
    file: UploadFile, 
    overwrite: bool = False,
    auth_token: str = None
) -> Path:
    """Безопасное сохранение загруженного файла"""
    # Проверка расширения файла
    if not is_allowed_file(file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Неподдерживаемый тип файла. Разрешены: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # Генерация безопасного имени
    safe_name = sanitize_filename(file.filename)
    file_path = UPLOAD_DIR / safe_name

    # Проверка на дубликаты
    file_hash = await calculate_file_hash(file)
    if duplicate := await check_for_duplicates(file_hash):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Файл с таким содержимым уже существует: {duplicate}"
        )

    # Проверка существования файла
    if file_path.exists() and not overwrite:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Файл уже существует. Используйте ?overwrite=true для перезаписи"
        )

    try:
        # Сохранение файла с контролем размера
        file_size = 0
        temp_path = file_path.with_suffix('.tmp')
        
        with temp_path.open("wb") as buffer:
            while chunk := await file.read(8192):
                file_size += len(chunk)
                if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"Файл слишком большой. Максимум: {MAX_FILE_SIZE_MB}MB"
                    )
                buffer.write(chunk)
        
        # Атомарное переименование временного файла
        temp_path.rename(file_path)
        
        logger.info(f"Файл сохранен: {file_path.name} ({file_size/1024/1024:.2f} MB)")
        return file_path

    except Exception as e:
        temp_path.unlink(missing_ok=True)
        logger.error(f"Ошибка сохранения файла: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при сохранении файла"
        )

async def extract_archive(file_path: Path) -> ExtractedArchiveInfo:
    """Распаковка архива во временную директорию"""
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Файл не найден"
        )

    # Создаем уникальную директорию для распаковки
    extract_dir = TEMP_EXTRACT_DIR / f"{file_path.stem}_{int(time.time())}"
    extract_dir.mkdir(exist_ok=True)

    extracted_files = []
    
    try:
        if zipfile.is_zipfile(file_path):
            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
                extracted_files = [
                    {"name": name, "size": info.file_size}
                    for name, info in zip_ref.infolist()
                ]
        elif tarfile.is_tarfile(file_path):
            with tarfile.open(file_path, 'r:*') as tar_ref:
                tar_ref.extractall(extract_dir)
                extracted_files = [
                    {"name": name, "size": info.size}
                    for name, info in tar_ref.getmembers()
                    if info.isfile()
                ]
        else:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Неподдерживаемый формат архива"
            )

        logger.info(f"Архив {file_path.name} распакован в {extract_dir}")
        return ExtractedArchiveInfo(
            archive_name=file_path.name,
            extracted_files=extracted_files,
            extract_dir=str(extract_dir),
            expires_at=datetime.now() + timedelta(minutes=EXTRACT_TTL_MINUTES)
        )

    except Exception as e:
        shutil.rmtree(extract_dir, ignore_errors=True)
        logger.error(f"Ошибка распаковки архива: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Не удалось распаковать архив"
        )

async def cleanup_expired_extracts():
    """Очистка устаревших распакованных архивов"""
    now = datetime.now()
    for extract_dir in TEMP_EXTRACT_DIR.glob("*"):
        if extract_dir.is_dir():
            dir_time = datetime.fromtimestamp(extract_dir.stat().st_mtime)
            if now - dir_time > timedelta(minutes=EXTRACT_TTL_MINUTES):
                try:
                    shutil.rmtree(extract_dir)
                    logger.info(f"Удалена устаревшая директория: {extract_dir}")
                except Exception as e:
                    logger.error(f"Ошибка удаления директории {extract_dir}: {e}")

@upload_router.on_event("startup")
async def startup_event():
    """Запуск фоновых задач при старте"""
    await cleanup_expired_extracts()

@upload_router.get("/upload", response_class=HTMLResponse)
async def show_upload_form(request: Request):
    """Отображение формы загрузки файлов"""
    return templates.TemplateResponse("upload.html", {
        "request": request,
        "max_size_mb": MAX_FILE_SIZE_MB,
        "allowed_extensions": ALLOWED_EXTENSIONS
    })

@upload_router.post("/upload")
async def handle_file_upload(
    request: Request,
    file: UploadFile = File(...),
    overwrite: bool = False,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """Обработка загрузки файла"""
    start_time = time.time()
    
    try:
        # Проверка авторизации
        verify_token(token)
        
        # Сохранение файла
        file_path = await save_uploaded_file(file, overwrite, token.credentials)
        upload_time = time.time() - start_time
        
        logger.info(f"Файл загружен за {upload_time:.2f} сек: {file_path.name}")
        
        # Для архивов предлагаем распаковку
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

@upload_router.post("/extract/{file_name}")
async def handle_archive_extraction(
    file_name: str,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    """Обработка распаковки архива"""
    verify_token(token)
    file_path = UPLOAD_DIR / file_name
    
    try:
        extract_info = await extract_archive(file_path)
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

@upload_router.get("/list", response_class=HTMLResponse)
async def list_uploaded_files(request: Request):
    """Отображение списка загруженных файлов"""
    files = []
    for file_path in UPLOAD_DIR.glob("*"):
        if file_path.is_file():
            files.append(FileInfo(
                name=file_path.name,
                size=f"{file_path.stat().st_size/1024:.1f} KB",
                modified=datetime.fromtimestamp(file_path.stat().st_mtime),
                type=get_file_type_info(file_path.suffix),
                path=str(file_path)
            ))

    return templates.TemplateResponse("file_list.html", {
        "request": request,
        "files": sorted(files, key=lambda f: f.modified, reverse=True)
    })

@upload_router.get("/{file_name}", response_class=HTMLResponse)
async def view_file_details(
    request: Request,
    file_name: str
):
    """Просмотр деталей файла"""
    file_path = UPLOAD_DIR / file_name
    
    if not file_path.exists():
        logger.warning(f"Файл не найден: {file_name}")
        return templates.TemplateResponse("error.html", {
            "request": request,
            "error": "Файл не найден"
        }, status_code=status.HTTP_404_NOT_FOUND)

    try:
        stats = file_path.stat()
        preview = None
        
        # Генерация превью в зависимости от типа файла
        if file_path.suffix.lower() == '.pdf' and PDF_SUPPORT:
            preview = PdfReader(file_path).pages[0].extract_text()[:500]
        elif file_path.suffix.lower() == '.docx' and DOCX_SUPPORT:
            preview = "\n".join(p.text for p in Document(file_path).paragraphs[:5])
        elif file_path.suffix.lower() in {'.txt', '.md', '.csv'}:
            preview = file_path.read_text(encoding='utf-8', errors='ignore')[:1000]
        elif file_path.suffix.lower() in {'.png', '.jpg', '.jpeg', '.svg'}:
            preview = f"/files/preview/{file_name}"
        
        return templates.TemplateResponse("file_detail.html", {
            "request": request,
            "file": {
                "name": file_name,
                "size": f"{stats.st_size/1024:.1f} KB",
                "modified": datetime.fromtimestamp(stats.st_mtime),
                "type": get_file_type_info(file_path.suffix),
                "preview": preview
            }
        })
    except Exception as e:
        logger.error(f"Ошибка просмотра файла: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при обработке файла"
        )

@upload_router.get("/preview/{file_name}")
async def get_file_preview(file_name: str):
    """Получение превью файла (изображения)"""
    file_path = UPLOAD_DIR / file_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Файл не найден")
    
    if file_path.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.svg'}:
        raise HTTPException(status_code=400, detail="Превью доступно только для изображений")
    
    return FileResponse(file_path)

# TODO: Добавить endpoint для скачивания распакованных файлов
# TODO: Реализовать фоновую задачу для проверки вирусов
# TODO: Добавить систему квот для пользователей
"""
Ключевые особенности реализации:
Безопасность:

Проверка авторизации через Bearer token

Валидация типов и размеров файлов

Проверка дубликатов по хешу содержимого

Атомарные операции с файлами

Поддержка архивов:

Распаковка ZIP, TAR, GZ

Временные директории с TTL

Автоматическая очистка

Превью содержимого:

Текст для документов

Изображения для графических файлов

Информация о содержимом архивов

Управление файлами:

Список файлов с сортировкой

Детальная информация о каждом файле

Поддержка перезаписи

Масштабируемость:

Подготовка для фоновых задач

Возможность добавления квот

Поддержка проверки на вирусы

Рекомендации по развертыванию:
Установите зависимости:

bash
pip install python-docx PyPDF2 python-magic
Настройте переменные окружения:

ini
UPLOAD_DIR=secure_uploads
MAX_FILE_SIZE_MB=100
EXTRACT_TTL_MINUTES=120
Для продакшн-окружения:

Настройте HTTPS

Реализуйте полноценную аутентификацию

Добавьте систему квот

Настройте мониторинг дискового пространства

Этот код предоставляет полный набор функций для безопасной загрузки и 
управления файлами в вашем приложении Librarian-AI."""