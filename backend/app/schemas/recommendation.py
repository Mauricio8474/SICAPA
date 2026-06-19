import uuid
from datetime import datetime
from pydantic import BaseModel


class RecommendationResponse(BaseModel):
    id: uuid.UUID
    recommendation_type: str
    priority: str
    reason: str | None
    cohort: str | None
    active: bool
    generated_at: datetime

    model_config = {"from_attributes": True}
