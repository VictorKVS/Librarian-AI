# web/dashboard.py

"""
📥 Librarian-AI Web-интерфейс — FastAPI + HTML-шаблоны + роуты

🔧 Назначение:
- Инициализация FastAPI-приложения для веб-интерфейса
- Интеграция с HTML-шаблонами: upload, dashboard, file_detail
- Подключение роутов для загрузки файлов, просмотра и анализа

📦 Зависимости:
- web.endpoints (роуты: upload, статус, аналитика)
- templates/ (upload.html, layout.html, dashboard.html, file_detail.html)
- static/ (опционально: style.css, main.js)
"""
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from web.endpoints import upload_router, status_router, metrics_router, analytics_router

app = FastAPI(title="📥 Веб-интерфейс Librarian-AI")

# 📂 Подключение статических файлов и шаблонов
app.mount("/static", StaticFiles(directory="web/static"), name="static")
templates = Jinja2Templates(directory="web/templates")

# 🔗 Подключение роутов
app.include_router(upload_router, prefix="/upload")
app.include_router(status_router)
app.include_router(metrics_router, prefix="/metrics")
app.include_router(analytics_router, prefix="/analytics")

# 🌐 Главная страница: форма загрузки
@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})

@app.get("/dashboard")
async def show_dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})