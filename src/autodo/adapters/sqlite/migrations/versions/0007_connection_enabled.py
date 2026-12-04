"""A model connection can be switched off (model-on-off, CON-007).

``llm_connection.enabled`` is 1 while the router may use the connection; every one starts on.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("llm_connection") as batch:
        batch.add_column(sa.Column("enabled", sa.Integer(), nullable=False, server_default="1"))


def downgrade() -> None:
    with op.batch_alter_table("llm_connection") as batch:
        batch.drop_column("enabled")
