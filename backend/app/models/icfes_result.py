import uuid
from sqlalchemy import String, Integer, Float, Boolean, Date, DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ICFESResult(Base):
    __tablename__ = "icfes_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    snp: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    exam_date: Mapped[Date | None] = mapped_column(Date, nullable=True)

    global_score: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    global_percentile: Mapped[int | None] = mapped_column(Integer, nullable=True)

    mathematics: Mapped[float] = mapped_column(Float, nullable=False)
    mathematics_percentile: Mapped[int | None] = mapped_column(Integer, nullable=True)

    reading_critical: Mapped[float] = mapped_column(Float, nullable=False)
    reading_percentile: Mapped[int | None] = mapped_column(Integer, nullable=True)

    social_citizens: Mapped[float] = mapped_column(Float, nullable=False)
    social_percentile: Mapped[int | None] = mapped_column(Integer, nullable=True)

    natural_sciences: Mapped[float] = mapped_column(Float, nullable=False)
    science_percentile: Mapped[int | None] = mapped_column(Integer, nullable=True)

    english: Mapped[float] = mapped_column(Float, nullable=False)
    english_percentile: Mapped[int | None] = mapped_column(Integer, nullable=True)
    english_level: Mapped[str | None] = mapped_column(String(5), nullable=True)

    score_consistency_ok: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    extraction_status: Mapped[str] = mapped_column(String(20), nullable=False, default="PROCESSED")
    extraction_method: Mapped[str] = mapped_column(String(10), nullable=False, default="DIGITAL")
    pdf_format: Mapped[str] = mapped_column(String(10), nullable=False)
    pdf_filename: Mapped[str | None] = mapped_column(String(500), nullable=True)
    raw_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    student: Mapped["Student"] = relationship("Student", back_populates="icfes_results")
