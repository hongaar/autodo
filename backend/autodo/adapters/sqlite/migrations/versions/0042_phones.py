"""Phones that may ask for news (``phone-notifications``, USR-014).

Revision ID: 0042
Revises: 0041
Create Date: 2026-12-24
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0042"
down_revision = "0041"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "phone",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("user_name", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("key_hash", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ux_phone_key", "phone", ["key_hash"], unique=True)


def downgrade() -> None:
    op.drop_index("ux_phone_key", table_name="phone")
    op.drop_table("phone")
