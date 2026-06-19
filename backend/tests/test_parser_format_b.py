"""
Golden test for Format B parser.
Requires the anonymised sample PDF at data/samples/ or Desktop.
The PDF is not committed to git (real student data).
"""
from datetime import date
from pathlib import Path

import pytest

_CANDIDATES = [
    Path("data/samples/PDF_RESULTADOS_AC202536138812.pdf"),
    Path("C:/Users/Local PC/Desktop/PDF_RESULTADOS_AC202536138812.pdf"),
]
SAMPLE_PDF = next((p for p in _CANDIDATES if p.exists()), None)


@pytest.fixture(scope="module")
def extracted_text():
    pytest.importorskip("pdfplumber")
    import pdfplumber

    with pdfplumber.open(SAMPLE_PDF) as pdf:
        return "\n".join(p.extract_text() or "" for p in pdf.pages)


@pytest.mark.skipif(SAMPLE_PDF is None, reason="Sample PDF not available")
def test_format_detection(extracted_text):
    from app.services.field_parser import detect_format, PDF_FORMAT_B

    assert detect_format(extracted_text) == PDF_FORMAT_B


@pytest.mark.skipif(SAMPLE_PDF is None, reason="Sample PDF not available")
def test_extraction_result(extracted_text):
    from app.services.field_parser import ParserFormatB

    r = ParserFormatB().parse(extracted_text)

    assert r.full_name == "Yernando Jose Prieto Añez"
    assert r.document_type == "PPT"
    assert r.document_number == "5357535"
    assert r.snp == "AC202536138812"
    assert r.exam_date == date(2025, 8, 10)
    assert r.municipality == "Santa Marta"
    assert r.department == "Magdalena"
    assert r.dane_code == "147001007204"
    assert r.school == "Institucion Educativa Distrital Juan Maiguel De Osuna"

    assert r.global_score == 237
    assert r.global_percentile == 37

    assert r.reading_critical == 45.0
    assert r.reading_percentile == 20
    assert r.mathematics == 53.0
    assert r.mathematics_percentile == 49
    assert r.social_citizens == 40.0
    assert r.social_percentile == 29
    assert r.natural_sciences == 51.0
    assert r.science_percentile == 50
    assert r.english == 48.0
    assert r.english_percentile == 38
    assert r.english_level == "A1"


@pytest.mark.skipif(SAMPLE_PDF is None, reason="Sample PDF not available")
def test_score_consistency(extracted_text):
    from app.services.field_parser import ParserFormatB, check_score_consistency

    r = ParserFormatB().parse(extracted_text)
    assert check_score_consistency(r), (
        f"global={r.global_score} should be consistent with subject scores"
    )


@pytest.mark.skipif(SAMPLE_PDF is None, reason="Sample PDF not available")
def test_pdf_extractor_method(extracted_text):
    from app.services.pdf_extractor import PDFExtractorService

    result = PDFExtractorService.extract(SAMPLE_PDF)
    assert result.method == "DIGITAL"
    assert result.page_count == 5
    assert len(result.text) > 50
