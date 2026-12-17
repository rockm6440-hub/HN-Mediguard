import json


class MedicationReconciler:
    """Separate current, historical, discontinued and unverified entries."""

    @staticmethod
    def _parse(value):
        if isinstance(value, dict):
            return value
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, dict) else {}
            except (ValueError, TypeError):
                return {}
        return {}

    @staticmethod
    def _status(item):
        status = str(item.get("status", "")).casefold().strip()
        if status in {"active", "historical", "discontinued", "unverified"}:
            return status

        source = str(item.get("source_text", "")).casefold()
        if any(term in source for term in (
            "discontinued", "stopped", "no longer taking"
        )):
            return "discontinued"
        if any(term in source for term in (
            "previous", "past", "historical", "formerly"
        )):
            return "historical"
        if any(term in source for term in (
            "current", "active", "take", "taking"
        )):
            return "active"
        return "unverified"

    def _entries_from_record(self, record):
        parsed = self._parse(record)
        entries = []
        document = parsed.get("document", {})
        structured = parsed.get("structured_record", {})

        candidates = []
        if isinstance(document, dict):
            candidates.extend(document.get("medicines", []) or [])
        if isinstance(structured, dict):
            candidates.extend(structured.get("medications", []) or [])
        candidates.extend(parsed.get("medicines", []) or [])

        for item in candidates:
            if isinstance(item, str):
                item = {"medicine_name": item}
            if not isinstance(item, dict):
                continue
            name = item.get("medicine_name") or item.get("name")
            if not isinstance(name, str) or not name.strip():
                continue
            entry = {
                "medicine_name": name.strip(),
                "status": self._status(item),
                "source_page": item.get("source_page"),
                "source_text": item.get("source_text"),
                "verification_required": bool(
                    item.get("verification_required", True)
                )
            }
            entries.append(entry)

        return entries

    def reconcile(self, records, new_medicines=None):
        entries = []
        for record in records or []:
            entries.extend(self._entries_from_record(record))

        for item in new_medicines or []:
            if isinstance(item, str):
                item = {"medicine_name": item}
            if not isinstance(item, dict):
                continue
            name = item.get("medicine_name") or item.get("name")
            if isinstance(name, str) and name.strip():
                entries.append({
                    "medicine_name": name.strip(),
                    "status": self._status(item),
                    "source_page": item.get("source_page"),
                    "source_text": item.get("source_text"),
                    "verification_required": bool(
                        item.get("verification_required", True)
                    )
                })

        unique = {}
        for entry in entries:
            key = entry["medicine_name"].casefold()
            unique.setdefault(key, entry)

        categorized = {
            "active": [],
            "historical": [],
            "discontinued": [],
            "unverified": []
        }
        for entry in unique.values():
            categorized[entry["status"]].append(entry)

        assessment_medicines = [
            entry["medicine_name"]
            for status in ("active", "unverified")
            for entry in categorized[status]
        ]

        return {
            "active": categorized["active"],
            "historical": categorized["historical"],
            "discontinued": categorized["discontinued"],
            "unverified": categorized["unverified"],
            "all": list(unique.values()),
            "assessment_medicines": assessment_medicines,
            "historical_medicines": [
                item["medicine_name"] for item in categorized["historical"]
            ],
            "discontinued_medicines": [
                item["medicine_name"] for item in categorized["discontinued"]
            ],
            "limitations": (
                "Historical and discontinued entries are excluded from the "
                "current-pair interaction assessment. Statuses must be "
                "confirmed by a clinician."
            )
        }
