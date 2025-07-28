# core/selftraining/self_training_loop.py
import logging
from datetime import datetime
from typing import Optional, Dict

from agents.training.agent_llm_trainer import LLMTrainingAgent
from core.tools.vector_store import (
    list_available_collections,
    get_last_training_timestamp,
    get_collection_update_time
)

logger = logging.getLogger(__name__)

class SelfTrainingManager:
    """
    Менеджер самотренировки: проверяет обновления в коллекциях и запускает дообучение моделей.
    """

    def __init__(self):
        self.agent = LLMTrainingAgent()

    def check_and_train(self, filters: Optional[Dict] = None, limit: int = 10000):
        """
        Проверка всех коллекций и обучение тех, которые были обновлены после последнего обучения.
        """
        collections = list_available_collections()
        logger.info(f"[SELFTRAIN] Найдено {len(collections)} коллекций для анализа")

        for corpus_name in collections:
            last_train_time = get_last_training_timestamp(corpus_name)
            last_update_time = get_collection_update_time(corpus_name)

            if not last_update_time:
                logger.warning(f"[SELFTRAIN] Нет даты последнего обновления для {corpus_name}, пропускаем")
                continue

            if not last_train_time or last_update_time > last_train_time:
                logger.info(f"[SELFTRAIN] Коллекция '{corpus_name}' обновлена, запускаем дообучение")
                try:
                    task_id = self.agent.train_on_corpus(corpus_name=corpus_name, filters=filters, limit=limit)
                    logger.info(f"[SELFTRAIN] Запущена задача обучения для '{corpus_name}' (Task ID: {task_id})")
                except Exception as e:
                    logger.error(f"[SELFTRAIN] Ошибка при обучении '{corpus_name}': {e}")
            else:
                logger.info(f"[SELFTRAIN] Коллекция '{corpus_name}' не требует обучения")

# Пример использования:
if __name__ == "__main__":
    manager = SelfTrainingManager()
    manager.check_and_train()
