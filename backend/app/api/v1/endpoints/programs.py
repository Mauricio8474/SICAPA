from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.program import Program
from app.schemas.program import ProgramCreate, ProgramResponse

router = APIRouter(prefix="/programs", tags=["programs"])


@router.get("/", response_model=list[ProgramResponse])
def list_programs(active_only: bool = True, db: Session = Depends(get_db)):
    q = db.query(Program)
    if active_only:
        q = q.filter(Program.active == True)
    return q.order_by(Program.code).all()


@router.get("/{program_id}", response_model=ProgramResponse)
def get_program(program_id: str, db: Session = Depends(get_db)):
    program = db.query(Program).filter(Program.code == program_id).first()
    if not program:
        program = db.query(Program).filter(Program.id == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Programa no encontrado")
    return program


@router.post("/", response_model=ProgramResponse, status_code=status.HTTP_201_CREATED)
def create_program(data: ProgramCreate, db: Session = Depends(get_db)):
    existing = db.query(Program).filter(Program.code == data.code).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Ya existe un programa con código '{data.code}'")
    program = Program(**data.model_dump())
    db.add(program)
    db.commit()
    db.refresh(program)
    return program


@router.put("/{program_id}", response_model=ProgramResponse)
def update_program(program_id: str, data: ProgramCreate, db: Session = Depends(get_db)):
    program = db.query(Program).filter(Program.code == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Programa no encontrado")
    for field, value in data.model_dump().items():
        setattr(program, field, value)
    db.commit()
    db.refresh(program)
    return program
