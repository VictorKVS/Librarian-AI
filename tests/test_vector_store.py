# tests/test_vector_store.py

def test_qdrant_connection():
    from core.processor.vector_store import client
    info = client.get_collection("librarian_embeddings")
    assert info.status.code == 0  # Коллекция существует
