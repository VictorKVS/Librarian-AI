# 📦 Установка: api/train_router.py
# 📂 Назначение: REST-интерфейс для запуска обучения LLM через LLMTrainingAgent
# 🔄 Используется: внешнее API /train, интеграция с UI или вызов из админ-панели

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, conint
from typing import Optional, Dict
import logging

from agents.training.agent_llm_trainer import LLMTrainingAgent

logger = logging.getLogger(__name__)
router = APIRouter()

agent = LLMTrainingAgent()

class TrainingRequest(BaseModel):
    corpus_name: str
    filters: Optional[Dict[str, str]] = None
    limit: conint(gt=0, le=100000) = 10000

@router.post("/train")
async def train_model(request: TrainingRequest):
    try:
        task_id = agent.train_on_corpus(
            corpus_name=request.corpus_name,
            filters=request.filters,
            limit=request.limit
        )
        return {
            "status": "started",
            "corpus_name": request.corpus_name,
            "filters": request.filters,
            "limit": request.limit,
            "task_id": task_id
        }
    except Exception as e:
        logger.error(f"Ошибка при запуске обучения для корпуса '{request.corpus_name}': {e}")
        raise HTTPException(status_code=500, detail="Ошибка запуска обучения")
