# agents/osint_plus/enrichers.py

# 📁 Файл: agents/osint_plus/enrichers.py
# 📌 Назначение: Обогащение данных OSINT — нормализация текста, извлечение дат и геолокаций
# 🔄 Используется в: scraper.py, collector.py, postprocessing цепочках
# 🧠 Внутри: DataEnricher — класс для обработки записей (dict) после сбора
#
# 🧥 Методы:
#   - normalize_text(text): очистка HTML, пробелов, спецсимволов
#   - extract_dates(text): извлечение и преобразование дат в ISO 8601
#   - extract_geolocation(text): извлечение геолокаций через spaCy + geopy
#   - enrich(record): основной метод обогащения данных
#
# ⚙️ Фичи:
#   - Поддержка NER (LOC, GPE) через spaCy (en_core_web_sm)
#   - Кэширование геокодирования через lru_cache
#   - Настраиваемые регулярки и списки мест (в будущем — через agent.yaml)
#
# 📥 Входные данные:
#   - record: dict с полями 'title', 'content', 'summary', 'timestamp', 'source', 'url'
#
# 📤 Выходные данные:
#   - Обновлённый record + новые поля: 'dates' (список ISO), 'locations' (список dict с координатами)
#
# 🧪 Пример вызова:
#     from agents.osint_plus.enrichers import DataEnricher
#     enricher = DataEnricher()
#     enriched = enricher.enrich(record)
#
# 📦 Требования:
#     - spaCy (en_core_web_sm), geopy, dateutil

import re
from datetime import datetime
from urllib.parse import urlparse
import dateutil.parser
import geopy
from geopy.geocoders import Nominatim
from typing import Dict, List
from functools import lru_cache
import spacy

# Настройки (можно заменить на загрузку из agent.yaml)
DEFAULT_CITIES = ["Moscow", "London", "New York"]
DATE_REGEX = r'\b\d{1,2}[./\-]\d{1,2}[./\-]\d{2,4}\b'

class DataEnricher:
    def __init__(self):
        self.geolocator = self._create_cached_geolocator()
        self.nlp = spacy.load("en_core_web_sm")
        self.city_cache = {}

    def _create_cached_geolocator(self):
        """Создает объект геолокатора с кэшированием."""
        class CachedNominatim(Nominatim):
            @lru_cache(maxsize=128)
            def geocode(self, query, **kwargs):
                return super().geocode(query, **kwargs)
        return CachedNominatim(user_agent="osint_scraper")

    def normalize_text(self, text: str) -> str:
        """Удаляет лишние пробелы и специальные HTML/XML символы."""
        clean_text = re.sub(r'<[^>]+>', '', text)  # удаление HTML-тегов
        return re.sub(r'\s+', ' ', clean_text.strip())

    def extract_dates(self, text: str) -> List[str]:
        """Извлекает даты из текста с помощью регулярных выражений и парсинга."""
        date_patterns = re.findall(DATE_REGEX, text)
        parsed_dates = []
        for date_str in date_patterns:
            try:
                parsed = dateutil.parser.parse(date_str, dayfirst=True)
                parsed_dates.append(parsed.isoformat())
            except Exception as e:
                print(f"Date parse error: {e} for {date_str}")
        return parsed_dates

    def extract_geolocation(self, text: str) -> List[dict]:
        """Извлекает геолокации на основе NER и геокодирования."""
        locations = []
        doc = self.nlp(text)
        for ent in doc.ents:
            if ent.label_ in {"GPE", "LOC"}:
                place = ent.text.strip()
                if place.lower() not in self.city_cache:
                    try:
                        loc = self.geolocator.geocode(place)
                        if loc:
                            geo = {"place": place, "lat": loc.latitude, "lon": loc.longitude}
                            locations.append(geo)
                            self.city_cache[place.lower()] = geo
                    except Exception as e:
                        print(f"Geocoding error for '{place}': {e}")
                else:
                    locations.append(self.city_cache[place.lower()])
        return locations

    def enrich(self, record: Dict[str, str]) -> Dict[str, str]:
        """
        Обогащает данные нормализацией, датами и геокоординатами.
        """
        enriched = record.copy()
        enriched['title'] = self.normalize_text(record['title'])
        enriched['content'] = self.normalize_text(record['content'])
        enriched['dates'] = self.extract_dates(enriched['content'])
        enriched['locations'] = self.extract_geolocation(enriched['content'])
        return enriched
