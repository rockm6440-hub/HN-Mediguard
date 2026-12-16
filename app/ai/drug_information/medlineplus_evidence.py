import json
import re
from pathlib import Path
from html import unescape


class MedlinePlusEvidence:

    def __init__(self, data_path=None):
        self.data_path = data_path or (
            Path(__file__).resolve().parents[3]
            / "data/processed/medlineplus_topics.json"
        )

        with open(self.data_path, encoding="utf-8") as file:
            self.records = json.load(file)

    @staticmethod
    def normalize(value):
        return re.sub(r"[^a-z0-9]", "", value.lower())

    @staticmethod
    def clean_html(value):
        return unescape(re.sub(r"<[^>]+>", " ", value)).strip()

    def search(self, query, limit=5):
        term = self.normalize(query)
        results = []

        for record in self.records:
            searchable = " ".join([
                record.get("title", ""),
                " ".join(record.get("also_called", [])),
                self.clean_html(record.get("summary", ""))
            ])

            if term and term in self.normalize(searchable):
                results.append({
                    "source": "MedlinePlus",
                    "title": record.get("title"),
                    "url": record.get("url"),
                    "language": record.get("language"),
                    "summary": self.clean_html(
                        record.get("summary", "")
                    ),
                    "also_called": record.get("also_called", [])
                })

            if len(results) >= limit:
                break

        return results
