# tasks/llm_training_tasks.py
#llm_training_tasks.py с полной реализацией Celery-задачи start_training_task, включая:
#🔁 Повторы при сбоях (retry)
#🧠 Подключение к Qdrant
#📑 Фильтрацию и выборку документов
#🚀 Запуск обучения через train_model_on_corpus
#📊 Возврат результата и логирование

import logging
from celery import shared_task
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from core.tools.training_utils import train_model_on_corpus

logger = logging.getLogger(__name__)

@shared_task(bind=True, name="train_model_on_corpus", max_retries=3, retry_backoff=True)
def start_training_task(self, corpus_name: str, filters: dict = None, limit: int = 10000):
    """
    Celery-задача для фонового обучения модели LLM на указанном корпусе документов.
    Документы извлекаются из векторного хранилища внутри задачи.
    """
    try:
        logger.info(f"[TRAIN_TASK] Запуск извлечения документов для корпуса '{corpus_name}' с фильтрами {filters}")

        # Инициализация клиента Qdrant (пример подключения, замените на свою конфигурацию)
        client = QdrantClient(host="your_host", port=6333)

        # Сбор условий фильтрации
        qdrant_filters = None
        if filters:
            must_conditions = [FieldCondition(key=k, match=MatchValue(value=v)) for k, v in filters.items()]
            qdrant_filters = Filter(must=must_conditions)

        # Получение документов с применением фильтров и ограничений
        documents_data, _ = client.scroll(
            collection_name=corpus_name,
            scroll_filter=qdrant_filters,
            limit=limit,
            with_payload=True,
            with_vectors=False
        )

        # Преобразование извлечённых данных в удобный формат
        documents = [{
            'text': item.payload.get('text', ''),
            'metadata': {k: v for k, v in item.payload.items() if k != 'text'}
        } for item in documents_data]

        if not documents:
            logger.warning(f"[TRAIN_TASK] Нет документов для обучения в корпусе '{corpus_name}' с заданными фильтрами.")
            return {"status": "no_data", "corpus_name": corpus_name}

        logger.info(f"[TRAIN_TASK] Запуск обучения на корпусе '{corpus_name}' с {len(documents)} документами")
        train_model_on_corpus(corpus_name=corpus_name, documents=documents)
        logger.info(f"[TRAIN_TASK] Обучение завершено для корпуса '{corpus_name}'")
        return {
            "status": "success",
            "corpus_name": corpus_name,
            "document_count": len(documents)
        }
    except Exception as e:
        logger.error(f"[TRAIN_TASK] Ошибка при обучении корпуса '{corpus_name}': {e}", exc_info=True)
        self.update_state(state='FAILURE', meta={'exc': str(e)})
        self.retry(countdown=60)
        raise e
