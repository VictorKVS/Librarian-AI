# Файл: agents/osint_plus/exporters.py
# 📁 Файл: agents/osint_plus/exporters.py
# 📌 Назначение: Экспорт обработанных OSINT-данных в различные форматы и хранилища
# 🔄 Используется в: collector.py, postprocessing, интеграциях
# 🧠 Внутри: DataExporter — класс для сериализации и передачи данных
#
# 🧥 Методы:
#   - to_json(data): сериализация в JSON-файл
#   - to_csv(data): сохранение в CSV
#   - to_elasticsearch(data): выгрузка в Elasticsearch (bulk-инсерты)
#
# 📥 Входные параметры:
#   - data: список словарей с полями статей
#   - output_dir: путь для сохранения (по умолчанию ./output)
#   - es_host: адрес Elasticsearch (по желанию)
#
# 📤 Выходные данные:
#   - JSON-файл, CSV-файл, документы в Elasticsearch
#
# 🧪 Пример вызова:
#     from agents.osint_plus.exporters import DataExporter
#     exporter = DataExporter()
#     exporter.to_csv(articles)
#     exporter.to_elasticsearch(articles, index="osint")
#
# 📦 Требования:
#     - elasticsearch, json, csv, logging

import json
import os
import csv
from typing import List, Dict
import logging
from elasticsearch import Elasticsearch

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

class DataExporter:
    def __init__(self, output_dir="./output", es_host=None):
        self.output_dir = output_dir
        self.es = Elasticsearch(es_host) if es_host else None
        os.makedirs(self.output_dir, exist_ok=True)

    def to_json(self, data: List[Dict], filename="osint_data.json"):
        path = os.path.join(self.output_dir, filename)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"Exported {len(data)} records to JSON: {path}")
        except Exception as e:
            logger.error(f"Error exporting to JSON: {e}")

    def to_csv(self, data: List[Dict], filename="osint_data.csv"):
        path = os.path.join(self.output_dir, filename)
        try:
            if data:
                with open(path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=data[0].keys())
                    writer.writeheader()
                    writer.writerows(data)
                logger.info(f"Exported {len(data)} records to CSV: {path}")
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")

    def to_elasticsearch(self, data: List[Dict], index="osint_articles"):
        if not self.es:
            logger.warning("Elasticsearch client not initialized")
            return
        try:
            for doc in data:
                self.es.index(index=index, document=doc)
            logger.info(f"Exported {len(data)} records to Elasticsearch index '{index}'")
        except Exception as e:
            logger.error(f"Error exporting to Elasticsearch: {e}")
