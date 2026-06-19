import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.config import settings
from app.models.student import Student
from app.models.icfes_result import ICFESResult
from app.models.admission import Admission
from app.models.program import Program
from app.models.recommendation import Recommendation
from app.schemas.student import StudentDetail, StudentSummary, StudentListResponse
from app.schemas.icfes_result import ICFESResultManualUpdate, ICFESResultResponse
from app.schemas.recommendation import RecommendationResponse
from app.services.recommendation_engine import RecommendationEngine
from app.services.field_parser import check_score_consistency

router = APIRouter(prefix="/students", tags=["students"])


def _risk_level(global_score: int) -> str:
    if global_score >= settings.RISK_LOW:
        return "low"
    if global_score >= settings.RISK_MEDIUM:
        return "medium"
    return "high"


@router.get("/", response_model=StudentListResponse)
def list_students(
    cohort: str | None = Query(None),
    program_code: str | None = Query(None),
    risk_level: str | None = Query(None),
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    # ICFESResult join: inner when risk_level filter requires it, outer otherwise
    if risk_level:
        q = db.query(Student).join(ICFESResult, ICFESResult.student_id == Student.id)
    else:
        q = db.query(Student).outerjoin(ICFESResult, ICFESResult.student_id == Student.id)

    # Admission + Program join: inner when filtering by cohort/program (avoids NULL equality bug)
    if cohort or program_code:
        q = (
            q.join(Admission, Admission.student_id == Student.id)
             .join(Program, Program.id == Admission.program_id)
        )
        if cohort:
            q = q.filter(Admission.cohort == cohort)
        if program_code:
            q = q.filter(Program.code == program_code)
    else:
        q = (
            q.outerjoin(Admission, Admission.student_id == Student.id)
             .outerjoin(Program, Program.id == Admission.program_id)
        )

    if search:
        q = q.filter(
            Student.full_name.ilike(f"%{search}%") |
            Student.document_number.ilike(f"%{search}%")
        )

    # Risk level filter in SQL — avoids post-query Python filtering that breaks pagination
    if risk_level == "low":
        q = q.filter(ICFESResult.global_score >= settings.RISK_LOW)
    elif risk_level == "medium":
        q = q.filter(
            ICFESResult.global_score >= settings.RISK_MEDIUM,
            ICFESResult.global_score < settings.RISK_LOW,
        )
    elif risk_level == "high":
        q = q.filter(ICFESResult.global_score < settings.RISK_MEDIUM)

    total = q.count()
    rows = q.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for s in rows:
        result = s.icfes_results[0] if s.icfes_results else None
        admission = s.admissions[0] if s.admissions else None
        program = admission.program if admission else None
        items.append(StudentSummary(
            id=s.id,
            document_number=s.document_number,
            full_name=s.full_name,
            municipality=s.municipality,
            program_code=program.code if program else None,
            cohort=admission.cohort if admission else None,
            global_score=result.global_score if result else None,
            risk_level=_risk_level(result.global_score) if result else None,
        ))

    return StudentListResponse(total=total, page=page, page_size=page_size, items=items)


@router.get("/{student_id}", response_model=StudentDetail)
def get_student(student_id: uuid.UUID, db: Session = Depends(get_db)):
    student = (
        db.query(Student)
        .options(
            joinedload(Student.icfes_results),
            joinedload(Student.admissions),
            joinedload(Student.recommendations),
        )
        .filter(Student.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(status_code=404, detail="Estudiante no encontrado")
    detail = StudentDetail.model_validate(student)
    if student.icfes_results:
        detail.icfes_result = ICFESResultResponse.model_validate(student.icfes_results[0])
    active_recos = [r for r in student.recommendations if r.active]
    detail.recommendations = [RecommendationResponse.model_validate(r) for r in active_recos]
    return detail


@router.put("/{student_id}/icfes", response_model=ICFESResultResponse)
def manual_update_icfes(student_id: uuid.UUID, data: ICFESResultManualUpdate, db: Session = Depends(get_db)):
    result = db.query(ICFESResult).filter(ICFESResult.student_id == student_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Resultado ICFES no encontrado para este estudiante")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(result, field, value)
    result.extraction_method = "MANUAL"
    result.score_consistency_ok = check_score_consistency(result)
    result.extraction_status = "PROCESSED" if result.score_consistency_ok else "PENDING_REVIEW"
    db.flush()
    if result.score_consistency_ok:
        RecommendationEngine.generate(db, result)
    db.commit()
    db.refresh(result)
    return ICFESResultResponse.model_validate(result)
