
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

            key = (name.casefold(), strength.group().casefold())

            if key in seen:
                continue

            seen.add(key)

            medicines.append({
                "medicine_name": name,
                "strength": strength.group().strip(),
                "dosage": dosage.group() if dosage else None,
                "frequency": frequency.group() if frequency else None,
                "source_text": line.strip(),
                "verification_required": True
            })

        return medicines
