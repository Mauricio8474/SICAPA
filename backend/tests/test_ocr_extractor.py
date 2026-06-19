"""
Sprint 4 — OCR extractor tests.

Two levels:
  1. Routing tests (always run): verify pdf_extractor delegates to OCR when
     pdfplumber extracts < MIN_CHARS, using monkeypatching — no OCR engine needed.
  2. Engine tests (skip if PaddleOCR absent or no scanned sample): verify accuracy
     and timing against a real scanned PDF.
"""
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Always-run: routing tests
# ---------------------------------------------------------------------------

def _fake_pdfplumber(text: str):
    """Return a pdfplumber context-manager mock that yields a single page."""
    mock_page = MagicMock()
    mock_page.extract_text.return_value = text
    mock_ctx = MagicMock()
    mock_ctx.pages = [mock_page]
    mock_ctx.__enter__ = lambda s: s
    mock_ctx.__exit__ = MagicMock(return_value=False)
    return mock_ctx


def test_short_text_routes_to_ocr(tmp_path, monkeypatch):
    """When pdfplumber extracts < MIN_CHARS, extract() must return method='OCR'."""
    import pdfplumber
    from app.services.pdf_extractor import PDFExtractorService

    fake_pdf = tmp_path / "scanned.pdf"
    fake_pdf.write_bytes(b"")  # empty file — pdfplumber.open is monkeypatched

    monkeypatch.setattr(pdfplumber, "open", lambda p: _fake_pdfplumber("X"))

    with patch(
        "app.services.pdf_extractor.OCRExtractorService.extract",
        return_value="Texto completo extraído por OCR con contenido suficiente",
    ):
        result = PDFExtractorService.extract(fake_pdf)

    assert result.method == "OCR"
    assert len(result.text) > 10


def test_digital_text_skips_ocr(tmp_path, monkeypatch):
    """When pdfplumber returns >= MIN_CHARS, OCRExtractorService must NOT be called."""
    import pdfplumber
    from app.services.pdf_extractor import PDFExtractorService

    fake_pdf = tmp_path / "digital.pdf"
    fake_pdf.write_bytes(b"")

    monkeypatch.setattr(pdfplumber, "open", lambda p: _fake_pdfplumber("A" * 100))

    with patch("app.services.pdf_extractor.OCRExtractorService.extract") as mock_ocr:
        result = PDFExtractorService.extract(fake_pdf)
        mock_ocr.assert_not_called()

    assert result.method == "DIGITAL"


def test_ocr_error_wraps_as_extraction_error(tmp_path, monkeypatch):
    """OCRError raised inside extract() must be re-raised as ExtractionError."""
    import pdfplumber
    from app.services.ocr_extractor import OCRError
    from app.services.pdf_extractor import ExtractionError, PDFExtractorService

    fake_pdf = tmp_path / "broken.pdf"
    fake_pdf.write_bytes(b"")

    monkeypatch.setattr(pdfplumber, "open", lambda p: _fake_pdfplumber("X"))

    with patch(
        "app.services.pdf_extractor.OCRExtractorService.extract",
        side_effect=OCRError("PaddleOCR no instalado"),
    ):
        with pytest.raises(ExtractionError, match="PaddleOCR no instalado"):
            PDFExtractorService.extract(fake_pdf)


# ---------------------------------------------------------------------------
# Conditional: real OCR engine tests
# ---------------------------------------------------------------------------

_ocr_available = False
try:
    import pypdfium2  # noqa: F401
    from paddleocr import PaddleOCR  # noqa: F401

    _ocr_available = True
except ImportError:
    pass

_SCANNED_CANDIDATES = [
    Path("data/samples/scanned_test.pdf"),
]
_scanned_sample = next((p for p in _SCANNED_CANDIDATES if p.exists()), None)

_skip_no_engine = pytest.mark.skipif(
    not _ocr_available,
    reason="PaddleOCR / pypdfium2 no están instalados",
)
_skip_no_sample = pytest.mark.skipif(
    _scanned_sample is None,
    reason="No hay muestra PDF escaneado en data/samples/scanned_test.pdf",
)


@_skip_no_engine
def test_ocr_module_importable():
    """OCRExtractorService must be importable when PaddleOCR is installed."""
    from app.services.ocr_extractor import OCRExtractorService  # noqa: F401

    assert OCRExtractorService is not None


@_skip_no_engine
@_skip_no_sample
def test_ocr_extracts_nonempty_text():
    """OCR must return >= 50 chars from a scanned PDF."""
    from app.services.ocr_extractor import OCRExtractorService

    text = OCRExtractorService.extract(_scanned_sample)
    assert len(text.strip()) >= 50, f"OCR devolvió solo {len(text.strip())} chars"


@_skip_no_engine
@_skip_no_sample
def test_ocr_timing():
    """OCR must finish in <= 30 s (Sprint 4 acceptance criterion)."""
    import time

    from app.services.ocr_extractor import OCRExtractorService

    start = time.perf_counter()
    OCRExtractorService.extract(_scanned_sample)
    elapsed = time.perf_counter() - start
    assert elapsed <= 30, f"OCR tardó {elapsed:.1f}s — límite Sprint 4: 30s"


@_skip_no_engine
@_skip_no_sample
def test_ocr_full_pipeline():
    """End-to-end: scanned PDF → OCR → detect_format must return B or C."""
    from app.services.field_parser import PDF_FORMAT_B, PDF_FORMAT_C, detect_format
    from app.services.pdf_extractor import PDFExtractorService

    result = PDFExtractorService.extract(_scanned_sample)
    assert result.method == "OCR"
    fmt = detect_format(result.text)
    assert fmt in (PDF_FORMAT_B, PDF_FORMAT_C), f"Formato inesperado: {fmt}"
