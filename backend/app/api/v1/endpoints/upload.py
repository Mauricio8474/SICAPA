from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.processing_log import PDFProcessingLog
from app.schemas.upload import JobStatus, RosterImportResponse, UploadSingleResponse
from app.services.batch_processor import BatchProcessor
from app.services.ingestion_service import IngestionService
from app.services.roster_import_service import RosterImportService

router = APIRouter(prefix="/upload", tags=["upload"])


def _save_upload(file: UploadFile) -> Path:
    storage = Path(settings.PDF_STORAGE_PATH)
    storage.mkdir(parents=True, exist_ok=True)
    dest = storage / file.filename
    with open(dest, "wb") as f:
        f.write(file.file.read())
    return dest


@router.post("/single", response_model=UploadSingleResponse, status_code=200)
def upload_single(
    file: UploadFile = File(...),
    cohort: str = Form(...),
    program_code: str = Form(...),
    db: Session = Depends(get_db),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se aceptan archivos PDF")

    path = _save_upload(file)
    log = IngestionService.ingest_pdf(db, path, cohort, program_code)

    return UploadSingleResponse(
        log_id=str(log.id),
        status=log.status,
        filename=log.filename,
    )


@router.post("/batch", status_code=202)
def upload_batch(
    files: list[UploadFile] = File(...),
    cohort: str = Form(...),
    program_code: str = Form(...),
):
    paths = [
        _save_upload(f)
        for f in files
        if f.filename.lower().endswith(".pdf")
    ]
    if not paths:
        raise HTTPException(status_code=400, detail="No se recibieron archivos PDF válidos")

    job_id = BatchProcessor.process_batch(paths, cohort, program_code)

    return JSONResponse(
        content={"job_id": job_id, "total": len(paths), "status": "PROCESSING"},
        status_code=202,
    )


@router.post("/roster", response_model=RosterImportResponse, status_code=200)
def upload_roster(
    file: UploadFile = File(...),
    program_code: str = Form(...),
    cohort: str | None = Form(None),
    db: Session = Depends(get_db),
):
    ext = "." + (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in (".csv", ".xlsx", ".xls"):
        raise HTTPException(status_code=400, detail="Solo se aceptan archivos CSV o Excel (.xlsx, .xls)")

    file_bytes = file.file.read()
    result = RosterImportService.import_from_bytes(
        db=db,
        file_bytes=file_bytes,
        extension=ext,
        program_code=program_code,
        cohort=cohort or None,
    )
    return RosterImportResponse(
        created=result.created,
        updated=result.updated,
        admissions_created=result.admissions_created,
        skipped=result.skipped,
        cohort_detected=result.cohort_detected,
        errors=result.errors,
    )


@router.get("/job/{job_id}", response_model=JobStatus)
def get_job_status(job_id: str, db: Session = Depends(get_db)):
    logs = db.query(PDFProcessingLog).filter(PDFProcessingLog.job_id == job_id).all()
    if not logs:
        raise HTTPException(status_code=404, detail="Job no encontrado")

    total = len(logs)
    still_running = sum(1 for l in logs if l.status in ("QUEUED", "PROCESSING"))
    success = sum(1 for l in logs if l.status == "SUCCESS")
    pending = sum(1 for l in logs if l.status == "PENDING_REVIEW")
    failed = sum(1 for l in logs if l.status == "FAILED")
    rejected = sum(1 for l in logs if l.status == "REJECTED")
    processed = total - still_running

    return JobStatus(
        job_id=job_id,
        status="PROCESSING" if still_running > 0 else "DONE",
        total=total,
        processed=processed,
        success=success,
        pending_review=pending,
        failed=failed,
        rejected=rejected,
        percent_complete=round((processed / total) * 100, 1) if total > 0 else 0.0,
    )


