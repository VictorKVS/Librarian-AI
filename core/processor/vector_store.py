# vector_store.py
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

client = QdrantClient(host="localhost", port=6333)

# Если коллекция ещё не создана — создаем:
client.recreate_collection(
    collection_name="librarian_embeddings",
    vectors_config=VectorParams(
        size=384,  # Размерность эмбеддингов (напр., от all-MiniLM-L6-v2)
        distance=Distance.COSINE
    )
)

def store_embedding(id: str, vector: list[float], metadata: dict):
    point = PointStruct(id=id, vector=vector, payload=metadata)
    client.upsert(collection_name="librarian_embeddings", points=[point])
