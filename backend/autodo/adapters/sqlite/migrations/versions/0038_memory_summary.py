"""An area's summary of its facts and rules (``summarise-area-memory``, MEM-015).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0038
Revises: 0037
Create Date: 2026-12-16
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0038"
down_revision = "0037"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "memory_summary",
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), primary_key=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("item_ids", sa.Text(), nullable=False),
        sa.Column("made_at", sa.Text(), nullable=False),
        sa.Column("call_id", sa.Text()),
        sqlite_strict=True,
    )


def downgrade() -> None:
    op.drop_table("memory_summary")
