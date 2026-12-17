
from app.ai.document_reader.extractor import PrescriptionExtractor
from app.ai.document_reader.medicine_parser import MedicineParser
from app.ai.drug_interactions.normalizer import get_rxnorm_normalizer


class PrescriptionPipeline:

    def __init__(self):
        self.extractor = PrescriptionExtractor()
        self.parser = MedicineParser()
        self.normalizer = get_rxnorm_normalizer()

    def process(self, file_bytes, filename):
        extraction = self.extractor.extract_with_metadata(
            file_bytes,
            filename
        )
        text = extraction["text"]
        medicines = self.parser.parse_pages(extraction["pages"])

        for medicine in medicines:
            medicine["normalization"] = self.normalizer.normalize(
                medicine["medicine_name"]
            )

        return {
            "filename": filename,
            "extracted_text": text,
            "pages": extraction["pages"],
            "extraction_method": extraction["extraction_method"],
            "ocr_confidence": extraction["ocr_confidence"],
            "medicines": medicines,
            "medicine_count": len(medicines),
            "record_type": self._record_type(text, medicines),
            "verification_required": True
        }

    @staticmethod
    def _record_type(text, medicines):
        lowered = text.casefold()
        if "discharge summary" in lowered:
            return "discharge_summary"
        if any(term in lowered for term in (
            "laboratory report", "lab report", "laboratory results"
        )):
            return "laboratory_report"
        if medicines:
            return "prescription"
        return "medical_report"
