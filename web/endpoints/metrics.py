# web/endpoints/metrics.py

"""
📈 Эндпоинт телеметрии: статистика загрузок

🔧 Назначение:
- Количество файлов
- Общий объём данных
- Поддержка графиков и аналитики
"""

from fastapi import APIRouter
from pathlib import Path

metrics_router = APIRouter()

UPLOAD_DIR = Path("uploads")

@metrics_router.get("/metrics/files", tags=["📊 Метрики"])
async def get_file_metrics():
    if not UPLOAD_DIR.exists():
        return {"count": 0, "total_size": 0}

    files = list(UPLOAD_DIR.glob("*"))
    total_size = sum(f.stat().st_size for f in files if f.is_file())
    
    return {
        "count": len(files),
        "total_size_bytes": total_size,
        "total_size_mb": round(total_size / (1024 * 1024), 2),
    }
