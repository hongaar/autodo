"""Areas have a paper stock and users an area in view (change ``redesign-base``, SCP-010, API-006).

Existing areas get the stocks in order of their names, as new areas get them in order of creation.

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

STOCKS = ("mint", "sky", "butter", "lilac")


def upgrade() -> None:
    with op.batch_alter_table("scope") as batch:
        batch.add_column(sa.Column("stock", sa.Text()))
    with op.batch_alter_table("app_user") as batch:
        batch.add_column(sa.Column("area_id", sa.Integer()))
    bind = op.get_bind()
    areas = bind.execute(
        sa.text("SELECT id FROM scope WHERE parent_id IS NULL ORDER BY name_key")
    ).all()
    for n, (area_id,) in enumerate(areas):
        bind.execute(
            sa.text("UPDATE scope SET stock = :stock WHERE id = :id"),
            {"stock": STOCKS[n % len(STOCKS)], "id": area_id},
        )


def downgrade() -> None:
    with op.batch_alter_table("app_user") as batch:
        batch.drop_column("area_id")
    with op.batch_alter_table("scope") as batch:
        batch.drop_column("stock")
