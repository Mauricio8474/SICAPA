"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-06-17
"""
from typing import Sequence, Union
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "students",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("document_type", sa.String(10), nullable=False),
        sa.Column("document_number", sa.String(20), nullable=False, unique=True),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("municipality", sa.String(100), nullable=True),
        sa.Column("department", sa.String(100), nullable=True),
        sa.Column("dane_code", sa.String(20), nullable=True),
        sa.Column("school", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_students_document_number", "students", ["document_number"])

    op.create_table(
        "programs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(20), nullable=False, unique=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("faculty", sa.String(200), nullable=True),
        sa.Column("active", sa.Boolean, nullable=False, server_default="true"),
    )

    op.create_table(
        "admissions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("student_id", UUID(as_uuid=True), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("program_id", UUID(as_uuid=True), sa.ForeignKey("programs.id"), nullable=False),
        sa.Column("cohort", sa.String(10), nullable=False),
        sa.Column("admission_date", sa.Date, nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_admissions_cohort", "admissions", ["cohort"])
    op.create_index("ix_admissions_program_id", "admissions", ["program_id"])

    op.create_table(
        "icfes_results",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("student_id", UUID(as_uuid=True), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("snp", sa.String(20), nullable=False, unique=True),
        sa.Column("exam_date", sa.Date, nullable=True),
        sa.Column("global_score", sa.Integer, nullable=False),
        sa.Column("global_percentile", sa.Integer, nullable=True),
        sa.Column("mathematics", sa.Float, nullable=False),
        sa.Column("mathematics_percentile", sa.Integer, nullable=True),
        sa.Column("reading_critical", sa.Float, nullable=False),
        sa.Column("reading_percentile", sa.Integer, nullable=True),
        sa.Column("social_citizens", sa.Float, nullable=False),
        sa.Column("social_percentile", sa.Integer, nullable=True),
        sa.Column("natural_sciences", sa.Float, nullable=False),
        sa.Column("science_percentile", sa.Integer, nullable=True),
        sa.Column("english", sa.Float, nullable=False),
        sa.Column("english_percentile", sa.Integer, nullable=True),
        sa.Column("english_level", sa.String(5), nullable=True),
        sa.Column("score_consistency_ok", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("extraction_status", sa.String(20), nullable=False, server_default="PROCESSED"),
        sa.Column("extraction_method", sa.String(10), nullable=False, server_default="DIGITAL"),
        sa.Column("pdf_format", sa.String(10), nullable=False),
        sa.Column("pdf_filename", sa.String(500), nullable=True),
        sa.Column("raw_data", JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_icfes_results_snp", "icfes_results", ["snp"])
    op.create_index("ix_icfes_results_global_score", "icfes_results", ["global_score"])

    op.create_table(
        "recommendations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("student_id", UUID(as_uuid=True), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("recommendation_type", sa.String(50), nullable=False),
        sa.Column("priority", sa.String(10), nullable=False),
        sa.Column("reason", sa.Text, nullable=True),
        sa.Column("cohort", sa.String(10), nullable=True),
        sa.Column("active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_recommendations_student_id", "recommendations", ["student_id"])
    op.create_index("ix_recommendations_cohort", "recommendations", ["cohort"])

    op.create_table(
        "pdf_processing_logs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("student_id", UUID(as_uuid=True), sa.ForeignKey("students.id"), nullable=True),
        sa.Column("extraction_method", sa.String(10), nullable=True),
        sa.Column("pdf_format", sa.String(10), nullable=True),
        sa.Column("processing_time_ms", sa.Integer, nullable=True),
        sa.Column("cohort", sa.String(10), nullable=True),
        sa.Column("program_code", sa.String(20), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_pdf_processing_logs_file_hash", "pdf_processing_logs", ["file_hash"])
    op.create_index("ix_pdf_processing_logs_status", "pdf_processing_logs", ["status"])
    op.create_index("ix_pdf_processing_logs_cohort", "pdf_processing_logs", ["cohort"])


def downgrade() -> None:
    op.drop_table("pdf_processing_logs")
    op.drop_table("recommendations")
    op.drop_table("icfes_results")
    op.drop_table("admissions")
    op.drop_table("programs")
    op.drop_table("students")
