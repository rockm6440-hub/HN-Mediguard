import unittest
from app.ai.drug_information.label_evidence import OpenFDALabelEvidence


class TestOpenFDAEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = OpenFDALabelEvidence()

    def test_dataset_loaded(self):
        self.assertEqual(len(self.evidence.records), 987)

    def test_acetaminophen_lookup(self):
        results = self.evidence.search("acetaminophen")
        self.assertGreater(len(results), 0)

    def test_unknown_medicine(self):
        results = self.evidence.search("unknown_medicine_xyz")
        self.assertEqual(results, [])

    def test_evidence_has_source(self):
        results = self.evidence.search("acetaminophen")
        self.assertTrue(all(x["source"] == "openFDA" for x in results))

    def test_empty_query(self):
        self.assertEqual(self.evidence.search(""), [])


if __name__ == "__main__":
    unittest.main()
