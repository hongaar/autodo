"""VAT lines, filing periods and per-period entries; the extraction's VAT (vat-return).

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
    with op.batch_alter_table("document") as batch:
        batch.add_column(sa.Column("extracted_vat", sa.Text()))
    op.create_table(
        "vat_document",
        sa.Column("document_item", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("direction", sa.Text()),
        sa.Column("review", sa.Text()),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "vat_line",
        sa.Column("document_item", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("position", sa.Integer(), primary_key=True),
        sa.Column("rate_bp", sa.Integer(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("net_minor", sa.Integer(), nullable=False),
        sa.Column("vat_minor", sa.Integer(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "vat_period",
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), primary_key=True),
        sa.Column("length", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "vat_entry",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("period", sa.Text(), nullable=False),
        sa.Column("box", sa.Text(), nullable=False),
        sa.Column("net_minor", sa.Integer(), nullable=False),
        sa.Column("vat_minor", sa.Integer(), nullable=False),
        sa.Column("entered_at", sa.Text(), nullable=False),
        sa.Column("entered_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_vat_entry_period", "vat_entry", ["scope_id", "period", "box"])


def downgrade() -> None:
    op.drop_index("ix_vat_entry_period", "vat_entry")
    op.drop_table("vat_entry")
    op.drop_table("vat_period")
    op.drop_table("vat_line")
    op.drop_table("vat_document")
    with op.batch_alter_table("document") as batch:
        batch.drop_column("extracted_vat")
