"""The public calendar feed (change ``public-calendar-feed``, CAL-005, CAL-007).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0035
Revises: 0034
Create Date: 2026-12-15
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0035"
down_revision = "0034"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("calendar_feed") as batch:
        batch.add_column(sa.Column("public", sa.Integer(), nullable=False, server_default="0"))
        batch.add_column(
            sa.Column("plain_titles", sa.Integer(), nullable=False, server_default="0")
        )


def downgrade() -> None:
    with op.batch_alter_table("calendar_feed") as batch:
        batch.drop_column("plain_titles")
        batch.drop_column("public")
