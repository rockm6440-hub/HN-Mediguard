import unittest
from app.ai.drug_interactions.engine import DrugInteractionEngine


class TestDrugInteractionEngine(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.engine = DrugInteractionEngine()

    def test_known_interaction(self):
        result = self.engine.check_interactions(
            ["Abacavir", "Cabozantinib"]
        )
        item = result["interactions"][0]
        self.assertEqual(item["status"], "interaction_recorded")
        self.assertEqual(item["severity"], "Moderate")
        self.assertTrue(item["clinical_review_required"])

    def test_pair_order_independent(self):
        a = self.engine.check_interactions(
            ["Abacavir", "Cabozantinib"]
        )
        b = self.engine.check_interactions(
            ["Cabozantinib", "Abacavir"]
        )
        self.assertEqual(
            a["interactions"][0]["severity"],
            b["interactions"][0]["severity"]
        )

    def test_unknown_pair(self):
        result = self.engine.check_interactions(
            ["Cabozantinib", "Cladribine"]
        )
        self.assertEqual(
            result["interactions"][0]["status"],
            "not_found_in_dataset"
        )
        self.assertTrue(result["clinical_review_required"])

    def test_three_medicines(self):
        result = self.engine.check_interactions(
            ["Abacavir", "Cabozantinib", "Cladribine"]
        )
        self.assertEqual(result["pairs_checked"], 3)


if __name__ == "__main__":
    unittest.main()
