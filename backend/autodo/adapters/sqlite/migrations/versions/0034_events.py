"""Events on the Calendar (change ``calendar-events``, EVT-001).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0034
Revises: 0033
Create Date: 2026-12-15
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0034"
down_revision = "0033"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "calendar_event",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("day", sa.Text(), nullable=False),
        sa.Column("last_day", sa.Text()),
        sa.Column("starts_at", sa.Text()),
        sa.Column("ends_at", sa.Text()),
        sa.Column("time_zone", sa.Text(), nullable=False),
        sa.Column("place", sa.Text()),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("call_id", sa.Text()),
        sa.Column("fingerprint", sa.Text()),
        sa.Column("todo_id", sa.Integer()),
        sa.Column("at_hand", sa.Text()),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_calendar_event_day", "calendar_event", ["day"])
    op.create_index("ux_calendar_event_fingerprint", "calendar_event", ["fingerprint"], unique=True)


def downgrade() -> None:
    op.drop_index("ux_calendar_event_fingerprint", "calendar_event")
    op.drop_index("ix_calendar_event_day", "calendar_event")
    op.drop_table("calendar_event")
