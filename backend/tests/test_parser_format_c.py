"""
Sprint 3 — Format C (pre-2020) parser tests.

Two levels:
  1. Fixture tests (always run): use a synthetic text block that mirrors
     the real pdfplumber output documented in docs/pdf_formats/format_C_pre2020.md.
  2. Golden tests (skip if PDF absent): use the actual anonymised sample PDF.

Arrow glyphs (‣ U+2023, ⮝ U+2B9D) are included in the fixture because the doc
was built from a real extraction; they are made optional in the parser.
"""
from datetime import date
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Synthetic text fixture — mirrors docs/pdf_formats/format_C_pre2020.md
# ---------------------------------------------------------------------------
_FIXTURE_TEXT = """\
REPORTE DE RESULTADOS INDIVIDUAL •SABER 11•

Fecha de aplicación del examen: 10 DE MARZO DE 2019
Fecha de publicación de resultados: 11 DE MAYO DE 2019
Número de registro: AC201910879593
Apellidos y nombres: GONZÁLEZ GONZÁLEZ FABIO ANDRES
Identificación: TI 1004461783
Número y fecha acta de grado*: 04 - 06/12/2018

PUNTAJE GLOBAL
De 500 puntos posibles, su puntaje global es ‣ 284

¿EN QUÉ PERCENTIL ME ENCUENTRO?
⮝Con respecto a los estudiantes del país, usted está aquí.
⮝50

Prueba | De 100 puntos posibles, su puntaje es | ¿EN QUÉ PERCENTIL ME ENCUENTRO?
Lectura crítica    58  ⮝48
Matemáticas        69  ⮝76
Sociales y ciudadanas  57  ⮝54
Ciencias naturales  46  ⮝30
Inglés              48  ⮝30

Lectura crítica    3
Matemáticas        3
Sociales y ciudadanas  3
Ciencias naturales  2
Inglés             A1
"""

# Same fixture without arrow glyphs — validates the optional-glyph fallback paths
_FIXTURE_NO_ARROWS = """\
REPORTE DE RESULTADOS INDIVIDUAL •SABER 11•

Fecha de aplicación del examen: 10 DE MARZO DE 2019
Número de registro: AC201910879593
Apellidos y nombres: GONZÁLEZ GONZÁLEZ FABIO ANDRES
Identificación: TI 1004461783

PUNTAJE GLOBAL
De 500 puntos posibles, su puntaje global es 284

Con respecto a los estudiantes del país, usted está aquí.
50

Lectura crítica    58  48
Matemáticas        69  76
Sociales y ciudadanas  57  54
Ciencias naturales  46  30
Inglés              48  30

Inglés             A1
"""


# ---------------------------------------------------------------------------
# Fixture tests (always run)
# ---------------------------------------------------------------------------

def test_format_detection():
    from app.services.field_parser import detect_format, PDF_FORMAT_C

    assert detect_format(_FIXTURE_TEXT) == PDF_FORMAT_C


def test_format_detection_no_arrows():
    from app.services.field_parser import detect_format, PDF_FORMAT_C

    assert detect_format(_FIXTURE_NO_ARROWS) == PDF_FORMAT_C


def test_parsing_fields():
    from app.services.field_parser import ParserFormatC

    r = ParserFormatC().parse(_FIXTURE_TEXT)

    assert r.full_name == "GONZÁLEZ GONZÁLEZ FABIO ANDRES"
    assert r.document_type == "TI"
    assert r.document_number == "1004461783"
    assert r.snp == "AC201910879593"
    assert r.exam_date == date(2019, 3, 10)

    assert r.municipality is None
    assert r.department is None
    assert r.dane_code is None
    assert r.school is None

    assert r.global_score == 284
    assert r.global_percentile == 50

    assert r.reading_critical == 58.0
    assert r.reading_percentile == 48
    assert r.mathematics == 69.0
    assert r.mathematics_percentile == 76
    assert r.social_citizens == 57.0
    assert r.social_percentile == 54
    assert r.natural_sciences == 46.0
    assert r.science_percentile == 30
    assert r.english == 48.0
    assert r.english_percentile == 30
    assert r.english_level == "A1"


def test_parsing_no_arrows():
    from app.services.field_parser import ParserFormatC

    r = ParserFormatC().parse(_FIXTURE_NO_ARROWS)

    assert r.global_score == 284
    assert r.reading_critical == 58.0
    assert r.mathematics == 69.0
    assert r.english_level == "A1"


def test_score_consistency():
    from app.services.field_parser import ParserFormatC, check_score_consistency

    r = ParserFormatC().parse(_FIXTURE_TEXT)
    assert check_score_consistency(r), (
        f"global={r.global_score} debería ser consistente con los puntajes por área"
    )


def test_field_parser_service_routes_format_c():
    from app.services.field_parser import FieldParserService, PDF_FORMAT_C

    r = FieldParserService.parse(_FIXTURE_TEXT, PDF_FORMAT_C)
    assert r.global_score == 284
    assert r.pdf_format == PDF_FORMAT_C


def test_format_a_still_rejected():
    from app.services.field_parser import detect_format, PDF_FORMAT_A

    text = "Reporte general  Imprimir PDF algo más"
    assert detect_format(text) == PDF_FORMAT_A


def test_format_b_not_confused_with_c():
    from app.services.field_parser import detect_format, PDF_FORMAT_B

    text = "Datos del evaluado\nNúmero de registro: AC202536138812"
    assert detect_format(text) == PDF_FORMAT_B


# ---------------------------------------------------------------------------
# Golden tests — require actual sample PDF
# ---------------------------------------------------------------------------

_CANDIDATES_C = [
    Path("data/samples/AC201910879593_1.pdf"),
    Path("C:/Users/Local PC/Desktop/AC201910879593_1.pdf"),
]
SAMPLE_PDF_C = next((p for p in _CANDIDATES_C if p.exists()), None)


@pytest.fixture(scope="module")
def extracted_text_c():
    pytest.importorskip("pdfplumber")
    import pdfplumber

    with pdfplumber.open(SAMPLE_PDF_C) as pdf:
        return "\n".join(p.extract_text() or "" for p in pdf.pages)


@pytest.mark.skipif(SAMPLE_PDF_C is None, reason="Sample PDF AC201910879593_1.pdf not available")
def test_golden_format_detection(extracted_text_c):
    from app.services.field_parser import detect_format, PDF_FORMAT_C

    assert detect_format(extracted_text_c) == PDF_FORMAT_C


@pytest.mark.skipif(SAMPLE_PDF_C is None, reason="Sample PDF AC201910879593_1.pdf not available")
def test_golden_extraction(extracted_text_c):
    from app.services.field_parser import ParserFormatC

    r = ParserFormatC().parse(extracted_text_c)

    assert r.snp == "AC201910879593"
    assert r.document_type == "TI"
    assert r.document_number == "1004461783"
    assert r.exam_date == date(2019, 3, 10)
    assert r.global_score == 284
    assert r.global_percentile == 50
    assert r.reading_critical == 58.0
    assert r.mathematics == 69.0
    assert r.social_citizens == 57.0
    assert r.natural_sciences == 46.0
    assert r.english == 48.0
    assert r.english_level == "A1"


@pytest.mark.skipif(SAMPLE_PDF_C is None, reason="Sample PDF AC201910879593_1.pdf not available")
def test_golden_score_consistency(extracted_text_c):
    from app.services.field_parser import ParserFormatC, check_score_consistency

    r = ParserFormatC().parse(extracted_text_c)
    assert check_score_consistency(r)
