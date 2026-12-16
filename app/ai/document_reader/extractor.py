
import io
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

    def extract(self, file_bytes, filename):

        extension = Path(filename).suffix.lower()

        if extension in {".jpg", ".jpeg", ".png", ".webp"}:
            return self.extract_image(file_bytes)

        if extension == ".pdf":
            return self.extract_pdf(file_bytes)

        raise ValueError("Unsupported file format")
