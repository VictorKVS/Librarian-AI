# 📁 Файл: agents/osint_plus/scraper.py
# 📌 Назначение: Основной класс `OSINTScraper` для сбора и обработки открытых данных (OSINT)
# 🔄 Используется в: collector.py, Celery-задачах (scrape_task), UI/интерфейсах, тестах
#
# 🧠 Функциональность:
#   - Поддержка асинхронного (`aiohttp`) и синхронного (`requests`) парсинга сайтов
#   - Работа с динамическими страницами через `Selenium`
#   - Решение CAPTCHA через AntiCaptcha
#   - Обогащение и сохранение данных:
#       - SQLite (таблица `articles`)
#       - CSV-файл
#   - Метрики Prometheus (`scraped_pages`, `scrape_errors`)
#   - Распределённые задачи через `Celery`
#
# 📥 Входные параметры:
#   - TARGET_URLS (config): список URL для парсинга
#   - DYNAMIC_LOADING (config): переключатель режима (динамический/обычный HTML)
#   - PROXIES, HEADERS_LIST и прочее из `config.py`
#
# 📤 Выходные данные:
#   - Статьи с полями: `title`, `content`, `timestamp`, `source`
#   - CSV: ./output/osint_articles.csv
#   - БД: osint_articles.db
#   - Метрики: localhost:8000
#
# 🧪 Пример использования:
#     scraper = OSINTScraper()
#     scraper.run_sync()         # или asyncio.run(scraper.run_async())
#
# 🚀 Запуск:
#     python agents/osint_plus/scraper.py
#
# 📦 Требования:
#     - config.py (настройки проекта)
#     - python_anticaptcha, aiohttp, requests, selenium, celery, prometheus_client

# agents/osint_plus/scraper.py

import os
import csv
import sqlite3
import logging
import asyncio
import aiohttp
import requests
import random
from time import time, sleep
from datetime import datetime
from urllib.parse import urlparse
import hashlib

from prometheus_client import Counter, start_http_server, Gauge

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, WebDriverException

from bs4 import BeautifulSoup

# --- Конфигурация ---
try:
    from config import (
        TARGET_URLS, DYNAMIC_LOADING, PROXIES, HEADERS_LIST, ANTICAPTCHA_API_KEY,
        SQLITE_DB_PATH, CSV_PATH, SCRAPE_DELAY, MAX_RETRIES, TIMEOUT
    )
except ImportError:
    TARGET_URLS = ["https://httpbin.org/html", "https://httpbin.org/json"]
    DYNAMIC_LOADING, PROXIES, ANTICAPTCHA_API_KEY = False, [], None
    HEADERS_LIST = ["Mozilla/5.0"]
    SQLITE_DB_PATH, CSV_PATH = "./output/osint_articles.db", "./output/osint_articles.csv"
    SCRAPE_DELAY, MAX_RETRIES, TIMEOUT = 1, 3, 30

scraped_pages = Counter('osint_scraped_pages_total', 'Успешно обработанные страницы')
scrape_errors = Counter('osint_scrape_errors_total', 'Ошибки при парсинге')
scrape_duration = Gauge('osint_scrape_duration_seconds', 'Время одного запроса')

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

class OSINTScraper:
    def __init__(self, target_urls=None, db_path=None, csv_path=None):
        self.target_urls = target_urls or TARGET_URLS
        self.db_path, self.csv_path = db_path or SQLITE_DB_PATH, csv_path or CSV_PATH
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(os.path.dirname(self.csv_path), exist_ok=True)
        try:
            start_http_server(8000)
        except OSError:
            pass
        self.db_conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        cur = self.db_conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT, content TEXT, summary TEXT,
                timestamp TEXT, source TEXT, url TEXT UNIQUE, hash TEXT
            )
        """)
        self.db_conn.commit()

    def _generate_content_hash(self, content):
        return hashlib.md5(content.encode('utf-8')).hexdigest()

    def _is_duplicate(self, content_hash):
        cur = self.db_conn.cursor()
        cur.execute("SELECT 1 FROM articles WHERE hash = ?", (content_hash,))
        return cur.fetchone() is not None

    def _save_record(self, title, content, summary, timestamp, source, url):
        content_hash = self._generate_content_hash(content)
        if self._is_duplicate(content_hash):
            return False
        cur = self.db_conn.cursor()
        cur.execute("""
            INSERT OR IGNORE INTO articles(title, content, summary, timestamp, source, url, hash)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (title, content, summary, timestamp, source, url, content_hash))
        self.db_conn.commit()
        return cur.rowcount > 0

    def _append_csv(self, record):
        file_exists = os.path.isfile(self.csv_path)
        with open(self.csv_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=record.keys())
            if not file_exists:
                writer.writeheader()
            writer.writerow(record)

    def _fetch_dynamic(self, url):
        options = Options()
        options.add_argument('--headless')
        options.add_argument(f"--user-agent={random.choice(HEADERS_LIST)}")
        driver = None
        try:
            driver = webdriver.Chrome(options=options)
            driver.set_page_load_timeout(TIMEOUT)
            driver.get(url)
            return driver.page_source
        except Exception as e:
            logger.error(f"Dynamic fetch failed: {e}")
            return None
        finally:
            if driver:
                driver.quit()

    async def _fetch_async(self, session, url):
        headers = {'User-Agent': random.choice(HEADERS_LIST)}
        proxy = random.choice(PROXIES) if PROXIES else None
        start_time = time()
        for _ in range(MAX_RETRIES):
            try:
                async with session.get(url, headers=headers, proxy=proxy, timeout=TIMEOUT) as resp:
                    resp.raise_for_status()
                    content = await resp.text()
                    scrape_duration.set(time() - start_time)
                    return url, content, None
            except Exception as e:
                await asyncio.sleep(SCRAPE_DELAY)
        scrape_errors.inc()
        scrape_duration.set(time() - start_time)
        return url, None, "Failed"

    def _fetch_sync(self, url):
        headers = {'User-Agent': random.choice(HEADERS_LIST)}
        proxy = {'http': random.choice(PROXIES), 'https': random.choice(PROXIES)} if PROXIES else None
        start_time = time()
        for _ in range(MAX_RETRIES):
            try:
                resp = requests.get(url, headers=headers, proxies=proxy, timeout=TIMEOUT)
                resp.raise_for_status()
                scrape_duration.set(time() - start_time)
                return url, resp.text, None
            except Exception:
                sleep(SCRAPE_DELAY)
        scrape_errors.inc()
        scrape_duration.set(time() - start_time)
        return url, None, "Failed"

    def _extract_article_data(self, html, url):
        soup = BeautifulSoup(html, 'html.parser')
        title = soup.find('title')
        title_text = title.get_text(strip=True) if title else "No Title"
        best_tag = max(soup.find_all(['p', 'div']), key=lambda t: len(t.get_text(strip=True)), default=None)
        content = best_tag.get_text(separator=' ', strip=True) if best_tag else soup.get_text(strip=True)[:1000]
        summary = ' '.join(content.split()[:50]) + '...'
        return {
            'title': title_text,
            'content': content,
            'summary': summary,
            'timestamp': datetime.utcnow().isoformat(),
            'source': urlparse(url).netloc,
            'url': url
        }

    async def run_async(self):
        async with aiohttp.ClientSession() as session:
            tasks = [self._fetch_async(session, url) for url in self.target_urls]
            results = await asyncio.gather(*tasks)
            for url, html, err in results:
                if html:
                    data