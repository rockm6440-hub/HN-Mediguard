import json
import re
from pathlib import Path


class OpenFDALabelEvidence:
    def __init__(self, dataset_path=None):
        if dataset_path is None:
            dataset_path = (
                Path(__file__).resolve().parents[3]
                / "data/processed/openfda_label_evidence.json"
            )

        self.dataset_path = Path(dataset_path)
        self.records = json.loads(
            self.dataset_path.read_text(encoding="utf-8")
        )

    @staticmethod
    def normalize(value):
        return re.sub(r"[^a-z0-9]", "", str(value).lower())

    def search(self, medicine_name, limit=5):
        query = self.normalize(medicine_name)

        if not query:
            return []

        matches = []

        for record in self.records:
            names = (
                record.get("brand_names", [])
                + record.get("generic_names", [])
                + record.get("substances", [])
            )

            matched_names = [
                name for name in names
                if self.normalize(name) == query
            ]

            if matched_names:
                matches.append({
                    "source": record.get("source", "openFDA"),
                    "label_id": record.get("label_id"),
                    "set_id": record.get("set_id"),
                    "effective_time": record.get("effective_time"),
                    "matched_names": matched_names,
                    "sections": record.get("sections", {})
                })

            if len(matches) >= limit:
                break

        return matches
