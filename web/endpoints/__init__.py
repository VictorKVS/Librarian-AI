# web/endpoints/__init__.py

"""
📦 Инициализация роутеров для веб-интерфейса Librarian-AI

Импорт и объединение всех маршрутов из подмодулей:
- upload: загрузка файлов
- status: проверка состояния
- metrics: статистика и телеметрия
- analytics: вызов LLM, генерация summary и пр.
"""

from .upload import upload_router
from .status import status_router
from .metrics import metrics_router
from .analytics import analytics_router

# from .metrics import metrics_router
# from .analytics import analytics_router

__all__ = [
    "upload_router",
    "status_router",
     "metrics_router",
    # "metrics_router",
    # "analytics_router",
    "analytics_router"
    ]
