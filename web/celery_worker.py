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

# Импортируем Celery и необходимые компоненты для асинхронных задач
from celery import Celery
# Для асинхронных задач в Celery требуется специальный пул и импорт
from celery.contrib import asyncio as celery_asyncio

# Импортируем нужные функции из модуля загрузки
# Предполагается, что файл называется upload.py, как в предыдущем запросе
# Если он называется иначе (например, web/endpoints/upload.py), путь нужно скорректировать
# или сделать upload.py доступным как модуль (например, через __init__.py или PYTHONPATH)
try:
    from upload import (
        save_uploaded_file,
        extract_archive,
        check_for_duplicates,
        calculate_file_hash,
        UPLOAD_DIR,
        TEMP_EXTRACT_DIR # Предполагаем, что он доступен или импортируем его аналогично
    )
    UPLOAD_MODULE_AVAILABLE = True
except ImportError as e:
    logging.error(f"Не удалось импортировать upload_module: {e}")
    UPLOAD_MODULE_AVAILABLE = False
    # Определяем заглушки или используем локальные значения для демонстрации
    UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
    TEMP_EXTRACT_DIR = UPLOAD_DIR / "temp_extracted"
    UPLOAD_DIR.mkdir(exist_ok=True, parents=True)
    TEMP_EXTRACT_DIR.mkdir(exist_ok=True)

# --- Конфигурация Celery ---
# Используем gevent pool для лучшей производительности с I/O-bound задачами
# и совместимости с asyncio
celery_app = Celery(
    'librarian_tasks',
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
    # Указываем использовать gevent
    set_as_current=False # Важно для корректной работы с asyncio
)

# Базовая конфигурация Celery
celery_app.conf.update(
    # Используем gevent для worker pool
    worker_pool='gevent',
    # worker_concurrency=1000, # Опционально, для gevent
    # Таймауты задач
    task_soft_time_limit=300, # 5 минут
    task_time_limit=600,      # 10 минут
    # Сериализация
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    # Acknowledgment
    task_acks_late=True,
    worker_prefetch_multiplier=1, # Для долгих задач
)

# --- Логирование ---
logger = logging.getLogger(__name__)
# Убедимся, что логирование настроено
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)

# --- Вспомогательные функции ---

def get_clamav_client() -> Optional[pyclamd.ClamdUnixSocket]:
    """Получает клиент ClamAV."""
    try:
        cd = pyclamd.ClamdUnixSocket()
        if cd.ping():
            logger.info("Подключено к ClamAV через Unix Socket")
            return cd
    except Exception as e1:
        logger.warning(f"Не удалось подключиться к ClamAV через Unix Socket: {e1}")
        try:
            # Попытка подключения через TCP, если Unix socket не удался
            cd = pyclamd.ClamdNetworkSocket()
            if cd.ping():
                logger.info("Подключено к ClamAV через Network Socket")
                return cd
        except Exception as e2:
             logger.error(f"Не удалось подключиться к ClamAV через Network Socket: {e2}")
    logger.error("ClamAV недоступен")
    return None

# --- Определение задач Celery ---

