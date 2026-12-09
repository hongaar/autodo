"""Users have their own settings (change ``settings-store``, SET-005).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0029
Revises: 0028
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0029"
down_revision = "0028"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_setting",
        sa.Column("user_name", sa.Text(), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("user_name", "key"),
        sqlite_strict=True,
    )


def downgrade() -> None:
    op.drop_table("user_setting")
