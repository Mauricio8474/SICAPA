import hashlib
import time
from pathlib import Path

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models.admission import Admission
from app.models.icfes_result import ICFESResult
from app.models.processing_log import PDFProcessingLog
from app.models.program import Program
from app.models.student import Student
from app.services.field_parser import (
    FieldParserService,
    PDF_FORMAT_A,
    PDF_FORMAT_UNKNOWN,
    check_score_consistency,
    detect_format,
)
from app.services.pdf_extractor import ExtractionError, PDFExtractorService
from app.services.recommendation_engine import RecommendationEngine


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


class IngestionService:

    @staticmethod
    def ingest_pdf(
        db: Session,
        path: str | Path,
        cohort: str,
        program_code: str,
        job_id: str | None = None,
    ) -> PDFProcessingLog:
        path = Path(path)
        start = time.monotonic()
        file_hash = _sha256(path)

        # Deduplication: identical file already processed successfully → DUPLICATE log
        existing_success = (
            db.query(PDFProcessingLog)
            .filter(
                PDFProcessingLog.file_hash == file_hash,
                PDFProcessingLog.status == "SUCCESS",
            )
            .first()
        )
        if existing_success:
            dup_log = PDFProcessingLog(
                filename=path.name,
                file_hash=file_hash,
                status="DUPLICATE",
                cohort=cohort,
                program_code=program_code,
                job_id=job_id,
                student_id=existing_success.student_id,
                error_message="Archivo idéntico ya procesado anteriormente",
                processing_time_ms=0,
            )
            db.add(dup_log)
            db.commit()
            db.refresh(dup_log)
            return dup_log

        # Re-use pre-created QUEUED log from BatchProcessor (batch path)
        # or create a new one (single-upload path)
        log = None
        if job_id:
            log = (
                db.query(PDFProcessingLog)
                .filter(
                    PDFProcessingLog.job_id == job_id,
                    PDFProcessingLog.filename == path.name,
                    PDFProcessingLog.status == "QUEUED",
                )
                .first()
            )
        if log is None:
            log = PDFProcessingLog(
                filename=path.name,
                file_hash=file_hash,
                status="QUEUED",
                cohort=cohort,
                program_code=program_code,
                job_id=job_id,
            )
            db.add(log)
            db.commit()
            db.refresh(log)
        else:
            log.file_hash = file_hash
            db.commit()

        log.status = "PROCESSING"
        db.commit()

        # --- Extraction ---
        try:
            extraction = PDFExtractorService.extract(path)
        except ExtractionError as e:
            log.status = "FAILED"
            log.error_message = str(e)
            log.processing_time_ms = int((time.monotonic() - start) * 1000)
            db.commit()
            return log

        fmt = detect_format(extraction.text)
        log.extraction_method = extraction.method
        log.pdf_format = fmt
        log.processing_time_ms = int((time.monotonic() - start) * 1000)

        if fmt == PDF_FORMAT_A:
            log.status = "REJECTED"
            log.error_message = (
                "Formato A (captura web ICFES) no soportado — "
                "descargar el PDF oficial desde www.icfes.gov.co"
            )
            db.commit()
            return log

        if fmt == PDF_FORMAT_UNKNOWN:
            log.status = "PENDING_REVIEW"
            log.error_message = "Formato de PDF no reconocido — revisión manual requerida"
            db.commit()
            return log

        # --- Parsing ---
        try:
            parsed = FieldParserService.parse(extraction.text, fmt)
        except ValueError as e:
            log.status = "FAILED"
            log.error_message = f"Error de extracción de campos: {e}"
            db.commit()
            return log

        consistency_ok = check_score_consistency(parsed)

        # --- Persistence ---
        try:
            student = (
                db.query(Student)
                .filter(Student.document_number == parsed.document_number)
                .first()
            )
            if student is None:
                student = Student(
                    document_type=parsed.document_type,
                    document_number=parsed.document_number,
                    full_name=parsed.full_name,
                    municipality=parsed.municipality,
                    department=parsed.department,
                    dane_code=parsed.dane_code,
                    school=parsed.school,
                )
                db.add(student)
                db.flush()

            icfes = ICFESResult(
                student_id=student.id,
                snp=parsed.snp,
                exam_date=parsed.exam_date,
                global_score=parsed.global_score,
                global_percentile=parsed.global_percentile,
                mathematics=parsed.mathematics,
                mathematics_percentile=parsed.mathematics_percentile,
                reading_critical=parsed.reading_critical,
                reading_percentile=parsed.reading_percentile,
                social_citizens=parsed.social_citizens,
                social_percentile=parsed.social_percentile,
                natural_sciences=parsed.natural_sciences,
                science_percentile=parsed.science_percentile,
                english=parsed.english,
                english_percentile=parsed.english_percentile,
                english_level=parsed.english_level,
                score_consistency_ok=consistency_ok,
                extraction_status="PENDING_REVIEW" if not consistency_ok else "PROCESSED",
                extraction_method=extraction.method,
                pdf_format=fmt,
                pdf_filename=path.name,
            )
            db.add(icfes)
            db.flush()

            log.student_id = student.id

            # Ensure an Admission record exists for this cohort + program
            program = db.query(Program).filter(Program.code == program_code).first()
            if program:
                existing_admission = (
                    db.query(Admission)
                    .filter(
                        Admission.student_id == student.id,
                        Admission.program_id == program.id,
                        Admission.cohort == cohort,
                    )
                    .first()
                )
                if not existing_admission:
                    db.add(Admission(
                        student_id=student.id,
                        program_id=program.id,
                        cohort=cohort,
                    ))

            if not consistency_ok:
                log.status = "PENDING_REVIEW"
                log.error_message = (
                    "Inconsistencia en puntaje global (diferencia > 2 puntos) — "
                    "verificar manualmente"
                )
            else:
                log.status = "SUCCESS"
                RecommendationEngine.generate(db, icfes, cohort=cohort)
            db.commit()

        except IntegrityError as e:
            db.rollback()
            log.status = "FAILED"
            log.error_message = f"Registro duplicado (SNP o documento ya existe): {e.orig}"
            db.commit()

        return log
