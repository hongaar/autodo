"""Interest a bank adds to the balance (``interest-in-the-balance``, LED-038 to LED-041).

Revision ID: 0047
Revises: 0046
Create Date: 2026-12-31
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0047"
down_revision = "0046"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("bank_account", sa.Column("interest_in", sa.Text()))
    op.create_table(
        "bank_interest",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("bank_account.id"), nullable=False),
        sa.Column("link_id", sa.Integer(), sa.ForeignKey("bank_link.id"), nullable=False),
        sa.Column(
            "statement_row", sa.Integer(), sa.ForeignKey("bank_statement.id"), nullable=False
        ),
        sa.Column("day", sa.Text(), nullable=False),
        sa.Column("amount_minor", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("deleted_at", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index("ix_bank_interest_account", "bank_interest", ["account_id"])
    # A fetch that was off is no error any more; the next one adds what it left out.
    op.execute("UPDATE bank_connection SET last_error = NULL WHERE last_error LIKE 'off %'")


def downgrade() -> None:
    op.drop_index("ix_bank_interest_account", "bank_interest")
    op.drop_table("bank_interest")
    op.drop_column("bank_account", "interest_in")
