# ccore/tools/ archive_extractors.py
"""
🛠️ Инструменты для распаковки архивов различных форматов.

Этот модуль предоставляет универсальную асинхронную функцию `extract_archive`
для безопасной распаковки архивов ZIP, TAR, GZ, RAR и 7Z во временную директорию.
"""

import os
import logging
import shutil
import zipfile
import tarfile
from pathlib import Path
from typing import List, Dict, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta

# Импорт для поддержки дополнительных форматов
# Обработка ошибок импорта для необязательных зависимостей
try:
    import rarfile
    RARFILE_AVAILABLE = True
except ImportError:
    RARFILE_AVAILABLE = False
    logging.info("Модуль 'rarfile' не найден. Поддержка RAR-архивов отключена.")

try:
    import py7zr
    PY7ZR_AVAILABLE = True
except ImportError:
    PY7ZR_AVAILABLE = False
    logging.info("Модуль 'py7zr' не найден. Поддержка 7Z-архивов отключена.")


# --- Определение структуры данных ---
# Предполагается, что эта структура идентична той, что в web/endpoints/upload.py
# Если нет, её нужно импортировать оттуда или определить здесь.
# Для автономности определим её здесь.
@dataclass
class ExtractedArchiveInfo:
    """
    Информация о результатах распаковки архива.
    """
    archive_name: str
    extracted_files: List[Dict[str, object]] # Список словарей с ключами 'name', 'size'
    extract_dir: str # Путь к директории распаковки
    expires_at: datetime # Время истечения срока действия распакованного содержимого


# --- Конфигурация ---
# Эти параметры можно вынести в конфигурацию приложения
EXTRACT_TTL_MINUTES = int(os.getenv("EXTRACT_TTL_MINUTES", 60))
MAX_EXTRACT_SIZE_MB = int(os.getenv("MAX_EXTRACT_SIZE_MB", 1000)) # Ограничение на общий размер распаковки


# --- Вспомогательные функции ---
def _get_archive_type(file_path: Path) -> str:
    """
    Определяет тип архива по сигнатуре или расширению.
    Возвращает строку: 'zip', 'tar', 'rar', '7z', 'gz' или 'unknown'.
    """
    # Проверка по сигнатурам (magic bytes)
    # Это более надежно, чем проверка по расширению
    signatures = {
        b'PK\x03\x04': 'zip', # ZIP
        b'Rar!\x1a\x07\x00': 'rar', # RAR v4.x
        b'Rar!\x1a\x07\x01\x00': 'rar', # RAR v5.x
        b'7z\xbc\xaf\x27\x1c': '7z', # 7Z
    }
    # TAR и GZ сигнатуры менее уникальны, проверим их по расширению после основных
    # GZ может быть сам по себе или обёртывать TAR

    try:
        with open(file_path, 'rb') as f:
            # Читаем первые несколько байт
            header = f.read(10) # Достаточно для большинства сигнатур
            
            for sig, archive_type in signatures.items():
                if header.startswith(sig):
                    return archive_type

        # Если сигнатура не определена, проверяем расширение для TAR/GZ
        suffixes = file_path.suffixes
        if suffixes and suffixes[-1].lower() == '.gz':
            # Может быть .tar.gz
            if len(suffixes) >= 2 and suffixes[-2].lower() == '.tar':
                return 'tar' # tarfile.open может обработать .tar.gz
            else:
                return 'gz' # Отдельный .gz файл (не архив)
        elif suffixes and suffixes[-1].lower() == '.tar':
            return 'tar'
        elif suffixes and suffixes[-1].lower() == '.rar' and RARFILE_AVAILABLE:
            return 'rar'
        elif suffixes and suffixes[-1].lower() == '.7z' and PY7ZR_AVAILABLE:
            return '7z'
            
    except Exception as e:
        logging.warning(f"Ошибка при определении типа архива {file_path}: {e}")
        
    return 'unknown'


