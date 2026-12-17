import re


class ClinicalNLPExtractor:

    MEDICAL_PATTERNS = {
        "allergy": r"\b(?:allergic to|allergy to|allergies:?)\s+([^.\n]+)",
        "condition": r"\b(?:diagnosed with|history of|suffering from)\s+([^.\n]+)",
        "duration": r"\b(?:for\s+)?(\d+\s*(?:days?|weeks?|months?))\b",
        "frequency": r"\b(once daily|twice daily|three times daily|"
                     r"thrice daily|every \d+ hours?)\b",
    }

    LABORATORY_PATTERN = re.compile(
        r"\b("
        r"glucose|hemoglobin|creatinine|sodium|potassium|"
        r"cholesterol|hdl|ldl|triglycerides|white blood cells|"
        r"platelets|bilirubin|alt|ast"
        r")\s*(?:[:=-]\s*)?"
        r"(\d+(?:\.\d+)?)\s*"
        r"(mg/dl|mmol/l|g/dl|x10\^?9/l|x10\^?12/l|u/l|%)?",
        re.IGNORECASE
    )

    PRESCRIPTION_DATE_PATTERN = re.compile(
        r"\b(?:prescription date|date prescribed|date)\s*[:=-]?\s*"
        r"(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
        re.IGNORECASE
    )

    PRESCRIBING_CLINICIAN_PATTERN = re.compile(
        r"\b(?:prescriber|prescribing clinician|prescribing doctor|"
        r"physician)\s*[:=-]?\s*"
        r"(Dr\.?\s+[A-Za-z][A-Za-z .'-]{1,80}|"
        r"[A-Za-z][A-Za-z .'-]{1,80})",
        re.IGNORECASE
    )

    def extract(self, text):

        if not isinstance(text, str):
            raise TypeError("Clinical text must be a string")

        results = {}

        for key, pattern in self.MEDICAL_PATTERNS.items():
            results[key] = re.findall(
                pattern, text, re.IGNORECASE
            )

        results["dosages"] = re.findall(
            r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|iu)\b",
            text,
            re.IGNORECASE
        )

        results["laboratory_values"] = [
            {
                "label": match.group(1),
                "value": match.group(2),
                "unit": match.group(3) or None,
                "source_text": match.group(0).strip()
            }
            for match in self.LABORATORY_PATTERN.finditer(text)
        ]
        results["prescription_date"] = [
            match.strip()
            for match in self.PRESCRIPTION_DATE_PATTERN.findall(text)
        ]
        results["prescribing_clinician"] = [
            match.strip()
            for match in self.PRESCRIBING_CLINICIAN_PATTERN.findall(text)
        ]

        results["review_required"] = True
        results["source_text"] = text

        return results

    def extract_pages(self, pages):
        combined = self.extract(
            "\n".join(page.get("text", "") for page in pages)
        )
        laboratory_values = []
        for page in pages:
            page_result = self.extract(page.get("text", ""))
            for item in page_result["laboratory_values"]:
                item["source_page"] = page.get("page_number")
                item["source_method"] = page.get("method")
                laboratory_values.append(item)
        combined["laboratory_values"] = laboratory_values
        combined["source_pages"] = [
            {
                "page_number": page.get("page_number"),
                "method": page.get("method"),
                "ocr_confidence": page.get("ocr_confidence")
            }
            for page in pages
        ]
        return combined
