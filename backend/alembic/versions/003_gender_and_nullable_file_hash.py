"""add gender to students; make file_hash nullable for batch pre-queuing

Revision ID: 003
Revises: 002
Create Date: 2026-06-19
"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "students",
        sa.Column("gender", sa.String(1), nullable=True),
    )
    op.alter_column(
        "pdf_processing_logs",
        "file_hash",
        existing_type=sa.String(64),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "pdf_processing_logs",
        "file_hash",
        existing_type=sa.String(64),
        nullable=False,
    )
    op.drop_column("students", "gender")