def _extract_zip(file_path: Path, extract_to: Path) -> List[Dict[str, object]]:
    """Распаковка ZIP архива."""
    if not zipfile.is_zipfile(file_path):
        raise ValueError(f"Файл {file_path} не является корректным ZIP архивом.")

    extracted_files_info = []
    total_size = 0

    with zipfile.ZipFile(file_path, 'r') as zip_ref:
        infolist = zip_ref.infolist()
        for info in infolist:
            # Защита от path traversal
            if '..' in info.filename or info.filename.startswith('/'):
                 logging.warning(f"Пропущен небезопасный путь в ZIP: {info.filename}")
                 continue
                 
            # Проверка на максимальный размер
            total_size += info.file_size
            if total_size > MAX_EXTRACT_SIZE_MB * 1024 * 1024:
                raise ValueError(f"Распаковка превышает лимит {MAX_EXTRACT_SIZE_MB} MB")

        zip_ref.extractall(extract_to)
        
        for info in infolist:
            # Повторная проверка для получения корректного пути после распаковки
            extracted_path = extract_to / info.filename
            if extracted_path.exists() and not '..' in info.filename and not info.filename.startswith('/'):
                extracted_files_info.append({
                    "name": info.filename,
                    "size": info.file_size
                })

    return extracted_files_info


def _extract_tar(file_path: Path, extract_to: Path) -> List[Dict[str, object]]:
    """Распаковка TAR/GZ архива."""
    if not tarfile.is_tarfile(file_path):
        raise ValueError(f"Файл {file_path} не является корректным TAR архивом.")

    extracted_files_info = []
    total_size = 0

    with tarfile.open(file_path, 'r:*') as tar_ref: # 'r:*' автоматически определяет тип (tar, tar.gz и пр.)
        members = tar_ref.getmembers()
        for member in members:
            # Защита от path traversal
            if member.isfile() and not '..' in member.name and not member.name.startswith('/'):
                total_size += member.size
                if total_size > MAX_EXTRACT_SIZE_MB * 1024 * 1024:
                    raise ValueError(f"Распаковка превышает лимит {MAX_EXTRACT_SIZE_MB} MB")

        tar_ref.extractall(extract_to)
        
        for member in members:
             if member.isfile() and not '..' in member.name and not member.name.startswith('/'):
                 extracted_path = extract_to / member.name
                 if extracted_path.exists(): # Проверка, что файл действительно извлечён
                     extracted_files_info.append({
                         "name": member.name,
                         "size": member.size
                     })

    return extracted_files_info


def _extract_rar(file_path: Path, extract_to: Path) -> List[Dict[str, object]]:
    """Распаковка RAR архива."""
    if not RARFILE_AVAILABLE:
        raise RuntimeError("Поддержка RAR архивов не включена (модуль 'rarfile' не установлен).")
        
    extracted_files_info = []
    total_size = 0

    with rarfile.RarFile(file_path, 'r') as rar_ref:
        infolist = rar_ref.infolist()
        for info in infolist:
            if not info.isdir: # Обрабатываем только файлы
                # Защита от path traversal (rarfile может иметь встроенную, но добавим дополнительно)
                if '..' in info.filename or info.filename.startswith('/'):
                     logging.warning(f"Пропущен небезопасный путь в RAR: {info.filename}")
                     continue
                     
                total_size += info.file_size
                if total_size > MAX_EXTRACT_SIZE_MB * 1024 * 1024:
                    raise ValueError(f"Распаковка превышает лимит {MAX_EXTRACT_SIZE_MB} MB")

        rar_ref.extractall(extract_to)
        
        for info in infolist:
            if not info.isdir and not '..' in info.filename and not info.filename.startswith('/'):
                extracted_path = extract_to / info.filename
                if extracted_path.exists():
                    extracted_files_info.append({
                        "name": info.filename,
                        "size": info.file_size
                    })

    return extracted_files_info