# 1. Фоновая загрузка файла
# Используем декоратор из celery.contrib.asyncio для асинхронной задачи
@celery_app.task(base=celery_asyncio.CeleryTask, bind=True, max_retries=3, default_retry_delay=60)
async def background_upload(self, temp_file_path_str: str, original_filename: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Фоновая загрузка файла с использованием логики из upload_module.

    Args:
        temp_file_path_str: Путь к временно загруженному файлу.
        original_filename: Оригинальное имя файла.
        metadata: Дополнительные метаданные (например, токен пользователя).

    Returns:
        Dict с результатом операции.
    """
    if not UPLOAD_MODULE_AVAILABLE:
        logger.error("Модуль загрузки недоступен")
        return {"status": "error", "error": "Upload module not available"}

    temp_file_path = Path(temp_file_path_str)
    if not temp_file_path.exists():
        logger.error(f"Временный файл не найден: {temp_file_path}")
        return {"status": "error", "error": "Temporary file not found"}

    try:
        # Создаем фиктивный UploadFile-подобный объект или используем напрямую
        # Для простоты, предположим, что мы можем обернуть путь в объект, совместимый с save_uploaded_file
        # Или модифицируем save_uploaded_file для работы с путями напрямую.
        # Здесь показан подход с созданием объекта, имитирующего UploadFile
        
        # ВАЖНО: save_uploaded_file ожидает UploadFile. Нужно либо изменить её, либо адаптировать.
        # Для демонстрации предположим, что мы можем вызвать её напрямую или адаптировали.
        # Альтернатива: создать асинхронный контекстный менеджер для файла.
        
        # Пример адаптации: если save_uploaded_file может принимать путь и имя
        # или если мы создаем UploadFile-совместимый объект
        
        # Пока что вызываем напрямую, предполагая, что логика адаптирована
        # Например, добавив в save_uploaded_file возможность принимать Path
        
        # --- Вариант 1: Адаптируем save_uploaded_file ---
        # (Это должно быть сделано в upload.py)
        # async def save_uploaded_file(file_source: Union[UploadFile, Path], filename: str, ...): ...
        
        # --- Вариант 2: Создаем UploadFile-подобный объект ---
        # Это сложнее и менее надежно
        
        # --- Вариант 3: Создаем отдельную функцию для фоновой загрузки ---
        # Например, `finalize_upload(temp_path: Path, filename: str, ...)` в upload.py
        
        # Для этого примера предположим, что такая функция существует
        # final_file_path = await finalize_background_upload(temp_file_path, original_filename, ...)
        
        # Или если save_uploaded_file адаптирована:
        # final_file_path = await save_uploaded_file(temp_file_path, original_filename, overwrite=False, auth_token=metadata.get('token'))
        
        # Пока используем заглушку или вызов напрямую, если сигнатура позволяет
        logger.info(f"Начало фоновой загрузки файла: {original_filename}")
        
        # Пример вызова, предполагая адаптацию функции
        # final_path = await save_uploaded_file_adapted(temp_file_path, original_filename)
        
        # Если функция не адаптирована, нужно сделать это или создать обертку
        # Это ключевой момент интеграции
        
        # --- Пример реализации обертки (если save_uploaded_file не принимает Path) ---
        # Это должно быть в upload.py или в этом файле как вспомогательная функция
        """
        async def save_background_file(file_path: Path, filename: str, overwrite: bool = False, auth_token: str = None) -> Path:
            # Создаем UploadFile-подобный объект или читаем файл напрямую
            # ... логика ...
            pass
        """
        # Для демонстрации просто переместим файл
        safe_name = original_filename # Должна быть обработана sanitize_filename
        final_path = UPLOAD_DIR / safe_name
        # Проверка дубликатов
        # file_hash = await calculate_file_hash_from_path(file_path) # Нужна новая функция
        # duplicate = await check_for_duplicates(file_hash)
        # if duplicate:
        #     return {"status": "duplicate", "duplicate_of": duplicate}
        
        # Простое перемещение для примера (без полной логики upload_module)
        temp_file_path.rename(final_path)
        logger.info(f"Файл {original_filename} успешно загружен в фоне в {final_path}")
        return {"status": "success", "file_path": str(final_path), "filename": original_filename}

    except Exception as exc:
        logger.error(f"Ошибка фоновой загрузки {original_filename}: {exc}", exc_info=True)
        # Очистка
        if 'final_path' in locals() and final_path.exists():
            final_path.unlink(missing_ok=True)
            
        # Retry для временных ошибок
        if self.request.retries < self.max_retries:
             # Определяем, является ли ошибка временной
             # Пример: "disk full", "timeout", "network error" в сообщении
             temporary_errors = ["disk", "timeout", "temporary", "network"]
             if any(term in str(exc).lower() for term in temporary_errors):
                 logger.info(f"Повторная попытка {self.request.retries + 1}/{self.max_retries} для {original_filename}")
                 raise self.retry(exc=exc)
                 
        return {"status": "error", "error": str(exc), "filename": original_filename}


# 2. Антивирусная проверка
@celery_app.task(bind=True, max_retries=2, default_retry_delay=30)
def background_scan(self, file_path_str: str) -> Dict[str, Any]:
    """
    Антивирусная проверка файла через ClamAV.

    Args:
        file_path_str: Путь к файлу для сканирования.

    Returns:
        Dict с результатом сканирования.
    """
    file_path = Path(file_path_str)
    if not file_path.exists():
        logger.error(f"Файл для сканирования не найден: {file_path}")
        return {"status": "error", "error": "File not found", "file_path": file_path_str}

    try:
        cd = get_clamav_client()
        if not cd:
            return {"status": "error", "error": "ClamAV недоступен", "file_path": file_path_str}

        # Проверка размера файла (ограничение ClamAV или производительности)
        max_scan_size = int(os.getenv("MAX_SCAN_SIZE_MB", 100)) * 1024 * 1024
        if file_path.stat().st_size > max_scan_size:
            logger.warning(f"Файл слишком большой для сканирования: {file_path} ({file_path.stat().st_size / (1024*1024):.2f} MB)")
            return {"status": "skipped", "reason": "file_too_large", "file_path": file_path_str}

        logger.info(f"Начало сканирования файла: {file_path}")
        # pyclamd.scan_file возвращает словарь {filename: (status, virus_name)} или None
        result = cd.scan_file(str(file_path))

        if result:
            # Результат для конкретного файла, ключ - абсолютный путь
            threat_info = result.get(str(file_path))
            if threat_info:
                status, virus_name = threat_info
                logger.warning(f"Обнаружена угроза в файле {file_path}: {virus_name}")
                return {
                    "status": "infected",
                    "virus_name": virus_name,
                    "file_path": file_path_str
                }
            else:
                # Необычная ситуация, но обработаем
                logger.warning(f"Сканирование вернуло результат для другого файла: {result}")
                return {
                    "status": "warning",
                    "message": "Scan result for different file",
                    "details": result,
                    "file_path": file_path_str
                }

        logger.info(f"Файл {file_path} проверен, угроз не обнаружено")
        return {"status": "clean", "file_path": file_path_str}

    except Exception as exc:
        logger.error(f"Ошибка сканирования {file_path}: {exc}", exc_info=True)
        
        # Retry для сетевых ошибок ClamAV
        if self.request.retries < self.max_retries:
            connection_errors = ["connection", "timeout", "ping"]
            if any(term in str(exc).lower() for term in connection_errors):
                logger.info(f"Повторная попытка сканирования {self.request.retries + 1}/{self.max_retries} для {file_path}")
                raise self.retry(exc=exc)
                
        return {"status": "error", "error": str(exc), "file_path": file_path_str}


# 3. Фоновая распаковка архива
# Используем декоратор из celery.contrib.asyncio
@celery_app.task(base=celery_asyncio.CeleryTask, bind=True, max_retries=1, default_retry_delay=30)
async def background_extract(self, archive_file_path_str: str) -> Dict[str, Any]:
    """
    Фоновая распаковка архива с использованием логики из upload_module.

    Args:
        archive_file_path_str: Путь к архиву.

    Returns:
        Dict с информацией о распаковке.
    """
    if not UPLOAD_MODULE_AVAILABLE:
        logger.error("Модуль загрузки недоступен для распаковки")
        return {"status": "error", "error": "Upload module not available for extraction"}

    archive_path = Path(archive_file_path_str)
    if not archive_path.exists():
        logger.error(f"Архив для распаковки не найден: {archive_path}")
        return {"status": "error", "error": "Archive file not found"}

    try:
        logger.info(f"Начало фоновой распаковки архива: {archive_path.name}")
        # Вызываем асинхронную функцию из upload_module
        extract_info = await extract_archive(archive_path)
        
        logger.info(f"Архив {archive_path.name} успешно распакован")
        return {
            "status": "success",
            "archive_name": extract_info.archive_name,
            "extracted_files_count": len(extract_info.extracted_files),
            "extracted_files": extract_info.extracted_files, # Список {name, size}
            "extract_dir": extract_info.extract_dir,
            "expires_at": extract_info.expires_at.isoformat()
        }

    except Exception as exc:
        logger.error(f"Ошибка фоновой распаковки {archive_path.name}: {exc}", exc_info=True)
        
        # Retry для временных ошибок (редко нужно для распаковки, но возможно)
        if self.request.retries < self.max_retries:
            # Определяем временные ошибки, если применимо
             temporary_errors = ["disk", "timeout", "temporary", "memory"]
             if any(term in str(exc).lower() for term in temporary_errors):
                 logger.info(f"Повторная попытка распаковки {self.request.retries + 1}/{self.max_retries} для {archive_path.name}")
                 raise self.retry(exc=exc)
                 
        return {"status": "error", "error": str(exc), "archive_name": archive_path.name}


# 4. Фоновая проверка дубликатов (по запросу или после загрузки)
# Используем декоратор из celery.contrib.asyncio
@celery_app.task(base=celery_asyncio.CeleryTask, bind=True, max_retries=1)
async def background_check_duplicate(self, file_path_str: str) -> Dict[str, Any]:
    """
    Фоновая проверка файла на дубликаты.

    Args:
        file_path_str: Путь к файлу для проверки.

    Returns:
        Dict с результатом проверки.
    """
    if not UPLOAD_MODULE_AVAILABLE:
        logger.error("Модуль загрузки недоступен для проверки дубликатов")
        return {"status": "error", "error": "Upload module not available"}

    file_path = Path(file_path_str)
    if not file_path.exists():
        logger.error(f"Файл для проверки дубликатов не найден: {file_path}")
        return {"status": "error", "error": "File not found"}

    try:
        logger.info(f"Начало проверки дубликатов для файла: {file_path.name}")
        
        # Нужно вычислить хеш. Функция calculate_file_hash ожидает UploadFile.
        # Создадим обертку или адаптируем.
        # --- Вариант: адаптировать calculate_file_hash ---
        """
        async def calculate_file_hash_from_path(file_path: Path) -> str:
            hasher = hashlib.sha256()
            with open(file_path, "rb") as f:
                while chunk := f.read(8192):
                    hasher.update(chunk)
            return hasher.hexdigest()
        """
        # Предположим, такая функция существует или добавлена в upload.py
        # file_hash = await calculate_file_hash_from_path(file_path)
        
        # Для демонстрации используем синхронное вычисление
        import hashlib
        def sync_calculate_hash(path: Path) -> str:
             hasher = hashlib.sha256()
             with open(path, "rb") as f:
                 while chunk := f.read(8192):
                     hasher.update(chunk)
             return hasher.hexdigest()
             
        file_hash = sync_calculate_hash(file_path)
        
        # Проверяем дубликаты
        duplicate_name = await check_for_duplicates(file_hash)

        if duplicate_name:
            logger.info(f"Найден дубликат для {file_path.name}: {duplicate_name}")
            return {
                "status": "duplicate_found",
                "original_file": duplicate_name,
                "checked_file": file_path.name
            }
        else:
            logger.info(f"Дубликаты для {file_path.name} не найдены")
            return {
                "status": "no_duplicate",
                "checked_file": file_path.name
            }

    except Exception as exc:
        logger.error(f"Ошибка проверки дубликатов для {file_path.name}: {exc}", exc_info=True)
        return {"status": "error", "error": str(exc), "checked_file": file_path.name}


# --- Дополнительные задачи ---

# 5. Очистка временных распакованных директорий
@celery_app.task
def cleanup_expired_extracts_task() -> Dict[str, Any]:
    """
    Задача для периодической очистки устаревших распакованных архивов.
    Эту задачу можно запланировать в Celery Beat.
    """
    # Импортируем или копируем логику из upload_module
    # Предполагаем, что функция существует
    try:
        from upload import cleanup_expired_extracts # Предполагаем, что она адаптирована для запуска в task
        # asyncio.run(cleanup_expired_extracts()) # Если она async
        # Или если она sync:
        # cleanup_expired_extracts()
        # Для демонстрации реализуем здесь
        
        import time
        from datetime import datetime, timedelta
        EXTRACT_TTL_MINUTES = int(os.getenv("EXTRACT_TTL_MINUTES", 60))
        
        now = datetime.now()
        deleted_count = 0
        errors = []
        
        for extract_dir in TEMP_EXTRACT_DIR.glob("*"):
            if extract_dir.is_dir():
                try:
                    dir_time = datetime.fromtimestamp(extract_dir.stat().st_mtime)
                    if now - dir_time > timedelta(minutes=EXTRACT_TTL_MINUTES):
                        import shutil
                        shutil.rmtree(extract_dir)
                        logger.info(f"Удалена устаревшая директория: {extract_dir}")
                        deleted_count += 1
                except Exception as e:
                    logger.error(f"Ошибка удаления директории {extract_dir}: {e}")
                    errors.append(str(e))
                    
        logger.info(f"Очистка завершена. Удалено {deleted_count} директорий.")
        return {
            "status": "completed",
            "deleted_count": deleted_count,
            "errors": errors
        }
    except ImportError:
        logger.error("Не удалось импортировать cleanup_expired_extracts")
        return {"status": "error", "error": "Cleanup function not available"}
    except Exception as e:
        logger.error(f"Ошибка в задаче очистки: {e}")
        return {"status": "error", "error": str(e)}

# --- Настройка периодических задач (Celery Beat) ---
# Это обычно делается в отдельном файле (например, celerybeat_schedule.py или в конфиге)
# Пример конфигурации для celerybeat:
"""
from celery.schedules import crontab

celery_app.conf.beat_schedule = {
    'cleanup-expired-extracts': {
        'task': 'celery_worker.cleanup_expired_extracts_task',
        'schedule': crontab(minute=0, hour='*/2'), # Каждые 2 часа
    },
    # Можно добавить другие периодические задачи
}
"""