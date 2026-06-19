from dataclasses import dataclass
from pathlib import Path

import pdfplumber

from app.config import settings
from app.services.ocr_extractor import OCRError, OCRExtractorService


class ExtractionError(Exception):
    pass


@dataclass
class ExtractionResult:
    text: str
    method: str
    page_count: int


class PDFExtractorService:

    @staticmethod
    def extract(path: str | Path) -> ExtractionResult:
        path = Path(path)
        if not path.exists():
            raise ExtractionError(f"Archivo no encontrado: {path}")

        try:
            with pdfplumber.open(path) as pdf:
                pages = [page.extract_text() or "" for page in pdf.pages]
                text = "\n".join(pages)
                page_count = len(pages)
        except Exception as e:
            raise ExtractionError(f"Error leyendo PDF: {e}") from e

        if len(text.strip()) < settings.PDF_TEXT_MIN_CHARS:
            try:
                ocr_text = OCRExtractorService.extract(path)
            except OCRError as e:
                raise ExtractionError(str(e)) from e
            return ExtractionResult(text=ocr_text, method="OCR", page_count=page_count)

        return ExtractionResult(text=text, method="DIGITAL", page_count=page_count)