def _extract_7z(file_path: Path, extract_to: Path) -> List[Dict[str, object]]:
    """Распаковка 7Z архива."""
    if not PY7ZR_AVAILABLE:
        raise RuntimeError("Поддержка 7Z архивов не включена (модуль 'py7zr' не установлен).")
        
    extracted_files_info = []
    total_size = 0

    with py7zr.SevenZipFile(file_path, mode='r') as z:
        archive_info = z.list()
        # Проверка размера до распаковки
        for info in archive_info:
            if not info.is_directory:
                # Защита от path traversal
                if '..' in info.filename or info.filename.startswith('/'):
                     logging.warning(f"Пропущен небезопасный путь в 7Z: {info.filename}")
                     continue
                     
                total_size += info.uncompressed
                if total_size > MAX_EXTRACT_SIZE_MB * 1024 * 1024:
                    raise ValueError(f"Распаковка превышает лимит {MAX_EXTRACT_SIZE_MB} MB")
        
        # Распаковка
        z.extractall(path=extract_to)
        
        # Сбор информации о распакованных файлах
        for info in archive_info:
             if not info.is_directory and not '..' in info.filename and not info.filename.startswith('/'):
                 extracted_path = extract_to / info.filename
                 if extracted_path.exists():
                     extracted_files_info.append({
                         "name": info.filename,
                         "size": info.uncompressed # Используем несжатый размер из метаданных
                     })

    return extracted_files_info


# --- Основная функция ---
async def extract_archive(file_path: Path, temp_extract_base_dir: Path = None) -> ExtractedArchiveInfo:
    """
    Универсальная асинхронная функция для распаковки архивов.

    Args:
        file_path (Path): Путь к архиву.
        temp_extract_base_dir (Path, optional): Базовая директория для временных распаковок.
                                                 Если None, используется директория архива.

    Returns:
        ExtractedArchiveInfo: Информация о распакованном архиве.

    Raises:
        ValueError: Если файл не является поддерживаемым архивом или превышен лимит размера.
        RuntimeError: Если необходимая библиотека для формата не установлена.
        Exception: При других ошибках распаковки.
    """
    logger = logging.getLogger(__name__)

    if not file_path.exists():
        raise FileNotFoundError(f"Архив не найден: {file_path}")

    if temp_extract_base_dir is None:
        temp_extract_base_dir = file_path.parent / "temp_extracted"
    temp_extract_base_dir.mkdir(exist_ok=True, parents=True)

    # Определение типа архива
    archive_type = _get_archive_type(file_path)
    logger.info(f"Определён тип архива {file_path.name}: {archive_type}")

    if archive_type == 'unknown':
        raise ValueError(f"Неподдерживаемый или неопознанный тип архива: {file_path}")

    # Создание уникальной директории для распаковки
    timestamp = int(datetime.now().timestamp())
    extract_dir = temp_extract_base_dir / f"{file_path.stem}_{timestamp}"
    extract_dir.mkdir(exist_ok=False) # Убедимся, что директория новая

    extracted_files_info = []
    cleanup_needed = True # Флаг для очистки в случае ошибки

    try:
        if archive_type == 'zip':
            extracted_files_info = _extract_zip(file_path, extract_dir)
        elif archive_type == 'tar' or archive_type == 'gz': # tarfile обрабатывает оба
            extracted_files_info = _extract_tar(file_path, extract_dir)
        elif archive_type == 'rar':
            extracted_files_info = _extract_rar(file_path, extract_dir)
        elif archive_type == '7z':
            extracted_files_info = _extract_7z(file_path, extract_dir)
        else:
            # Этот случай уже обработан выше, но на всякий случай
            raise ValueError(f"Неподдерживаемый тип архива после определения: {archive_type}")

        logger.info(f"Архив {file_path.name} ({archive_type}) успешно распакован в {extract_dir}")
        cleanup_needed = False # Если всё прошло успешно, не удаляем
        return ExtractedArchiveInfo(
            archive_name=file_path.name,
            extracted_files=extracted_files_info,
            extract_dir=str(extract_dir),
            expires_at=datetime.now() + timedelta(minutes=EXTRACT_TTL_MINUTES)
        )

    except Exception as e:
        logger.error(f"Ошибка распаковки архива {file_path.name} ({archive_type}): {e}")
        # В случае ошибки удаляем частично созданную директорию
        if cleanup_needed and extract_dir.exists():
            try:
                shutil.rmtree(extract_dir)
                logger.info(f"Удалена частично распакованная директория: {extract_dir}")
            except Exception as cleanup_error:
                logger.error(f"Ошибка удаления директории {extract_dir} после неудачной распаковки: {cleanup_error}")
        raise # Перевыбрасываем исходное исключение

    # finally:
    #   # Очистка временного файла архива, если он был создан специально, может быть здесь
    #   # Но в данном контексте file_path - это исходный файл, его удалять не нужно.
    #   pass
