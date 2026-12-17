
import re


class MedicineParser:

    STRENGTH = re.compile(
        r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|iu)\b",
        re.IGNORECASE
    )

    DOSAGE = re.compile(
        r"\b(?:one|two|three|\d+)\s+(?:tablets?|capsules?|ml)\b",
        re.IGNORECASE
    )

    FREQUENCY = re.compile(
        r"\b(?:three times daily|twice daily|once daily|"
        r"thrice daily|twice|thrice|once|daily)\b",
        re.IGNORECASE
    )

    DURATION = re.compile(
        r"\b(?:for\s+)?(\d+\s*(?:days?|weeks?|months?|years?))\b",
        re.IGNORECASE
    )

    def parse(self, text):
        medicines = []
        seen = set()

        for line in text.splitlines():
            strength = self.STRENGTH.search(line)

            if not strength:
                continue

            name = line[:strength.start()].strip()
            name = re.sub(
                r"^MEDICINE\s*[:\-]?\s*",
                "",
                name,
                flags=re.IGNORECASE
            )

            # Remove OCR-generated punctuation around medicine names.
            name = re.sub(r"^[\W_]+|[\W_]+$", "", name)

            if not name:
                continue

            dosage = self.DOSAGE.search(line)
            frequency = self.FREQUENCY.search(line)
            duration = self.DURATION.search(line)
            lowered = line.casefold()

            if any(term in lowered for term in ("discontinued", "stopped", "no longer taking")):
                status = "discontinued"
            elif any(term in lowered for term in (
                "previous", "past", "historical", "formerly"
            )):
                status = "historical"
            elif any(term in lowered for term in (
                "current", "active", "take", "taking"
            )):
                status = "active"
            else:
                status = "unverified"

            key = (name.casefold(), strength.group().casefold())

            if key in seen:
                continue

            seen.add(key)

            medicines.append({
                "medicine_name": name,
                "strength": strength.group().strip(),
                "dosage": dosage.group() if dosage else None,
                "frequency": frequency.group() if frequency else None,
                "duration": duration.group(1) if duration else None,
                "status": status,
                "source_text": line.strip(),
                "verification_required": True
            })

        return medicines

    def parse_pages(self, pages):
        medicines = []
        for page in pages:
            page_medicines = self.parse(page.get("text", ""))
            for item in page_medicines:
                item["source_page"] = page.get("page_number")
                item["source_method"] = page.get("method")
                item["ocr_confidence"] = page.get("ocr_confidence")
            medicines.extend(page_medicines)
        return medicines
