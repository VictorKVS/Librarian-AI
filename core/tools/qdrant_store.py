# qdrant_store.py
#Librarian-AI/core/tools/qdrant_store.py

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

# Инициализация клиента
client = QdrantClient(host="localhost", port=6333)

# Пример создания коллекции
def create_collection(name="documents", vector_size=384):
    if not client.collection_exists(name):
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
        )

# Пример добавления точек (векторов)
def add_documents(collection: str, points: list[PointStruct]):
    client.upsert(collection_name=collection, points=points)

# Пример поиска
def search_vectors(collection: str, query_vector: list[float], top_k=5):
    return client.search(
        collection_name=collection,
        query_vector=query_vector,
        limit=top_k
    )