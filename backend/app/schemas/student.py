import uuid
from datetime import datetime
from pydantic import BaseModel
from app.schemas.icfes_result import ICFESResultResponse
from app.schemas.recommendation import RecommendationResponse


class StudentSummary(BaseModel):
    id: uuid.UUID
    document_number: str
    full_name: str
    municipality: str | None
    program_code: str | None = None
    cohort: str | None = None
    global_score: int | None = None
    risk_level: str | None = None

    model_config = {"from_attributes": True}


class StudentDetail(BaseModel):
    id: uuid.UUID
    document_type: str
    document_number: str
    full_name: str
    gender: str | None = None
    municipality: str | None
    department: str | None
    dane_code: str | None
    school: str | None
    created_at: datetime
    icfes_result: ICFESResultResponse | None = None
    recommendations: list[RecommendationResponse] = []

    model_config = {"from_attributes": True}


class StudentListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[StudentSummary]


class ICFESManualPatch(BaseModel):
    global_score: int
    mathematics: float
    reading_critical: float
    social_citizens: float
    natural_sciences: float
    english: float
