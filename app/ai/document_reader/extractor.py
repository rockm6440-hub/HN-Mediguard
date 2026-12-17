
import io
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image


class PrescriptionExtractor:

    def extract_image(self, file_bytes):
        image = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        text = pytesseract.image_to_string(image)
        return text.strip()

    def extract_pdf(self, file_bytes):
        document = pymupdf.open(
            stream=file_bytes,
            filetype="pdf"
        )

        extracted_text = []

        for page in document:
            page_text = page.get_text().strip()

            if page_text:
                extracted_text.append(page_text)
            else:
                pixmap = page.get_pixmap(dpi=200)
                image = Image.open(
                    io.BytesIO(pixmap.tobytes("png"))
                )
                page_text = pytesseract.image_to_string(image)
                extracted_text.append(page_text.strip())

        document.close()
        return "\n".join(extracted_text)

    def extract_docx(self, file_bytes):
        try:
            with ZipFile(io.BytesIO(file_bytes)) as archive:
                document_xml = archive.read("word/document.xml")
        except (BadZipFile, KeyError, OSError) as error:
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

        return "\n".join(paragraphs).strip()

    def extract(self, file_bytes, filename):

        extension = Path(filename).suffix.lower()

        if extension in {".jpg", ".jpeg", ".png", ".webp"}:
            return self.extract_image(file_bytes)

        if extension == ".pdf":
            return self.extract_pdf(file_bytes)

        if extension == ".docx":
            return self.extract_docx(file_bytes)

        raise ValueError("Unsupported file format")
