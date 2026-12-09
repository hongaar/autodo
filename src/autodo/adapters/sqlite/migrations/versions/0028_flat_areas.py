"""Areas are a flat list with one default area (change ``flat-areas``, SCP-011, SCP-013).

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
    with op.batch_alter_table("scope") as batch:
        batch.drop_column("parent_id")
        batch.add_column(sa.Column("is_default", sa.Integer(), nullable=False, server_default="0"))
        batch.create_index(
            "ux_scope_default",
            ["is_default"],
            unique=True,
            sqlite_where=sa.text("is_default = 1"),
        )


def downgrade() -> None:
    with op.batch_alter_table("scope") as batch:
        batch.drop_index("ux_scope_default")
        batch.drop_column("is_default")
        batch.add_column(sa.Column("parent_id", sa.Integer(), sa.ForeignKey("scope.id")))
