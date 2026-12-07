"""Bank accounts, statements and transactions (ledger-camt053).

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-07
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "bank_account",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("iban", sa.Text(), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("deleted_at", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index("ux_bank_account", "bank_account", ["iban", "currency"], unique=True)
    op.create_table(
        "bank_statement",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("bank_account.id"), nullable=False),
        sa.Column("statement_id", sa.Text(), nullable=False),
        sa.Column("period_start", sa.Text()),
        sa.Column("period_end", sa.Text()),
        sa.Column("opening_minor", sa.Integer(), nullable=False),
        sa.Column("closing_minor", sa.Integer(), nullable=False),
        sa.Column("closing_date", sa.Text(), nullable=False),
        sa.Column("batch_id", sa.Integer(), sa.ForeignKey("import_batch.id"), nullable=False),
        sa.Column("object_sha", sa.Text(), nullable=False),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("source_item", sa.Integer(), sa.ForeignKey("item.id")),
        sa.Column("deleted_at", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index("ix_bank_statement_account", "bank_statement", ["account_id"])
    op.create_table(
        "bank_transaction",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("bank_account.id"), nullable=False),
        sa.Column(
            "statement_row", sa.Integer(), sa.ForeignKey("bank_statement.id"), nullable=False
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("entry_key", sa.Text(), nullable=False),
        sa.Column("booked", sa.Text(), nullable=False),
        sa.Column("value_date", sa.Text()),
        sa.Column("amount_minor", sa.Integer(), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("counterparty", sa.Text()),
        sa.Column("counterparty_iban", sa.Text()),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("bank_ref", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index(
        "ux_bank_transaction_key", "bank_transaction", ["account_id", "entry_key"], unique=True
    )
    op.create_index("ix_bank_transaction_booked", "bank_transaction", ["account_id", "booked"])


def downgrade() -> None:
    op.drop_index("ix_bank_transaction_booked", "bank_transaction")
    op.drop_index("ux_bank_transaction_key", "bank_transaction")
    op.drop_table("bank_transaction")
    op.drop_index("ix_bank_statement_account", "bank_statement")
    op.drop_table("bank_statement")
    op.drop_index("ux_bank_account", "bank_account")
    op.drop_table("bank_account")
