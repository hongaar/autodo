"""Per-user theme preference (friendly-ui, UIX-006, design D8).

``theme`` is ``light``, ``dark`` or NULL for "match my device". ``theme_at`` and ``theme_by``
record who set it
and when (USR-006).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("app_user") as batch:
        batch.add_column(sa.Column("theme", sa.Text(), nullable=True))
        batch.add_column(sa.Column("theme_at", sa.Text(), nullable=True))
        batch.add_column(sa.Column("theme_by", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("app_user") as batch:
        batch.drop_column("theme_by")
        batch.drop_column("theme_at")
        batch.drop_column("theme")
