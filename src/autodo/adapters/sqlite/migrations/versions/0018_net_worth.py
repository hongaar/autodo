"""Holdings and their valuations (net-worth).

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-07
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "holding",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "valuation",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("holding_id", sa.Integer(), sa.ForeignKey("holding.item_id"), nullable=False),
        sa.Column("on_date", sa.Text(), nullable=False),
        sa.Column("amount_minor", sa.Integer()),
        sa.Column("payout_minor", sa.Integer()),
        sa.Column("payout_from", sa.Text()),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("item.id")),
        sa.Column("recorded_at", sa.Text(), nullable=False),
        sa.Column("recorded_by", sa.Text(), nullable=False),
        sa.Column("deleted_at", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index("ix_valuation_holding", "valuation", ["holding_id", "on_date"])


def downgrade() -> None:
    op.drop_index("ix_valuation_holding", "valuation")
    op.drop_table("valuation")
    op.drop_table("holding")
