import unittest
import io
from zipfile import ZipFile
from unittest.mock import patch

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

        metadata = PrescriptionExtractor().extract_with_metadata(
            buffer.getvalue(),
            "prescription.docx"
        )
        self.assertEqual(metadata["pages"][0]["page_number"], 1)
        self.assertEqual(metadata["pages"][0]["method"], "xml_text")

    def test_malformed_docx_is_rejected(self):
        buffer = io.BytesIO()
        with ZipFile(buffer, "w") as archive:
            archive.writestr("[Content_Types].xml", "<Types/>")

        with self.assertRaises(ValueError):
            PrescriptionExtractor().extract(
                buffer.getvalue(),
                "broken.docx"
            )

    def test_parse_pages_tracks_source_page_and_status(self):
        medicines = self.parser.parse_pages([
            {
                "page_number": 2,
                "method": "ocr",
                "ocr_confidence": 91.5,
                "text": "Previous Metformin 500 mg - one tablet twice daily"
            }
        ])
        self.assertEqual(medicines[0]["source_page"], 2)
        self.assertEqual(medicines[0]["source_method"], "ocr")
        self.assertEqual(medicines[0]["status"], "historical")

    def test_image_ocr_failure_is_explicit(self):
        from PIL import Image
        import pytesseract

        buffer = io.BytesIO()
        Image.new("RGB", (10, 10), "white").save(buffer, format="PNG")

        with patch(
            "app.ai.document_reader.extractor.pytesseract.image_to_string",
            side_effect=pytesseract.TesseractNotFoundError()
        ):
            with self.assertRaises(pytesseract.TesseractNotFoundError):
                PrescriptionExtractor().extract_image_with_metadata(
                    buffer.getvalue()
                )


if __name__ == "__main__":
    unittest.main()
