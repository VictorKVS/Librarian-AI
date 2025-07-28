# embedding_pipeline.py
from vector_store import store_embedding

def process_text_and_store(text: str, metadata: dict):
    vector = embed_text(text)  # допустим, у тебя уже есть функция эмбеддинга
    store_embedding(id=metadata["id"], vector=vector, metadata=metadata)