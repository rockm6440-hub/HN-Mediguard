
import io
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image


class PrescriptionExtractor:

    MAX_PDF_PAGES = 50
    MAX_IMAGE_PIXELS = 50_000_000
    MAX_DOCX_XML_BYTES = 5 * 1024 * 1024
    MAX_DOCX_ENTRIES = 1000
    MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024

    @staticmethod
    def _ocr_text_and_confidence(image):
        text = pytesseract.image_to_string(image).strip()
        try:
            data = pytesseract.image_to_data(
                image,
                output_type=pytesseract.Output.DICT
            )
            confidences = [
                float(value)
                for value in data.get("conf", [])
                if str(value).replace(".", "", 1).isdigit()
                and float(value) >= 0
            ]
            confidence = (
                round(sum(confidences) / len(confidences), 2)
                if confidences else None
            )
        except (OSError, ValueError, TypeError):
            confidence = None
        return text, confidence

    def extract_image_with_metadata(self, file_bytes):
        image = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        if image.width * image.height > self.MAX_IMAGE_PIXELS:
            raise ValueError("Image dimensions exceed the processing limit")

        text, confidence = self._ocr_text_and_confidence(image)
        return {
            "text": text,
            "pages": [{
                "page_number": 1,
                "source": "image",
                "method": "ocr",
                "text": text,
                "ocr_confidence": confidence
            }],
            "extraction_method": "ocr",
            "ocr_confidence": confidence
        }

    def extract_pdf_with_metadata(self, file_bytes):
        document = pymupdf.open(
            stream=file_bytes,
            filetype="pdf"
        )

        if document.page_count > self.MAX_PDF_PAGES:
            document.close()
            raise ValueError(
                f"PDF exceeds the {self.MAX_PDF_PAGES}-page processing limit"
            )

        pages = []
        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text().strip()

            if page_text:
                pages.append({
                    "page_number": page_number,
                    "source": "pdf",
                    "method": "native_text",
                    "text": page_text,
                    "ocr_confidence": None
                })
            else:
                pixmap = page.get_pixmap(dpi=200)
                image = Image.open(
                    io.BytesIO(pixmap.tobytes("png"))
                )
                page_text, confidence = self._ocr_text_and_confidence(image)
                pages.append({
                    "page_number": page_number,
                    "source": "pdf",
                    "method": "ocr",
                    "text": page_text,
                    "ocr_confidence": confidence
                })

        document.close()
        return {
            "text": "\n".join(page["text"] for page in pages).strip(),
            "pages": pages,
            "extraction_method": "pdf",
            "ocr_confidence": (
                round(
                    sum(
                        page["ocr_confidence"]
                        for page in pages
                        if page["ocr_confidence"] is not None
                    ) / sum(
                        page["ocr_confidence"] is not None
                        for page in pages
                    ),
                    2
                )
                if any(
                    page["ocr_confidence"] is not None
                    for page in pages
                ) else None
            )
        }

    def extract_docx_with_metadata(self, file_bytes):
        try:
            with ZipFile(io.BytesIO(file_bytes)) as archive:
                entries = archive.infolist()
                if len(entries) > self.MAX_DOCX_ENTRIES:
                    raise ValueError("DOCX contains too many archive entries")
                if sum(item.file_size for item in entries) > (
                    self.MAX_DOCX_UNCOMPRESSED_BYTES
                ):
                    raise ValueError("DOCX uncompressed size exceeds the limit")

                document_entry = next(
                    (
                        item for item in entries
                        if item.filename == "word/document.xml"
                    ),
                    None
                )
                if (
                    document_entry is None
                    or document_entry.file_size > self.MAX_DOCX_XML_BYTES
                ):
                    raise ValueError(
                        "DOCX document XML is missing or exceeds the limit"
                    )
                document_xml = archive.read("word/document.xml")
        except (BadZipFile, KeyError, OSError, RuntimeError) as error:
            raise ValueError("The DOCX file is invalid or incomplete") from error

        try:
            root = ET.fromstring(document_xml)
        except ET.ParseError as error:
            raise ValueError("The DOCX document XML is invalid") from error

        namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paragraphs = []
        for paragraph in root.findall(".//w:p", namespace):
            pieces = []
            for node in paragraph.iter():
                if node.tag == "{%s}t" % namespace["w"]:
                    pieces.append(node.text or "")
                elif node.tag == "{%s}tab" % namespace["w"]:
                    pieces.append("\t")
                elif node.tag == "{%s}br" % namespace["w"]:
                    pieces.append("\n")
            text = "".join(pieces).strip()
            if text:
                paragraphs.append(text)

        text = "\n".join(paragraphs).strip()
        return {
            "text": text,
            "pages": [{
                "page_number": 1,
                "source": "docx",
                "method": "xml_text",
                "text": text,
                "ocr_confidence": None
            }],
            "extraction_method": "docx_xml",
            "ocr_confidence": None
        }

    def extract_with_metadata(self, file_bytes, filename):
        extension = Path(filename).suffix.lower()

        if extension in {".jpg", ".jpeg", ".png", ".webp"}:
            return self.extract_image_with_metadata(file_bytes)
        if extension == ".pdf":
            return self.extract_pdf_with_metadata(file_bytes)
        if extension == ".docx":
            return self.extract_docx_with_metadata(file_bytes)
        raise ValueError("Unsupported file format")

    def extract_image(self, file_bytes):
        return self.extract_image_with_metadata(file_bytes)["text"]

    def extract_pdf(self, file_bytes):
        return self.extract_pdf_with_metadata(file_bytes)["text"]

    def extract_docx(self, file_bytes):
        return self.extract_docx_with_metadata(file_bytes)["text"]

    def extract(self, file_bytes, filename):

        return self.extract_with_metadata(file_bytes, filename)["text"]
