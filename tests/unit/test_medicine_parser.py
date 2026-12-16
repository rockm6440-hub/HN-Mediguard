import unittest
from app.ai.document_reader.medicine_parser import MedicineParser


class TestMedicineParser(unittest.TestCase):

    def setUp(self):
        self.parser = MedicineParser()

    def test_separate_medicine_directions(self):
        text = """
        Metformin 500 mg - one tablet twice daily
        Amoxicillin 250 mg - one capsule three times daily
        """

        results = self.parser.parse(text)

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["medicine_name"], "Metformin")
        self.assertEqual(results[0]["frequency"], "twice daily")
        self.assertEqual(results[1]["medicine_name"], "Amoxicillin")
        self.assertEqual(results[1]["frequency"], "three times daily")

    def test_empty_document(self):
        self.assertEqual(self.parser.parse("No medicines found"), [])

    def test_duplicate_lines(self):
        text = """
        Metformin 500 mg - one tablet daily
        Metformin 500 mg - one tablet daily
        """
        self.assertEqual(len(self.parser.parse(text)), 1)


if __name__ == "__main__":
    unittest.main()
