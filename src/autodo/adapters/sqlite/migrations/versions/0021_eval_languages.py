"""Accuracy per language on eval results (dutch-language, LNG-004.b).

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("llm_eval_result") as batch:
        batch.add_column(sa.Column("accuracy_by_language", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("llm_eval_result") as batch:
        batch.drop_column("accuracy_by_language")
