# 📦 Установка: agents/training/agent_llm_trainer.py
# 📂 Назначение: Менеджер LLM-задач, генерации эмбеддингов и запуска обучения
# 🔄 Используется: в API (/train), при загрузке документа, в фоновом обучении

# Размещение подтверждено: Ветка agents/training/
# ✅ Подходит по смыслу: обработка документов, запуск задач, связь с LLM

# Следующие шаги:
# 1. Добавить tasks/llm_training_tasks.py — Celery-задачи (если ещё не создано)
# 2. Интегрировать этот агент с UI и /train endpoint в FastAPI
# 3. Настроить логику самотренировки (v2.4)

# Можно также использовать этот агент в цепочках генерации агентов (agent_factory) позже
# и при автоматической аннотации документов или рерайтинге знаний.
import logging
from typing import List, Dict, Optional, Tuple, Any
from concurrent.futures import ThreadPoolExecutor

from core.tools.vector_store import vector_store  # Векторное хранилище (QdrantAdvancedVectorStore)
from tasks.llm_training_tasks import start_training_task  # Celery-задача для обучения

logger = logging.getLogger(__name__)

class LLMTrainingAgent:
    """
    Агент, который:
    - принимает тексты/документы;
    - векторизует и сохраняет в хранилище;
    - запускает обучение (по фильтрам);
    - логирует ошибки и поддерживает многопоточность.
    """

    def __init__(self):
        self.vector_store = vector_store

    def process_documents(self, docs: List[Dict[str, Any]]) -> List[str]:
        """Принимает список документов (text, metadata), обрабатывает и сохраняет в хранилище"""
        logger.info(f"Начало обработки {len(docs)} документов.")

        def prepare_doc_entry(doc):
            try:
                text = doc['text']
                metadata = doc.get("metadata", {})
                return (text, metadata)
            except Exception as e:
                logger.error(f"Ошибка подготовки документа '{doc.get('text', '')[:50]}...': {e}")
                return None

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(prepare_doc_entry, docs))

        valid_results = [res for res in results if res is not None]

        if not valid_results:
            logger.warning("Нет валидных документов для добавления в хранилище.")
            return []

        try:
            added_ids = self.vector_store.bulk_add_documents(valid_results)
            logger.info(f"Успешно добавлено {len(added_ids)} документов в хранилище.")
            return added_ids
        except Exception as e:
            logger.error(f"Ошибка при массовом добавлении документов: {e}")
            raise

    def train_on_corpus(self, corpus_name: str, filters: Optional[Dict] = None):
        """Запускает обучение LLM на выбранном корпусе (опционально — с фильтрами)"""
        try:
            docs = self.vector_store.list_documents(limit=10000, with_vectors=True)
            if filters:
                docs = [d for d in docs if all(d['payload'].get(k) == v for k, v in filters.items())]

            if not docs:
                logger.warning("Нет подходящих документов для обучения")
                return

            start_training_task.delay(corpus_name, docs)
            logger.info(f"Обучение запущено для корпуса '{corpus_name}' ({len(docs)} документов)")
        except Exception as e:
            logger.error(f"Ошибка запуска обучения: {e}")
