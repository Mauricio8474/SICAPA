from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.processing_log import PDFProcessingLog
from app.schemas.upload import ProcessingLogResponse, ProcessingLogListResponse

router = APIRouter(prefix="/processing-logs", tags=["processing-logs"])


@router.get("/", response_model=ProcessingLogListResponse)
def list_logs(
    status: str | None = Query(None),
    cohort: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(PDFProcessingLog)
    if status:
        q = q.filter(PDFProcessingLog.status == status)
    if cohort:
        q = q.filter(PDFProcessingLog.cohort == cohort)
    total = q.count()
    items = q.order_by(PDFProcessingLog.processed_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return ProcessingLogListResponse(total=total, items=items)


@router.get("/pending-review", response_model=ProcessingLogListResponse)
def list_pending_review(cohort: str | None = Query(None), db: Session = Depends(get_db)):
    q = db.query(PDFProcessingLog).filter(PDFProcessingLog.status == "PENDING_REVIEW")
    if cohort:
        q = q.filter(PDFProcessingLog.cohort == cohort)
    total = q.count()
    items = q.order_by(PDFProcessingLog.processed_at.desc()).all()
    return ProcessingLogListResponse(total=total, items=items)
