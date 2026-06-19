import uuid
from pydantic import BaseModel


class RiskDistribution(BaseModel):
    low: int
    medium: int
    high: int


class AnalyticsSummary(BaseModel):
    total_processed: int
    avg_global: float | None
    avg_mathematics: float | None
    avg_reading: float | None
    avg_social: float | None
    avg_sciences: float | None
    avg_english: float | None
    risk_distribution: RiskDistribution
    english_levels: dict[str, int]
    recommendations_summary: dict[str, int] = {}


class ProgramSummary(BaseModel):
    program_code: str
    program_name: str
    total: int
    avg_global: float | None
    avg_mathematics: float | None
    avg_reading: float | None
    avg_social: float | None
    avg_sciences: float | None
    avg_english: float | None


class TerritorialEntry(BaseModel):
    name: str
    count: int
    avg_global: float | None


class TerritorialData(BaseModel):
    by_department: list[TerritorialEntry]
    by_municipality: list[TerritorialEntry]


class NivelacionStudent(BaseModel):
    student_id: uuid.UUID
    full_name: str
    document_number: str
    program_code: str | None
    cohort: str | None
    global_score: int
    risk_level: str
    mathematics: float
    reading_critical: float
    english: float
    recommendation_types: list[str]


class NivelacionResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[NivelacionStudent]


class ThresholdsResponse(BaseModel):
    threshold_mathematics: float
    threshold_reading: float
    threshold_english: float
    risk_low: int
    risk_medium: int
