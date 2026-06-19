import uuid
from pydantic import BaseModel


class ProgramCreate(BaseModel):
    code: str
    name: str
    faculty: str | None = None
    active: bool = True


class ProgramResponse(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    faculty: str | None
    active: bool

    model_config = {"from_attributes": True}
