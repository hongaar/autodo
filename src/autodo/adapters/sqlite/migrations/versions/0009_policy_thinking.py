"""Whether models may think before they answer, in the defaults (llm-thinking-control, LLM-017).

``workload_policy.thinking`` is ``off``, ``on`` or not set (``NULL``: the recommended ``off``).

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("workload_policy") as batch:
        batch.add_column(sa.Column("thinking", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("workload_policy") as batch:
        batch.drop_column("thinking")
