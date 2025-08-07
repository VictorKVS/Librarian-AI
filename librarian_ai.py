"""
Librarian-AI 🧠 — Главная точка входа

Этот модуль запускает FastAPI-приложение и Telegram-бота через адаптированную архитектуру AdvancedApplication.
Структура:
├── api/                         # API-маршруты
├── core/                        # Конфигурация и ядро
├── tools/                       # Инструменты: векторизация, графы, NER и др.
├── llm/                         # Обёртки и маршрутизаторы LLM
├── providers/                  # Поставщики моделей LLM
├── .env                         # Конфигурация провайдеров
├── librarian_ai.py              # 🧠 Главный модуль запуска (этот файл)
"""
"""
📌 Librarian-AI Entrypoint — запуск FastAPI + Telegram-интерфейса
🔹 Модуль уровня интерфейсов фабрики (05_interfaces/external/librarian_ai)
🔹 Использует адаптер AdvancedApplication (core.advanced_architecture)

🔧 Назначение:
- Инициализация FastAPI-приложения и Telegram-бота
- Регистрация маршрутов API (/files, /email, /summary, /documents)
- Поддержка CORS для всех источников
- Эндпоинты: / (root), /healthz (проверка статуса)

📦 Зависимости:
- core.config.settings
- core.advanced_architecture.AdvancedApplication
- api.[files|email|summary|documents]
"""
"""
📌 Librarian-AI Entrypoint — FastAPI + CORS + Telegram (если требуется)
🔹 Стартовая точка для API-интерфейса
🔹 Интеграция с роутами: /files, /email, /summary, /documents
🔹 Возможность подключения Telegram-бота через core.adapters.telegram_adapter

🛠 Использует:
- core.adapters.telegram_adapter (опционально)
- api.[files|email|summary|documents]

🔹 Стартовая точ# 📌 Точка входа Librarian-AI — запуск FastAPI и (опционально) Telegram-бота с поддержкой CORS
ка для API-интерфейса
🔹 Интеграция с роутами: /files, /email, /summary, /documents
🔹 Возможность подключения Telegram-бота через core.adapters.telegram_adapter

🛠 Использует:
- core.adapters.telegram_adapter (опционально)
- api.[files|email|summary|documents]
"""
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 📥 Роуты API
from api.files import router as file_router
from api.email import router as email_router
from api.summary import router as summary_router
from api.documents import router as docs_router

# 🤖 Опционально: Telegram-бот
from core.adapters.telegram_adapter import start_telegram_bot

# 📦 Версия приложения
APP_VERSION = "0.1.0"

# 🚀 Инициализация FastAPI-приложения
app = FastAPI(title="Libra Document Processor")

# 🌐 Настройка CORS (разрешаем все источники)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🔗 Регистрация API-маршрутов
app.include_router(file_router, prefix="/files", tags=["📁 Files"])
app.include_router(email_router, prefix="/email", tags=["📨 Email"])
app.include_router(summary_router, prefix="/summary", tags=["📄 Summaries"])
app.include_router(docs_router, prefix="/documents", tags=["📚 Documents"])

# 🏠 Главная страница
@app.get("/")
async def root():
    return {
        "message": "Добро пожаловать в Libra Document Processor 🎓",
        "docs": "/docs",
        "files_upload": "/files/upload/",
        "summary": "/summary",
        "documents": "/documents",
        "email_upload": "/email/upload/"
    }

# ✅ Проверка состояния сервиса
@app.get("/healthz")
def health_check():
    return {"status": "ok", "service": "Libra", "version": APP_VERSION}

# ▶️ Асинхронный запуск: FastAPI + Telegram-бот (если активен)
async def main():
    await start_telegram_bot()  # 🟡 Отключить, если бот не требуется
    import uvicorn
    config = uvicorn.Config(app=app, host="0.0.0.0", port=8000, reload=False)
    server = uvicorn.Server(config)
    await server.serve()

if __name__ == "__main__":
    asyncio.run(main())
