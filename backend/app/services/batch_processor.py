import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.config import settings
from app.database import SessionLocal
from app.models.processing_log import PDFProcessingLog
from app.services.ingestion_service import IngestionService


class BatchProcessor:

    @staticmethod
    def process_batch(
        paths: list[Path],
        cohort: str,
        program_code: str,
    ) -> str:
        job_id = str(uuid.uuid4())

        # Pre-create QUEUED log entries synchronously so the job is immediately
        # visible in the UI and progress can be tracked from the first request.
        # file_hash is filled in by ingest_pdf when the thread runs.
        with SessionLocal() as db:
            for path in paths:
                db.add(PDFProcessingLog(
                    filename=path.name,
                    status="QUEUED",
                    cohort=cohort,
                    program_code=program_code,
                    job_id=job_id,
                ))
            db.commit()

        def _process_one(path: Path) -> None:
            db = SessionLocal()
            try:
                IngestionService.ingest_pdf(db, path, cohort, program_code, job_id=job_id)
            finally:
                db.close()

        executor = ThreadPoolExecutor(max_workers=settings.MAX_WORKERS)
        for path in paths:
            executor.submit(_process_one, path)
        executor.shutdown(wait=False)

        return job_id
