from app.ai.document_reader.pipeline import PrescriptionPipeline
from app.ai.assessment.engine import MedicationAssessmentEngine
from app.ai.nlp.extractor import ClinicalNLPExtractor
from app.ai.explainability.explainer import MedicationExplainer
from app.ai.visualization.dashboard import MedicationDashboard
from app.ai.drug_information.label_evidence import OpenFDALabelEvidence
from app.ai.drug_information.dailymed_evidence import DailyMedEvidence
from app.ai.drug_information.medlineplus_evidence import MedlinePlusEvidence


class MediGuardAI:

    def __init__(self):
        self.documents = PrescriptionPipeline()
        self.assessment = MedicationAssessmentEngine()
        self.nlp = ClinicalNLPExtractor()
        self.explainer = MedicationExplainer()
        self.dashboard = MedicationDashboard()
        self.label_evidence = OpenFDALabelEvidence()
        self.dailymed_evidence = DailyMedEvidence()
        self.medlineplus_evidence = MedlinePlusEvidence()

    def analyze_document(self, file_bytes, filename, patient=None):

        patient = patient or {}

        # 1. Read medical document.
        document = self.documents.process(file_bytes, filename)

        # 2. Extract clinical information.
        clinical_data = self.nlp.extract_pages(
            document["pages"]
        )

        # 3. Extract medication names.
        medicines = [
            item["medicine_name"]
            for item in document["medicines"]
        ]

        # 4. Assess medication safety.
        assessment = self.assessment.assess(
            medicines, patient
        )

        # 5. Retrieve FDA label evidence.
        label_evidence = {}

        for medicine in medicines:
            label_evidence[medicine] = (
                self.label_evidence.search(medicine)
            )

        # 6. Retrieve DailyMed label evidence.
        dailymed_evidence = {
            medicine: self.dailymed_evidence.search(medicine)
            for medicine in medicines
        }

        # 7. Retrieve patient education information.
        patient_education = {}
        for medicine in medicines:
            patient_education[medicine] = (
                self.medlineplus_evidence.search(medicine)
            )

        # 8. Generate explanations.
        explanations = self.explainer.explain(assessment)

        # 9. Generate visualization.
        visualization = self.dashboard.generate(assessment)

        structured_record = {
            "record_type": document["record_type"],
            "medications": document["medicines"],
            "allergies": clinical_data["allergy"],
            "documented_conditions": clinical_data["condition"],
            "laboratory_values": clinical_data["laboratory_values"],
            "prescription_date": clinical_data["prescription_date"],
            "prescribing_clinician": clinical_data["prescribing_clinician"],
            "verification_status": "unverified",
            "verification_required": True,
            "source_pages": document["pages"]
        }

        return {
            "document": document,
            "clinical_information": clinical_data,
            "structured_record": structured_record,
            "assessment": assessment,
            "fda_label_evidence": label_evidence,
            "dailymed_label_evidence": dailymed_evidence,
            "patient_education": patient_education,
            "explainability": explanations,
            "visualization": visualization,
            "clinical_review_required": True,
            "disclaimer": (
                "FDA label information is reference evidence, "
                "not a personalized treatment recommendation. "
                "Clinical decisions require qualified review."
            )
        }