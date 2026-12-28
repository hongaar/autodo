"""Accounts without an IBAN, their kind and name, and accounts by hand
(``savings-and-investments``, LED-008, LED-033, LED-035, NW-011).

Revision ID: 0045
Revises: 0044
Create Date: 2026-12-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0045"
down_revision = "0044"
branch_labels = None
depends_on = None

EMPTY = sa.text("''")
EVERYDAY = sa.text("'everyday'")


def _known_by(table: str) -> None:
    op.add_column(table, sa.Column("reference", sa.Text(), nullable=False, server_default=EMPTY))
    op.add_column(table, sa.Column("number", sa.Text(), nullable=False, server_default=EMPTY))
    op.add_column(table, sa.Column("kind", sa.Text(), nullable=False, server_default=EVERYDAY))


def upgrade() -> None:
    _known_by("bank_link")
    _known_by("bank_account")
    op.add_column(
        "bank_account", sa.Column("name", sa.Text(), nullable=False, server_default=EMPTY)
    )
    op.add_column("bank_account", sa.Column("given_name", sa.Text()))
    op.add_column(
        "bank_account",
        sa.Column("earlier_minor", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.drop_index("ux_bank_account", "bank_account")
    op.create_index(
        "ux_bank_account", "bank_account", ["iban", "reference", "currency"], unique=True
    )
    op.add_column("bank_transaction", sa.Column("entry_type", sa.Text()))
    op.add_column("holding", sa.Column("account_kind", sa.Text()))
    op.add_column("holding", sa.Column("put_minor", sa.Integer()))
    op.add_column("holding", sa.Column("put_on", sa.Text()))
    op.create_table(
        "holding_payee",
        sa.Column("holding_id", sa.Integer(), sa.ForeignKey("holding.item_id"), primary_key=True),
        sa.Column("payee_key", sa.Text(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sqlite_strict=True,
    )


def downgrade() -> None:
    op.drop_table("holding_payee")
    for column in ("put_on", "put_minor", "account_kind"):
        op.drop_column("holding", column)
    op.drop_column("bank_transaction", "entry_type")
    op.drop_index("ux_bank_account", "bank_account")
    op.create_index("ux_bank_account", "bank_account", ["iban", "currency"], unique=True)
    for column in ("earlier_minor", "given_name", "name", "kind", "number", "reference"):
        op.drop_column("bank_account", column)
    for column in ("kind", "number", "reference"):
        op.drop_column("bank_link", column)
