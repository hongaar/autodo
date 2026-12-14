"""Lead times and repeating todos, deadline todos and calendar feeds (todos-deadlines).

Existing todos get the default lead time of 7 days and no recurrence (TDO-006, TDO-007).

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-05
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("todo") as batch:
        batch.add_column(
            sa.Column("lead_days", sa.Integer(), nullable=False, server_default=sa.text("7"))
        )
        batch.add_column(sa.Column("repeat_unit", sa.Text()))
        batch.add_column(sa.Column("repeat_every", sa.Integer()))
        batch.add_column(sa.Column("series_start", sa.Text()))
        batch.add_column(
            sa.Column("series_n", sa.Integer(), nullable=False, server_default=sa.text("0"))
        )
        batch.add_column(sa.Column("next_todo", sa.Integer()))
    op.create_table(
        "deadline_todo",
        sa.Column("fact_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("todo_id", sa.Integer()),
        sa.Column("action_id", sa.Integer()),
        sa.Column("settled_action_id", sa.Integer()),
        sa.Column("created_at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "calendar_feed",
        sa.Column("user_name", sa.Text(), primary_key=True),
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("scope_ids", sa.Text()),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("last_fetch_at", sa.Text()),
        sa.Column("last_fetch_client", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index("ux_calendar_feed_token", "calendar_feed", ["token_hash"], unique=True)


def downgrade() -> None:
    op.drop_index("ux_calendar_feed_token", "calendar_feed")
    op.drop_table("calendar_feed")
    op.drop_table("deadline_todo")
    with op.batch_alter_table("todo") as batch:
        for name in (
            "next_todo",
            "series_n",
            "series_start",
            "repeat_every",
            "repeat_unit",
            "lead_days",
        ):
            batch.drop_column(name)
