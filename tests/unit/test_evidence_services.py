import unittest

from app.ai.drug_information.dailymed_evidence import DailyMedEvidence
from app.ai.drug_information.medlineplus_evidence import MedlinePlusEvidence


class TestEvidenceServices(unittest.TestCase):

    def setUp(self):
        self.dailymed = DailyMedEvidence()
        self.medlineplus = MedlinePlusEvidence()

    def test_dailymed_dataset_loaded(self):
        self.assertEqual(len(self.dailymed.records), 5)

    def test_dailymed_metformin_lookup(self):
        results = self.dailymed.search("metformin")
        self.assertTrue(results)
        self.assertEqual(results[0]["source"], "DailyMed")

    def test_medlineplus_dataset_loaded(self):
        self.assertEqual(len(self.medlineplus.records), 2033)

    def test_medlineplus_diabetes_lookup(self):
        results = self.medlineplus.search("diabetes")
        self.assertTrue(results)
        self.assertEqual(results[0]["source"], "MedlinePlus")

    def test_unknown_topic(self):
        self.assertEqual(
            self.medlineplus.search("unknown_topic_xyz"),
            []
        )


if __name__ == "__main__":
    unittest.main()
