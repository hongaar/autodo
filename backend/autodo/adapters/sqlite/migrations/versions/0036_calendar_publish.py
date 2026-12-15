"""The Tailscale key that publishes the public calendar feed (``calendar-feed-tailscale``, CAL-010),
and whether it is paused from Connections (``funnel-pause``, CAL-013).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0036
Revises: 0035
Create Date: 2026-12-15
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0036"
down_revision = "0035"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "calendar_publish",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("auth_key", sa.Text(), nullable=False),
        sa.Column("set_at", sa.Text(), nullable=False),
        sa.Column("set_by", sa.Text(), nullable=False),
        sa.Column("paused", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sqlite_strict=True,
    )


def downgrade() -> None:
    op.drop_table("calendar_publish")
