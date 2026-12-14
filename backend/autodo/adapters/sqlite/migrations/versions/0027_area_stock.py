"""Areas have a paper stock and users an area in view (change ``redesign-base``, SCP-010, API-006).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0027
Revises: 0026
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("scope") as batch:
        batch.add_column(sa.Column("stock", sa.Text()))
    with op.batch_alter_table("app_user") as batch:
        batch.add_column(sa.Column("area_id", sa.Integer()))


def downgrade() -> None:
    with op.batch_alter_table("app_user") as batch:
        batch.drop_column("area_id")
    with op.batch_alter_table("scope") as batch:
        batch.drop_column("stock")
