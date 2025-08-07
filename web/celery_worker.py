# celery_worker.py — задачи Celery для фоновой обработки в Librarian-AI.
"""
📥 background_upload — загрузка файла в фоне
🛡  background_scan — антивирусная проверка через ClamAV
📦 background_extract — распаковка архива
🔍 background_check_duplicate — проверка дубликатов
🔗 Использует upload_module (upload.py) и переменные окружения

Запуск:
    celery -A celery_worker.celery_app worker --loglevel=info --pool=gevent

Требует:
- Redis (или другой брокер)
- ClamAV с включённым clamd
- celery[redis] и gevent (для асинхронных задач)
"""

import os
import logging
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any
import pyclamd
import hashlib
from celery import Celery

try:
    from upload import (
        save_uploaded_file,
        extract_archive,
        check_for_duplicates,
        calculate_file_hash,
        cleanup_expired_extracts,
        UPLOAD_DIR,
        TEMP_EXTRACT_DIR
    )
    UPLOAD_MODULE_AVAILABLE = True
except ImportError as e:
    logging.error(f"Не удалось импортировать upload_module: {e}")
    UPLOAD_MODULE_AVAILABLE = False
    UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
    TEMP_EXTRACT_DIR = UPLOAD_DIR / "temp_extracted"
    UPLOAD_DIR.mkdir(exist_ok=True, parents=True)
    TEMP_EXTRACT_DIR.mkdir(exist_ok=True)

celery_app = Celery(
    'librarian_tasks',
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
    set_as_current=False
)

celery_app.conf.update(
    worker_pool='gevent',
    task_soft_time_limit=300,
    task_time_limit=600,
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)


def get_clamav_client() -> Optional[pyclamd.ClamdUnixSocket]:
    try:
        cd = pyclamd.ClamdUnixSocket()
        if cd.ping():
            logger.info("Подключено к ClamAV через Unix Socket")
            return cd
    except Exception as e1:
        logger.warning(f"Не удалось подключиться к ClamAV через Unix Socket: {e1}")
        try:
            cd = pyclamd.ClamdNetworkSocket()
            if cd.ping():
                logger.info("Подключено к ClamAV через Network Socket")
                return cd
        except Exception as e2:
            logger.error(f"Не удалось подключиться к ClamAV через Network Socket: {e2}")
    logger.error("ClamAV недоступен")
    return None


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
async def background_upload(self, temp_file_path_str: str, original_filename: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if not UPLOAD_MODULE_AVAILABLE:
        return {"status": "error", "error": "Upload module not available"}
    temp_file_path = Path(temp_file_path_str)
    if not temp_file_path.exists():
        return {"status": "error", "error": "Temporary file not found"}
    try:
        safe_name = original_filename
        final_path = UPLOAD_DIR / safe_name
        temp_file_path.rename(final_path)
        return {"status": "success", "file_path": str(final_path), "filename": original_filename}
    except Exception as exc:
        if 'final_path' in locals() and final_path.exists():
            final_path.unlink(missing_ok=True)
        if self.request.retries < self.max_retries:
            if any(term in str(exc).lower() for term in ["disk", "timeout", "temporary", "network"]):
                raise self.retry(exc=exc)
        return {"status": "error", "error": str(exc), "filename": original_filename}


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30)
def background_scan(self, file_path_str: str) -> Dict[str, Any]:
    file_path = Path(file_path_str)
    if not file_path.exists():
        return {"status": "error", "error": "File not found", "file_path": file_path_str}
    try:
        cd = get_clamav_client()
        if not cd:
            return {"status": "error", "error": "ClamAV недоступен", "file_path": file_path_str}
        max_scan_size = int(os.getenv("MAX_SCAN_SIZE_MB", 100)) * 1024 * 1024
        if file_path.stat().st_size > max_scan_size:
            return {"status": "skipped", "reason": "file_too_large", "file_path": file_path_str}
        result = cd.scan_file(str(file_path))
        if result:
            threat_info = result.get(str(file_path))
            if threat_info:
                status, virus_name = threat_info
                return {"status": "infected", "virus_name": virus_name, "file_path": file_path_str}
        return {"status": "clean", "file_path": file_path_str}
    except Exception as exc:
        if self.request.retries < self.max_retries:
            if any(term in str(exc).lower() for term in ["connection", "timeout", "ping"]):
                raise self.retry(exc=exc)
        return {"status": "error", "error": str(exc), "file_path": file_path_str}


@celery_app.task(bind=True, max_retries=1, default_retry_delay=30)
async def background_extract(self, archive_file_path_str: str) -> Dict[str, Any]:
    if not UPLOAD_MODULE_AVAILABLE:
        return {"status": "error", "error": "Upload module not available for extraction"}
    archive_path = Path(archive_file_path_str)
    if not archive_path.exists():
        return {"status": "error", "error": "Archive file not found"}
    try:
        extract_info = await extract_archive(archive_path)
        return {
            "status": "success",
            "archive_name": extract_info.archive_name,
            "extracted_files_count": len(extract_info.extracted_files),
            "extracted_files": extract_info.extracted_files,
            "extract_dir": extract_info.extract_dir,
            "expires_at": extract_info.expires_at.isoformat()
        }
    except Exception as exc:
        if self.request.retries < self.max_retries:
            if any(term in str(exc).lower() for term in ["disk", "timeout", "temporary", "memory"]):
                raise self.retry(exc=exc)
        return {"status": "error", "error": str(exc), "archive_name": archive_path.name}


@celery_app.task(bind=True, max_retries=1)
async def background_check_duplicate(self, file_path_str: str) -> Dict[str, Any]:
    if not UPLOAD_MODULE_AVAILABLE:
        return {"status": "error", "error": "Upload module not available"}
    file_path = Path(file_path_str)
    if not file_path.exists():
        return {"status": "error", "error": "File not found"}
    try:
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(8192):
                hasher.update(chunk)
        file_hash = hasher.hexdigest()
        duplicate_name = await check_for_duplicates(file_hash)
        if duplicate_name:
            return {"status": "duplicate_found", "original_file": duplicate_name, "checked_file": file_path.name}
        return {"status": "no_duplicate", "checked_file": file_path.name}
    except Exception as exc:
        return {"status": "error", "error": str(exc), "checked_file": file_path.name}


@celery_app.task
def cleanup_expired_extracts_task() -> Dict[str, Any]:
    try:
        cleanup_expired_extracts()
        return {"status": "completed"}
    except Exception as e:
        return {"status": "error", "error": str(e)}
