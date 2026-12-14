"""The file inbox: files that came in by upload or through the inbox folder (file-inbox-source).

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "inbox_file",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("origin", sa.Text(), nullable=False),
        sa.Column("path", sa.Text()),
        sa.Column("uploaded_by", sa.Text()),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("modified", sa.Text()),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("mime", sa.Text(), nullable=False),
        sa.Column("received_at", sa.Text(), nullable=False),
        sa.Column("detect", sa.Integer(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text()),
        sa.Column("duplicate_of", sa.Integer(), sa.ForeignKey("item.id")),
        sa.Column("action_id", sa.Integer()),
        sqlite_strict=True,
    )
    op.create_index("ix_inbox_file_sha", "inbox_file", ["sha256"])
    op.create_index("ix_inbox_file_path", "inbox_file", ["path"])


def downgrade() -> None:
    op.drop_index("ix_inbox_file_path", "inbox_file")
    op.drop_index("ix_inbox_file_sha", "inbox_file")
    op.drop_table("inbox_file")
