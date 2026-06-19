"""
Integration tests for IngestionService.

Uses an in-memory SQLite DB (via the `db` fixture from conftest) for all
persistence operations.  Only the file-system layer (_sha256 and
PDFExtractorService.extract) is mocked — parsing, DB writes, and the
recommendation engine all run against the real code.
"""
from pathlib import Path
from unittest.mock import patch

import pytest

from app.services.field_parser import ParsedResult
from app.services.pdf_extractor import ExtractionResult


# ── helpers ───────────────────────────────────────────────────────────────────

def _extraction(text="Datos del evaluado texto largo para pasar el umbral mínimo", method="DIGITAL"):
    return ExtractionResult(text=text, method=method, page_count=2)


def _parsed(snp="AC202536138812", doc_num="1001234567", global_score=290, **overrides):
    fields = dict(
        full_name="JUAN PÉREZ GARCÍA",
        document_type="CC",
        document_number=doc_num,
        snp=snp,
        exam_date=None,
        municipality="Santa Marta",
        department="Magdalena",
        dane_code=None,
        school=None,
        global_score=global_score,
        global_percentile=45,
        pdf_format="FORMAT_B",
        mathematics=55.0, mathematics_percentile=50,
        reading_critical=52.0, reading_percentile=48,
        social_citizens=53.0, social_percentile=45,
        natural_sciences=51.0, science_percentile=43,
        english=48.0, english_percentile=38,
        english_level="A1",
    )
    fields.update(overrides)
    return ParsedResult(**fields)


_FAKE_HASH = "aaabbbcccdddeee000111222333444555666777888999000aaabbbcccdddeee0"

_BASE_PATCHES = [
    ("app.services.ingestion_service._sha256", _FAKE_HASH),
]


def _ingest(db, snp="AC202536138812", file_hash=_FAKE_HASH, **parsed_kwargs):
    """Run IngestionService.ingest_pdf with mocked file-system layer."""
    from app.services.ingestion_service import IngestionService

    with patch("app.services.ingestion_service._sha256", return_value=file_hash), \
         patch("app.services.ingestion_service.PDFExtractorService.extract",
               return_value=_extraction()), \
         patch("app.services.ingestion_service.detect_format", return_value="FORMAT_B"), \
         patch("app.services.ingestion_service.FieldParserService.parse",
               return_value=_parsed(snp=snp, **parsed_kwargs)), \
         patch("app.services.ingestion_service.check_score_consistency", return_value=True):
        return IngestionService.ingest_pdf(db, Path("fake.pdf"), "2024-2", "IDIA")


# ── deduplication ─────────────────────────────────────────────────────────────

def test_dedup_creates_duplicate_log_for_same_hash(db):
    """When a SUCCESS log already exists for the same hash, a new DUPLICATE log is created."""
    from app.models.processing_log import PDFProcessingLog
    from app.services.ingestion_service import IngestionService

    existing = PDFProcessingLog(
        filename="old.pdf", file_hash=_FAKE_HASH,
        status="SUCCESS", cohort="2024-1", program_code="IDIA",
    )
    db.add(existing)
    db.commit()

    with patch("app.services.ingestion_service._sha256", return_value=_FAKE_HASH):
        result = IngestionService.ingest_pdf(db, Path("new.pdf"), "2024-2", "IDIA")

    assert result.status == "DUPLICATE"
    assert result.id != existing.id          # new log entry
    assert db.query(PDFProcessingLog).count() == 2  # original SUCCESS + new DUPLICATE


# ── extraction errors ──────────────────────────────────────────────────────────

def test_extraction_error_sets_failed_status(db):
    """ExtractionError during PDF reading → log status FAILED."""
    from app.services.ingestion_service import IngestionService
    from app.services.pdf_extractor import ExtractionError

    with patch("app.services.ingestion_service._sha256", return_value="hash_extract_err"), \
         patch("app.services.ingestion_service.PDFExtractorService.extract",
               side_effect=ExtractionError("PDF corrupto")):
        result = IngestionService.ingest_pdf(db, Path("bad.pdf"), "2024-2", "IDIA")

    assert result.status == "FAILED"
    assert "PDF corrupto" in result.error_message


# ── format detection ──────────────────────────────────────────────────────────

def test_format_a_sets_rejected_status(db):
    """Format A (web screenshot) is never accepted — log must be REJECTED."""
    from app.services.ingestion_service import IngestionService

    with patch("app.services.ingestion_service._sha256", return_value="hash_format_a"), \
         patch("app.services.ingestion_service.PDFExtractorService.extract",
               return_value=_extraction()), \
         patch("app.services.ingestion_service.detect_format", return_value="FORMAT_A"):
        result = IngestionService.ingest_pdf(db, Path("captura.pdf"), "2024-2", "IDIA")

    assert result.status == "REJECTED"
    assert "Formato A" in result.error_message


