"""add job_id to pdf_processing_logs

Revision ID: 002
Revises: 001
Create Date: 2026-06-18
"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "pdf_processing_logs",
        sa.Column("job_id", sa.String(36), nullable=True),
    )
    op.create_index("ix_pdf_processing_logs_job_id", "pdf_processing_logs", ["job_id"])


def downgrade() -> None:
    op.drop_index("ix_pdf_processing_logs_job_id", table_name="pdf_processing_logs")
    op.drop_column("pdf_processing_logs", "job_id")
