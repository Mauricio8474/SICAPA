import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.admission import Admission
from app.models.program import Program
from app.models.student import Student
from app.schemas.admission import AdmissionCreate, AdmissionResponse

router = APIRouter(prefix="/admissions", tags=["admissions"])


@router.get("/", response_model=list[AdmissionResponse])
def list_admissions(
    cohort: str | None = Query(None),
    program_code: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(Admission).options(joinedload(Admission.program))
    if cohort:
        q = q.filter(Admission.cohort == cohort)
    if program_code:
        q = q.join(Program).filter(Program.code == program_code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    result = []
    for a in items:
        r = AdmissionResponse.model_validate(a)
        if a.program:
            r.program_code = a.program.code
            r.program_name = a.program.name
        result.append(r)
    return result


@router.post("/", response_model=AdmissionResponse, status_code=status.HTTP_201_CREATED)
def create_admission(data: AdmissionCreate, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == data.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Estudiante no encontrado")
    program = db.query(Program).filter(Program.id == data.program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Programa no encontrado")

    existing = db.query(Admission).filter(
        Admission.student_id == data.student_id,
        Admission.cohort == data.cohort,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="El estudiante ya tiene admisión en esta cohorte")

    admission = Admission(**data.model_dump())
    db.add(admission)
    db.commit()
    db.refresh(admission)

    r = AdmissionResponse.model_validate(admission)
    r.program_code = program.code
    r.program_name = program.name
    return r


@router.get("/cohorts", response_model=list[str])
def list_cohorts(db: Session = Depends(get_db)):
    rows = db.query(Admission.cohort).distinct().order_by(Admission.cohort.desc()).all()
    return [r[0] for r in rows]
