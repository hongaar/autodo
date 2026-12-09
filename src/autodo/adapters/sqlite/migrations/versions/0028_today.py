"""Card details on todos, fixed answers on questions, and the last press on each card of Today
(change ``redesign-today``, TDO-010, TDO-011, BRF-011).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0028
Revises: 0027
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0028"
down_revision = "0027"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("todo") as batch:
        batch.add_column(sa.Column("details", sa.Text()))
    with op.batch_alter_table("question") as batch:
        batch.add_column(sa.Column("answers", sa.Text()))
        batch.add_column(sa.Column("answer", sa.Text()))
    op.create_table(
        "card_press",
        sa.Column("card", sa.Text(), primary_key=True),
        sa.Column("press", sa.Text(), nullable=False),
        sa.Column("until", sa.Text()),
        sa.Column("data", sa.Text()),
        sa.Column("at", sa.Text(), nullable=False),
        sa.Column("by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )


def downgrade() -> None:
    op.drop_table("card_press")
    with op.batch_alter_table("question") as batch:
        batch.drop_column("answer")
        batch.drop_column("answers")
    with op.batch_alter_table("todo") as batch:
        batch.drop_column("details")
