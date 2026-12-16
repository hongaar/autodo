"""Bank connections through bank APIs (``bank-api-sources``, SEB-001 to SEB-007, SRB-001, LED-028).

Revision ID: 0041
Revises: 0040
Create Date: 2026-12-16
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0041"
down_revision = "0040"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "bank_app",
        sa.Column("provider", sa.Text(), primary_key=True),
        sa.Column("app_id", sa.Text()),
        sa.Column("private_key", sa.Text(), nullable=False),
        sa.Column("public_key", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "bank_connection",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("adapter", sa.Text(), nullable=False),
        sa.Column("bank", sa.Text(), nullable=False),
        sa.Column("country", sa.Text(), nullable=False),
        sa.Column("session_id", sa.Text()),
        sa.Column("secret", sa.Text()),
        sa.Column("valid_until", sa.Text()),
        sa.Column("last_fetch_at", sa.Text()),
        sa.Column("last_error", sa.Text()),
        sa.Column("renew_todo_id", sa.Integer()),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("removed_at", sa.Text()),
        sqlite_strict=True,
    )
    op.create_table(
        "bank_link",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "connection_id", sa.Integer(), sa.ForeignKey("bank_connection.id"), nullable=False
        ),
        sa.Column("uid", sa.Text(), nullable=False),
        sa.Column("iban", sa.Text(), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("business", sa.Integer(), nullable=False),
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id")),
        sa.Column("base_minor", sa.Integer()),
        sa.Column("base_day", sa.Text()),
        sa.Column("last_fetch_at", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index("ix_bank_link_connection", "bank_link", ["connection_id"])
    op.create_table(
        "bank_auth",
        sa.Column("state", sa.Text(), primary_key=True),
        sa.Column("bank", sa.Text(), nullable=False),
        sa.Column("country", sa.Text(), nullable=False),
        sa.Column("connection_id", sa.Integer(), sa.ForeignKey("bank_connection.id")),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "bank_entry_source",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column(
            "statement_row", sa.Integer(), sa.ForeignKey("bank_statement.id"), primary_key=True
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sqlite_strict=True,
    )


def downgrade() -> None:
    op.drop_table("bank_entry_source")
    op.drop_table("bank_auth")
    op.drop_index("ix_bank_link_connection", table_name="bank_link")
    op.drop_table("bank_link")
    op.drop_table("bank_connection")
    op.drop_table("bank_app")
