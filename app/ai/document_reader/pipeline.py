
from app.ai.document_reader.extractor import PrescriptionExtractor
from app.ai.document_reader.medicine_parser import MedicineParser
from app.ai.drug_interactions.normalizer import get_rxnorm_normalizer


class PrescriptionPipeline:

    def __init__(self):
        self.extractor = PrescriptionExtractor()
        self.parser = MedicineParser()
        self.normalizer = get_rxnorm_normalizer()

    def process(self, file_bytes, filename):
        text = self.extractor.extract(file_bytes, filename)
        medicines = self.parser.parse(text)

        for medicine in medicines:
            medicine["normalization"] = self.normalizer.normalize(
                medicine["medicine_name"]
            )

        return {
            "filename": filename,
            "extracted_text": text,
            "medicines": medicines,
            "medicine_count": len(medicines),
            "verification_required": True
        }
