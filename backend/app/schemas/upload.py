import uuid
from datetime import datetime
from pydantic import BaseModel


class JobStatus(BaseModel):
    job_id: str
    status: str
    total: int
    processed: int
    success: int
    pending_review: int
    failed: int
    rejected: int
    percent_complete: float


class UploadSingleResponse(BaseModel):
    log_id: str
    status: str
    filename: str


class ProcessingLogResponse(BaseModel):
    id: uuid.UUID
    filename: str
    status: str
    error_message: str | None
    extraction_method: str | None
    pdf_format: str | None
    processing_time_ms: int | None
    cohort: str | None
    program_code: str | None
    processed_at: datetime

    model_config = {"from_attributes": True}


class ProcessingLogListResponse(BaseModel):
    total: int
    items: list[ProcessingLogResponse]


class RosterImportResponse(BaseModel):
    created: int
    updated: int
    admissions_created: int
    skipped: int
    cohort_detected: str | None
    errors: list[str]
