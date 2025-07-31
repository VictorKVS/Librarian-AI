"""
web/
    ├── dashboard.py   

📌 Librarian-AI Web Dashboard — запуск FastAPI-интерфейса загрузки документов
🔹 Модуль уровня 05_interfaces/web/
🔹 Подключает маршруты загрузки через `web.endpoints`

🔧 Назначение:
- Инициализация FastAPI-приложения для веб-интерфейса
- Интеграция с HTML-шаблонами (upload.html)
- Подключение роутов загрузки файлов (/upload)

📦 Зависимости:
- web.endpoints (роуты)
- templates/upload.html (форма загрузки)
- web/static/ (опционально: стили)
"""

from fastapi import FastAPI
from web.endpoints import file_router

app = FastAPI(title="📥 Веб-интерфейс Librarian-AI")
app.include_router(file_router)

@app.get("/")
def index():
    return {"message": "Добро пожаловать в Web-интерфейс Librarian-AI"}