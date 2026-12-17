import unittest
import io
from zipfile import ZipFile

from app.ai.document_reader.extractor import PrescriptionExtractor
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

    def test_docx_text_extraction(self):
        xml = (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b'<w:document xmlns:w="http://schemas.openxmlformats.org/'
            b'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
            b'Metformin 500 mg - one tablet twice daily'
            b'</w:t></w:r></w:p></w:body></w:document>'
        )
        buffer = io.BytesIO()
        with ZipFile(buffer, "w") as archive:
            archive.writestr("word/document.xml", xml)

        text = PrescriptionExtractor().extract(
            buffer.getvalue(),
            "prescription.docx"
        )
        self.assertIn("Metformin 500 mg", text)


if __name__ == "__main__":
    unittest.main()
