# api package
#
# HTTP-эндпоинты приложения FastAPI:
#   email.py         — роуты для отправки писем (заглушка)
#   files.py         — загрузка и обработка файлов (/files)
#   process_router.py— обработка фоновых процессов (/process)
#   search.py        — семантический поиск по контенту (/search)
#   status.py        — получение статуса фоновых задач (/status/{task_id})
#   stream.py        — потоковая загрузка данных (/stream)
#   summary.py       — генерация аннотаций и резюме текста (/summary)

from fastapi import FastAPI

from .email import router as email_router
from .files import router as files_router
from .process_router import router as process_router
from .search import router as search_router
from .status import router as status_router
from .stream import router as stream_router
from .summary import router as summary_router

app = FastAPI(
    title="Librarian-AI API",
    version="1.0.0",
    description="Микросервис обработки, поиска и анализа документов."
)

app.include_router(email_router, prefix="/email", tags=["email"])
app.include_router(files_router, prefix="/files", tags=["files"])
app.include_router(process_router, prefix="/process", tags=["process"])
app.include_router(search_router, prefix="/search", tags=["search"])
app.include_router(status_router, prefix="/status", tags=["status"])
app.include_router(stream_router, prefix="/stream", tags=["stream"])
app.include_router(summary_router, prefix="/summary", tags=["summary"])