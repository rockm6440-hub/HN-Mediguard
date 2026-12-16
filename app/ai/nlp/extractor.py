import re


class ClinicalNLPExtractor:

    MEDICAL_PATTERNS = {
        "allergy": r"\b(?:allergic to|allergy to|allergies:?)\s+([^.\n]+)",
        "condition": r"\b(?:diagnosed with|history of|suffering from)\s+([^.\n]+)",
        "duration": r"\b(?:for\s+)?(\d+\s*(?:days?|weeks?|months?))\b",
        "frequency": r"\b(once daily|twice daily|three times daily|"
                     r"thrice daily|every \d+ hours?)\b",
    }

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

        results["review_required"] = True
        results["source_text"] = text

        return results
