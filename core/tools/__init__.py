## -*- coding: utf-8 -*-
# core/tools/__init__.py
"""
Пакет утилит и инструментов ядра приложения.
Экспортирует основные классы и модули для быстрого доступа.
"""

# ——— Celery-таски ———
from .async_tasks import celery_app, process_document_async, get_task_status, cancel_task

# ——— Класс для генерации эмбеддингов ———
from .embedder import EmbeddingService

# ——— Извлечение сущностей (NER) ———
from .extractor import extract_entities

# ——— Утилиты для графа знаний ———
from .graph_tools import GraphTools

# ——— Загрузка и анализ файлов ———
from .loader import FileLoader, SmartLoader

# ——— Генерация аннотаций/резюме ———
from .summary_generator import SummaryGenerator, generate_summary

# ——— Семантический поиск по чанкам ———
from .semantic_search import SemanticSearch, semantic_search

# ——— Извлечение текста из архивов ———
from .archive_extractors import extract_archive, ExtractedArchiveInfo

__all__ = [
    # async-таски
    "celery_app", "process_document_async", "get_task_status", "cancel_task",
    # эмбеддер
    "EmbeddingService",
    # извлечение сущностей
    "extract_entities",
    # граф-утилиты
    "GraphTools",
    # загрузчик файлов
    "FileLoader", "SmartLoader",
    # генератор резюме
    "SummaryGenerator", "generate_summary",
    # семантический поиск
    "SemanticSearch", "semantic_search",
    # архивные извлекатели
    "extract_archive", "ExtractedArchiveInfo",
]
