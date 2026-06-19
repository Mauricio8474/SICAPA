import uuid
from datetime import date, datetime
from pydantic import BaseModel, field_validator


class ICFESResultManualUpdate(BaseModel):
    global_score: int
    global_percentile: int | None = None
    mathematics: float
    mathematics_percentile: int | None = None
    reading_critical: float
    reading_percentile: int | None = None
    social_citizens: float
    social_percentile: int | None = None
    natural_sciences: float
    science_percentile: int | None = None
    english: float
    english_percentile: int | None = None
    english_level: str | None = None

    @field_validator("global_score")
    @classmethod
    def check_global(cls, v: int) -> int:
        if not (0 <= v <= 500):
            raise ValueError("global_score debe estar entre 0 y 500")
        return v

    @field_validator("mathematics", "reading_critical", "social_citizens", "natural_sciences", "english")
    @classmethod
    def check_subject(cls, v: float) -> float:
        if not (0 <= v <= 100):
            raise ValueError("Puntaje por área debe estar entre 0 y 100")
        return v


class ICFESResultResponse(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    snp: str
    exam_date: date | None
    global_score: int
    global_percentile: int | None
    mathematics: float
    mathematics_percentile: int | None
    reading_critical: float
    reading_percentile: int | None
    social_citizens: float
    social_percentile: int | None
    natural_sciences: float
    science_percentile: int | None
    english: float
    english_percentile: int | None
    english_level: str | None
    score_consistency_ok: bool
    extraction_status: str
    extraction_method: str
    pdf_format: str
    pdf_filename: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
