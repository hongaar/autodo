"""Pairs of a transaction and an invoice that a user dismissed (reconcile-invoices).

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-07
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "reconciliation_dismissed",
        sa.Column("transaction_item", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("document_item", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("dismissed_at", sa.Text(), nullable=False),
        sa.Column("dismissed_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )


def downgrade() -> None:
    op.drop_table("reconciliation_dismissed")
