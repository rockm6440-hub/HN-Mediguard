import unittest

from app.ai.nlp.extractor import ClinicalNLPExtractor
from app.ai.nlp.patient_assistant import PatientAssistant
from app.ai.explainability.explainer import MedicationExplainer
from app.ai.visualization.dashboard import MedicationDashboard


class TestNewAI(unittest.TestCase):

    def setUp(self):
        self.assessment = {
            "medications": ["Abacavir", "Cabozantinib"],
            "findings": [{
                "type": "drug_interaction",
                "medicine_a": "Abacavir",
                "medicine_b": "Cabozantinib",
                "severity": "Moderate",
                "evidence_source": "DDInter",
                "message": "Clinical review required."
            }],
            "finding_count": 1,
            "clinical_review_required": True,
            "interaction_assessment": {
                "interactions": [{
                    "medicine_a": "Abacavir",
                    "medicine_b": "Cabozantinib",
                    "severity": "Moderate",
                    "status": "interaction_recorded"
                }]
            }
        }

    def test_nlp(self):
        result = ClinicalNLPExtractor().extract(
            "Allergic to penicillin. Take 500 mg twice daily."
        )
        self.assertTrue(result["allergy"])
        self.assertTrue(result["dosages"])

    def test_nlp_extracts_laboratory_values_and_dates(self):
        result = ClinicalNLPExtractor().extract(
            "Laboratory report. Glucose: 110 mg/dL. "
            "Prescription date: 2026-12-17. "
            "Prescriber: Dr. Example Clinician"
        )
        self.assertEqual(result["laboratory_values"][0]["label"], "Glucose")
        self.assertEqual(result["laboratory_values"][0]["unit"], "mg/dL")
        self.assertEqual(result["prescription_date"], ["2026-12-17"])
        self.assertIn("Dr. Example Clinician", result["prescribing_clinician"])

    def test_explainer(self):
        result = MedicationExplainer().explain(self.assessment)
        self.assertEqual(result["finding_count"], 1)

    def test_visualization(self):
        result = MedicationDashboard().generate(self.assessment)
        self.assertEqual(
            result["medication_summary"]["total_interactions"], 1
        )

    def test_patient_assistant(self):
        result = PatientAssistant().answer(
            "What medicines am I taking?",
            {"assessment": self.assessment}
        )
        self.assertIn("Abacavir", result["answer"])


if __name__ == "__main__":
    unittest.main()
