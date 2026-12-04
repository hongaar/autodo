"""Todos, documents and the follow-up steps of triaged mail (mail-followups).

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("mail_triage", sa.Column("extract", sa.Text()))
    op.add_column("mail_triage", sa.Column("file", sa.Text()))
    for name in ("corrected", "completed"):
        op.add_column(
            "mail_triage",
            sa.Column(name, sa.Integer(), nullable=False, server_default=sa.text("0")),
        )
    op.create_table(
        "todo",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("notes", sa.Text()),
        sa.Column("due", sa.Text()),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("call_id", sa.Text()),
        sa.Column("closed_at", sa.Text()),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_todo_state_due", "todo", ["state", "due"])
    op.create_table(
        "document",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("doc_type", sa.Text(), nullable=False),
        sa.Column("doc_date", sa.Text()),
        sa.Column("counterparty", sa.Text()),
        sa.Column("amount_minor", sa.Integer()),
        sa.Column("currency", sa.Text()),
        sa.Column("end_date", sa.Text()),
        sa.Column("source_item", sa.Integer(), sa.ForeignKey("item.id"), nullable=False),
        sa.Column("file_key", sa.Text(), nullable=False),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("mime", sa.Text(), nullable=False),
        sa.Column("object_sha", sa.Text(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("review", sa.Text()),
        sa.Column("call_id", sa.Text()),
        sa.Column("model", sa.Text()),
        sa.Column("fact_item", sa.Integer(), sa.ForeignKey("item.id")),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ux_document_file", "document", ["source_item", "file_key"], unique=True)


def downgrade() -> None:
    op.drop_index("ux_document_file", "document")
    op.drop_table("document")
    op.drop_index("ix_todo_state_due", "todo")
    op.drop_table("todo")
    for name in ("completed", "corrected", "file", "extract"):
        op.drop_column("mail_triage", name)
