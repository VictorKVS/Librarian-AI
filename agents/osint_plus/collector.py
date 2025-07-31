# 📁 Файл: agents/osint_plus/collector.py
# 📌 Назначение: Точка входа для запуска OSINTScraper (агента сбора OSINT данных)
# 🔄 Используется в: agent.yaml (entry_point), UI-оболочках, REST-интерфейсах
# 🧠 Внутри: запуск синхронного или асинхронного сбора информации
# 
# 📥 Входные параметры:
#   - sync (bool): True — запуск синхронного сбора, False — асинхронный
#
# 📤 Выходные данные:
#   - Сохранение результатов в:
#       - SQLite (основная база данных: osint_articles.db)
#       - CSV-файл (по умолчанию: ./output/osint_articles.csv)
#   - Логирование всех действий в osint_scraper.log
#
# 🧪 Пример вызова:
#     from agents.osint_plus.collector import collect
#     collect(sync=True)
#
# 📦 Требования:
#     - agents/osint_plus/scraper.py (класс OSINTScraper)
#     - config.py (настройки целей, прокси, путей)
from agents.osint_plus.scraper import OSINTScraper
import asyncio
import logging

logger = logging.getLogger(__name__)

def collect(sync: bool = True):
    """Главная функция запуска агента.

    Args:
        sync (bool): True — запуск синхронно, False — асинхронно
    """
    scraper = OSINTScraper()
    try:
        if sync:
            logger.info("[COLLECTOR] Запуск синхронного сбора")
            scraper.run_sync()
        else:
            logger.info("[COLLECTOR] Запуск асинхронного сбора")
            asyncio.run(scraper.run_async())
    finally:
        scraper.close()
        logger.info("[COLLECTOR] Завершение работы агента OSINT")
