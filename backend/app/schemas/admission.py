import uuid
from datetime import date
from pydantic import BaseModel


class AdmissionCreate(BaseModel):
    student_id: uuid.UUID
    program_id: uuid.UUID
    cohort: str
    admission_date: date | None = None
    status: str = "ACTIVE"


class AdmissionResponse(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    program_id: uuid.UUID
    cohort: str
    admission_date: date | None
    status: str
    program_code: str | None = None
    program_name: str | None = None

    model_config = {"from_attributes": True}
