# core/config.py
from pydantic import BaseSettings

class Settings(BaseSettings):
    # 📦 Версия приложения
    VERSION: str = "1.0.0"

    # 🤖 Telegram
    BOT_TOKEN: str

    # 📡 API
    API_URL: str = "http://localhost:8000"

    # 🧠 GigaChat
    GIGACHAT_CLIENT_ID: str = ""
    GIGACHAT_SCOPE: str = "GIGACHAT_API_PERS"
    GIGACHAT_AUTH_KEY: str = ""
    GIGACHAT_OAUTH_URL: str = ""
    GIGACHAT_BASE_URL: str = ""
    GIGACHAT_MODEL: str = "GigaChat-2-Pro"

    # 🐫 Ollama
    OLLAMA_MODEL: str = "llama3"
    OLLAMA_BIN_PATH: str = "./ollama/ollama.exe"
    OLLAMA_MODELS_PATH: str = "./ollama/models"
    OLLAMA_API_URL: str = "http://localhost:11434/api/chat"

    # 🤗 HuggingFace
    HF_TOKEN: str = ""
    HF_API_URL: str = ""

    # 🔐 OpenRouter
    OPENROUTER_API_KEY: str = ""
    # OPENROUTER_URL: Optional[str] = None  # если нужно

    # 🗃️ Базы данных и очереди
    POSTGRES_USER: str = "librarian"
    POSTGRES_PASSWORD: str = "secretpass"
    POSTGRES_DB: str = "librarian_db"
    DB_HOST: str = "localhost"
    REDIS_HOST: str = "localhost"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # Qdrant
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333

    # 📤 Ограничения загрузки
    UPLOAD_DIR: str = "uploads"
    EXTRACT_TTL_MINUTES: int = 60
    MAX_FILE_SIZE_MB: int = 50
    MAX_SCAN_SIZE_MB: int = 100
    MAX_EXTRACT_SIZE_MB: int = 1000

    class Config:
        env_file = ".env"

settings = Settings()
