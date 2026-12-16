"""Categories of payments, remembered choices and monthly limits (``categories``, CAT-001, BUD-002).

Schema only, plus the fixed list every instance starts with: data from before a stable v1 is wiped
on install, so nothing is converted.

Revision ID: 0039
Revises: 0038
Create Date: 2026-12-16
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0039"
down_revision = "0038"
branch_labels = None
depends_on = None

FIXED = (
    ("housing", "Housing"),
    ("energy", "Energy and water"),
    ("phone", "Phone and internet"),
    ("groceries", "Groceries"),
    ("eating_out", "Eating out"),
    ("transport", "Transport"),
    ("insurance", "Insurance"),
    ("health", "Health"),
    ("children", "Children"),
    ("shopping", "Shopping"),
    ("leisure", "Leisure"),
    ("taxes", "Taxes"),
    ("gifts", "Gifts and giving"),
    ("office", "Office and supplies"),
    ("software", "Software and services"),
    ("other", "Other"),
)
APART = (("income", "Income"), ("own", "Between your accounts"))


def upgrade() -> None:
    category = op.create_table(
        "category",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key", sa.Text(), nullable=False, unique=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("origin", sa.Text(), nullable=False),
        sa.Column("spending", sa.Integer(), nullable=False),
        sa.Column("made_on", sa.Text(), nullable=False),
        sa.Column("made_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "transaction_category",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("category.id"), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text()),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "category_rule",
        sa.Column("rule_key", sa.Text(), primary_key=True),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("category.id"), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "budget_limit",
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), primary_key=True),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("category.id"), primary_key=True),
        sa.Column("amount_minor", sa.Integer(), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    rows = [(k, n, 1) for k, n in FIXED] + [(k, n, 0) for k, n in APART]
    op.bulk_insert(
        category,
        [
            {
                "key": k,
                "name": n,
                "origin": "fixed",
                "spending": s,
                "made_on": "2026-01-01",
                "made_by": "system",
            }
            for k, n, s in rows
        ],
    )


def downgrade() -> None:
    op.drop_table("budget_limit")
    op.drop_table("category_rule")
    op.drop_table("transaction_category")
    op.drop_table("category")
