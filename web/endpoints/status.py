# web/endpoints/status.py

"""
⚙️ Эндпоинт статуса системы Librarian-AI

🔧 Назначение:
- Проверка состояния сервиса (GET /status)
- Возможность мониторинга (через Prometheus, мониторинг uptime)
"""

from fastapi import APIRouter
import datetime

status_router = APIRouter()
start_time = datetime.datetime.utcnow()

@status_router.get("/status", tags=["⚙️ Статус"])
async def get_status():
    uptime = datetime.datetime.utcnow() - start_time
    return {
        "status": "🟢 OK",
        "service": "Librarian-AI Web Interface",
        "uptime": str(uptime),
        "version": "v0.1.0"
    }
