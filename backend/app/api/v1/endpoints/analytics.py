from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.admission import Admission
from app.models.icfes_result import ICFESResult
from app.models.processing_log import PDFProcessingLog
from app.models.program import Program
from app.models.recommendation import Recommendation
from app.models.student import Student
from app.schemas.analytics import (
    AnalyticsSummary,
    NivelacionResponse,
    NivelacionStudent,
    ProgramSummary,
    RiskDistribution,
    TerritorialData,
    TerritorialEntry,
    ThresholdsResponse,
)
from app.schemas.upload import ProcessingLogListResponse

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _base_query(db: Session, cohort: str | None, program_code: str | None):
    q = db.query(ICFESResult).join(Student, Student.id == ICFESResult.student_id)
    if cohort or program_code:
        q = q.join(Admission, Admission.student_id == Student.id).join(Program, Program.id == Admission.program_id)
        if cohort:
            q = q.filter(Admission.cohort == cohort)
        if program_code:
            q = q.filter(Program.code == program_code)
    return q


def _round(val: float | None, ndigits: int = 1) -> float | None:
    return round(val, ndigits) if val is not None else None


@router.get("/summary", response_model=AnalyticsSummary)
def get_summary(
    cohort: str | None = Query(None),
    program_code: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = _base_query(db, cohort, program_code)

    agg = q.with_entities(
        func.count(ICFESResult.id),
        func.avg(ICFESResult.global_score),
        func.avg(ICFESResult.mathematics),
        func.avg(ICFESResult.reading_critical),
        func.avg(ICFESResult.social_citizens),
        func.avg(ICFESResult.natural_sciences),
        func.avg(ICFESResult.english),
        func.sum(case((ICFESResult.global_score >= settings.RISK_LOW, 1), else_=0)),
        func.sum(case(
            ((ICFESResult.global_score >= settings.RISK_MEDIUM) &
             (ICFESResult.global_score < settings.RISK_LOW), 1), else_=0
        )),
        func.sum(case((ICFESResult.global_score < settings.RISK_MEDIUM, 1), else_=0)),
    ).one()

    total, avg_g, avg_mat, avg_read, avg_soc, avg_sci, avg_eng, r_low, r_med, r_high = agg

    # English level distribution
    level_rows = q.with_entities(
        ICFESResult.english_level, func.count(ICFESResult.id)
    ).group_by(ICFESResult.english_level).all()
    english_levels = {(lvl or "N/D"): cnt for lvl, cnt in level_rows}

    # Recommendations summary — count active recommendations for the filtered student set
    student_ids_sq = q.with_entities(ICFESResult.student_id).subquery()
    reco_rows = (
        db.query(Recommendation.recommendation_type, func.count(Recommendation.id))
        .filter(
            Recommendation.student_id.in_(student_ids_sq),
            Recommendation.active.is_(True),
        )
        .group_by(Recommendation.recommendation_type)
        .all()
    )
    recommendations_summary = {rtype: cnt for rtype, cnt in reco_rows}

    return AnalyticsSummary(
        total_processed=total or 0,
        avg_global=_round(avg_g),
        avg_mathematics=_round(avg_mat),
        avg_reading=_round(avg_read),
        avg_social=_round(avg_soc),
        avg_sciences=_round(avg_sci),
        avg_english=_round(avg_eng),
        risk_distribution=RiskDistribution(
            low=int(r_low or 0),
            medium=int(r_med or 0),
            high=int(r_high or 0),
        ),
        english_levels=english_levels,
        recommendations_summary=recommendations_summary,
    )


@router.get("/by-program", response_model=list[ProgramSummary])
def get_by_program(
    cohort: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = (
        db.query(
            Program.code,
            Program.name,
            func.count(ICFESResult.id),
            func.avg(ICFESResult.global_score),
            func.avg(ICFESResult.mathematics),
            func.avg(ICFESResult.reading_critical),
            func.avg(ICFESResult.social_citizens),
            func.avg(ICFESResult.natural_sciences),
            func.avg(ICFESResult.english),
        )
        .join(Admission, Admission.program_id == Program.id)
        .join(Student, Student.id == Admission.student_id)
        .join(ICFESResult, ICFESResult.student_id == Student.id)
    )
    if cohort:
        q = q.filter(Admission.cohort == cohort)
    rows = q.group_by(Program.code, Program.name).all()

    return [
        ProgramSummary(
            program_code=code,
            program_name=name,
            total=cnt or 0,
            avg_global=_round(ag),
            avg_mathematics=_round(am),
            avg_reading=_round(ar),
            avg_social=_round(aso),
            avg_sciences=_round(asc),
            avg_english=_round(ae),
        )
        for code, name, cnt, ag, am, ar, aso, asc, ae in rows
    ]


@router.get("/territorial", response_model=TerritorialData)
def get_territorial(
    cohort: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Student).join(ICFESResult, ICFESResult.student_id == Student.id)
    if cohort:
        q = (
            q.join(Admission, Admission.student_id == Student.id)
            .filter(Admission.cohort == cohort)
        )

    dept_rows = (
        q.with_entities(
            Student.department,
            func.count(Student.id),
            func.avg(ICFESResult.global_score),
        )
        .filter(Student.department.isnot(None))
        .group_by(Student.department)
        .order_by(func.count(Student.id).desc())
        .all()
    )

    muni_rows = (
        q.with_entities(
            Student.municipality,
            func.count(Student.id),
            func.avg(ICFESResult.global_score),
        )
        .filter(Student.municipality.isnot(None))
        .group_by(Student.municipality)
        .order_by(func.count(Student.id).desc())
        .limit(20)
        .all()
    )

    return TerritorialData(
        by_department=[
            TerritorialEntry(name=d, count=c, avg_global=_round(a))
            for d, c, a in dept_rows
        ],
        by_municipality=[
            TerritorialEntry(name=m, count=c, avg_global=_round(a))
            for m, c, a in muni_rows
        ],
    )


@router.get("/thresholds", response_model=ThresholdsResponse)
def get_thresholds():
    return ThresholdsResponse(
        threshold_mathematics=settings.THRESHOLD_MATHEMATICS,
        threshold_reading=settings.THRESHOLD_READING,
        threshold_english=settings.THRESHOLD_ENGLISH,
        risk_low=settings.RISK_LOW,
        risk_medium=settings.RISK_MEDIUM,
    )


@router.get("/nivelacion", response_model=NivelacionResponse)
def get_nivelacion(
    cohort: str | None = Query(None),
    program_code: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Student, ICFESResult, Program.code, Admission.cohort)
        .join(ICFESResult, ICFESResult.student_id == Student.id)
        .filter(ICFESResult.extraction_status == "PROCESSED")
        .filter(
            (ICFESResult.mathematics < settings.THRESHOLD_MATHEMATICS) |
            (ICFESResult.reading_critical < settings.THRESHOLD_READING) |
            (ICFESResult.english < settings.THRESHOLD_ENGLISH) |
            (ICFESResult.global_score < settings.RISK_LOW)
        )
    )

    if cohort or program_code:
        # Inner join when filtering — ensures Admission.cohort is never NULL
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

    total = q.count()
    rows = q.offset((page - 1) * page_size).limit(page_size).all()

    def _risk(score: int) -> str:
        if score >= settings.RISK_LOW:
            return "low"
        if score >= settings.RISK_MEDIUM:
            return "medium"
        return "high"

    # Batch-load recommendations — one query for all students on this page
    student_ids = [s.id for s, *_ in rows]
    recos_by_student: dict = {}
    if student_ids:
        reco_rows = (
            db.query(Recommendation.student_id, Recommendation.recommendation_type)
            .filter(
                Recommendation.student_id.in_(student_ids),
                Recommendation.active.is_(True),
            )
            .all()
        )
        for sid, rtype in reco_rows:
            recos_by_student.setdefault(sid, []).append(rtype)

    items: list[NivelacionStudent] = []
    for student, icfes, prog_code, adm_cohort in rows:
        items.append(NivelacionStudent(
            student_id=student.id,
            full_name=student.full_name,
            document_number=student.document_number,
            program_code=prog_code,
            cohort=adm_cohort,
            global_score=icfes.global_score,
            risk_level=_risk(icfes.global_score),
            mathematics=icfes.mathematics,
            reading_critical=icfes.reading_critical,
            english=icfes.english,
            recommendation_types=recos_by_student.get(student.id, []),
        ))

    return NivelacionResponse(total=total, page=page, page_size=page_size, items=items)


@router.get("/pending-review", response_model=ProcessingLogListResponse)
def list_pending_review(
    cohort: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """PDFs en estado PENDING_REVIEW que requieren corrección manual (spec §6.3)."""
    q = db.query(PDFProcessingLog).filter(PDFProcessingLog.status == "PENDING_REVIEW")
    if cohort:
        q = q.filter(PDFProcessingLog.cohort == cohort)
    total = q.count()
    items = q.order_by(PDFProcessingLog.processed_at.desc()).all()
    return ProcessingLogListResponse(total=total, items=items)
