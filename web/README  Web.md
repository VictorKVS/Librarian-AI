# 🧠 Модуль Web: архитектура и потоки данных

## 📦 Общая структура
- `endpoints/` — маршруты FastAPI
- `templates/` — Jinja2 HTML-шаблоны
- `static/` — CSS и JS
- `uploads/` — локальное хранилище файлов

## 🔄 Потоки данных

### 1. Загрузка файла
- Эндпоинт: `POST /files/upload`
- Обработка: `upload.py → save_uploaded_file`
- Фоновая задача: `process_upload_async` или Celery `background_upload`
- Прогресс: `/files/upload/progress`

### 2. Архивы
- Эндпоинт: `/files/extract/{file}`
- Распаковка во временную директорию `uploads/temp_extracted/`
- Очистка по TTL

### 3. Антивирус
- `/files/scan/{file}` вызывает `pyclamd` или Celery `background_scan`

### 4. Статистика
- `/files/stats` возвращает количество, типы, размер файлов

## 🚀 Развёртывание
- Зависимости: `requirements.txt`
- Контейнеризация: `Dockerfile`