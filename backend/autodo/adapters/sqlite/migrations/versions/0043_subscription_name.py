"""The name a user gave a subscription (``clearer-money-sheets``, SUB-018).

Revision ID: 0043
Revises: 0042
Create Date: 2026-12-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0043"
down_revision = "0042"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("subscription", sa.Column("given_name", sa.Text()))


def downgrade() -> None:
    op.drop_column("subscription", "given_name")
