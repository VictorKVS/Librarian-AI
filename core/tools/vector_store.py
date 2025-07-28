from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
from core.tools.vector_store import VectorStore  # Путь до VectorStore
from llm.embedding_pipeline import generate_embedding  # Заглушка: генератор эмбеддингов

router = APIRouter()

# Инициализация хранилища
store = VectorStore(collection_name="librarian_docs")

# === Модели запросов и ответов ===
class AddDocumentRequest(BaseModel):
    text: str
    metadata: Optional[Dict] = None

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    filters: Optional[Dict] = None 
    rerank: bool = False  # Заглушка на будущее

class SearchResult(BaseModel):
    id: str
    score: float
    payload: Optional[Dict] = None

# === Добавление документа ===
@router.post("/vector/add")
async def add_document(request: AddDocumentRequest):
    try:
        embedding = await generate_embedding(request.text)  # Генерация эмбеддинга через LLM
        doc_id = store.add_document(
            text=request.text,
            embedding=embedding,
            metadata=request.metadata
        )
        return {"status": "success", "id": doc_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# === Поиск документов ===
@router.post("/vector/search", response_model=List[SearchResult])
async def search_documents(request: SearchRequest):
    try:
        embedding = await generate_embedding(request.query)
        results = store.search(
            query_vector=embedding,
            top_k=request.top_k,
            filters=request.filters
        )
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# === Получить популярные запросы ===
@router.get("/vector/popular")
def popular_queries(top_n: int = 5):
    try:
        return store.get_popular_queries(top_n=top_n)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# === Заглушка: Реранжировка результатов ===
@router.post("/vector/rerank")
async def rerank_results(request: SearchRequest):
    # В будущем сюда можно подключить CrossEncoder или другую LLM
    return {"status": "not_implemented", "message": "Re-ranking is under development."}

# === Очистка аналитики ===
@router.delete("/vector/cleanup")
def cleanup_analytics(days: int = 30):
    try:
        deleted = store.cleanup_old_analytics(retention_days=days)
        return {"deleted": deleted}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
