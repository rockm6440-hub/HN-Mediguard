import json
import re
from pathlib import Path


class DailyMedEvidence:

    def __init__(self, data_path=None):
        self.data_path = data_path or (
            Path(__file__).resolve().parents[3]
            / "data/processed/dailymed_label_evidence.json"
        )

        with open(self.data_path, encoding="utf-8") as file:
            self.records = json.load(file)

    @staticmethod
    def normalize(value):
        return re.sub(r"[^a-z0-9]", "", value.lower())

    def search(self, medicine_name, limit=5):
        query = self.normalize(medicine_name)
        results = []

        for record in self.records:
            searchable = " ".join([
                record.get("medicine_searched", ""),
                record.get("label_title", ""),
                " ".join(
                    section.get("text", "")
                    for section in record.get("sections", [])
                )
            ])

            if query and query in self.normalize(searchable):
                results.append(record)

            if len(results) >= limit:
                break

        return results