def test_unknown_format_sets_pending_review(db):
    """Unrecognized PDF format → log status PENDING_REVIEW for manual review."""
    from app.services.ingestion_service import IngestionService

    with patch("app.services.ingestion_service._sha256", return_value="hash_unknown"), \
         patch("app.services.ingestion_service.PDFExtractorService.extract",
               return_value=_extraction()), \
         patch("app.services.ingestion_service.detect_format", return_value="UNKNOWN"):
        result = IngestionService.ingest_pdf(db, Path("raro.pdf"), "2024-2", "IDIA")

    assert result.status == "PENDING_REVIEW"
    assert "no reconocido" in result.error_message.lower()


# ── parsing errors ────────────────────────────────────────────────────────────

def test_parse_error_sets_failed_status(db):
    """ValueError from FieldParserService → log status FAILED."""
    from app.services.ingestion_service import IngestionService

    with patch("app.services.ingestion_service._sha256", return_value="hash_parse_err"), \
         patch("app.services.ingestion_service.PDFExtractorService.extract",
               return_value=_extraction()), \
         patch("app.services.ingestion_service.detect_format", return_value="FORMAT_B"), \
         patch("app.services.ingestion_service.FieldParserService.parse",
               side_effect=ValueError("campo nombre faltante")):
        result = IngestionService.ingest_pdf(db, Path("test.pdf"), "2024-2", "IDIA")

    assert result.status == "FAILED"
    assert "campo nombre faltante" in result.error_message


# ── score consistency ─────────────────────────────────────────────────────────

def test_score_inconsistency_sets_pending_review(db):
    """When global_score doesn't match subject scores, log status is PENDING_REVIEW."""
    from app.services.ingestion_service import IngestionService

    with patch("app.services.ingestion_service._sha256", return_value="hash_incons"), \
         patch("app.services.ingestion_service.PDFExtractorService.extract",
               return_value=_extraction()), \
         patch("app.services.ingestion_service.detect_format", return_value="FORMAT_B"), \
         patch("app.services.ingestion_service.FieldParserService.parse",
               return_value=_parsed()), \
         patch("app.services.ingestion_service.check_score_consistency", return_value=False):
        result = IngestionService.ingest_pdf(db, Path("test.pdf"), "2024-2", "IDIA")

    assert result.status == "PENDING_REVIEW"
    assert "Inconsistencia" in result.error_message


# ── success flow ──────────────────────────────────────────────────────────────

def test_success_creates_student_and_icfes_in_db(db):
    """Full success path: Student and ICFESResult are persisted; log is SUCCESS."""
    from app.models.student import Student
    from app.models.icfes_result import ICFESResult

    result = _ingest(db)

    assert result.status == "SUCCESS"
    assert db.query(Student).count() == 1
    assert db.query(ICFESResult).count() == 1

    student = db.query(Student).first()
    assert student.document_number == "1001234567"
    assert student.full_name == "JUAN PÉREZ GARCÍA"

    icfes = db.query(ICFESResult).first()
    assert icfes.snp == "AC202536138812"
    assert icfes.global_score == 290


def test_success_generates_recommendations_for_at_risk_student(db):
    """Scores below threshold and global < RISK_LOW trigger recommendations."""
    from app.models.recommendation import Recommendation

    # english=48 < 50 → NIVELACION_INGLES; global=290 < 300 → RIESGO_ACADEMICO
    _ingest(db)

    recos = db.query(Recommendation).all()
    types = {r.recommendation_type for r in recos}
    assert "NIVELACION_INGLES" in types
    assert "RIESGO_ACADEMICO" in types
    for r in recos:
        assert r.active is True


def test_existing_student_is_reused_not_duplicated(db):
    """When a student already exists (same document_number), no new student is created."""
    from app.models.student import Student

    pre = Student(document_type="CC", document_number="1001234567", full_name="ORIGINAL")
    db.add(pre)
    db.commit()

    result = _ingest(db, file_hash="new_hash_reuse")

    assert result.status == "SUCCESS"
    assert db.query(Student).count() == 1
    assert db.query(Student).first().full_name == "ORIGINAL"


# ── integrity error (duplicate SNP) ──────────────────────────────────────────

def test_duplicate_snp_sets_failed_status(db):
    """IntegrityError from duplicate SNP is caught — log status is FAILED."""
    from app.models.student import Student
    from app.models.icfes_result import ICFESResult

    s = Student(document_type="CC", document_number="9999999999", full_name="PREVIO")
    db.add(s)
    db.flush()
    db.add(ICFESResult(
        student_id=s.id, snp="AC202536138812",
        global_score=300, mathematics=60.0, reading_critical=60.0,
        social_citizens=60.0, natural_sciences=60.0, english=60.0,
        extraction_status="PROCESSED", extraction_method="DIGITAL",
        pdf_format="FORMAT_B", score_consistency_ok=True,
    ))
    db.commit()

    # Different doc_number, same SNP → student created ok, but ICFESResult fails
    result = _ingest(db, snp="AC202536138812", doc_num="1112223334", file_hash="hash_dup_snp")

    assert result.status == "FAILED"
    assert "duplicado" in result.error_message.lower()
