import unittest

from app.ai.assessment.engine import MedicationAssessmentEngine


class TestMedicationAssessment(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.engine = MedicationAssessmentEngine()

    def test_interaction_assessment(self):
        result = self.engine.assess(
            ["Abacavir", "Cabozantinib", "Cladribine"],
            {
                "allergies": ["Penicillin"],
                "medical_history": ["Hypertension"],
                "date_of_birth": "1995-05-15"
            }
        )

        self.assertEqual(
            result["interaction_assessment"]["pairs_checked"], 3
        )
        self.assertTrue(result["clinical_review_required"])
        self.assertEqual(result["finding_count"], 3)

    def test_missing_patient_information(self):
        result = self.engine.assess(["Abacavir"], {})

        self.assertEqual(len(result["missing_information"]), 3)
        self.assertTrue(result["clinical_review_required"])

    def test_unresolved_medicine(self):
        result = self.engine.assess(
            ["not-a-real-medicine-xyz"],
            {
                "allergies": ["Penicillin"],
                "medical_history": ["Hypertension"],
                "date_of_birth": "1995-05-15"
            }
        )

        self.assertEqual(
            result["findings"][0]["type"], "unresolved_medicine"
        )
        self.assertTrue(result["clinical_review_required"])

    def test_allergy_match(self):
        result = self.engine.assess(
            ["Abacavir"],
            {
                "allergies": ["abacavir"],
                "medical_history": ["Hypertension"],
                "date_of_birth": "1995-05-15"
            }
        )

        self.assertTrue(
            any(f["type"] == "allergy_match"
                for f in result["findings"])
        )


if __name__ == "__main__":
    unittest.main()
