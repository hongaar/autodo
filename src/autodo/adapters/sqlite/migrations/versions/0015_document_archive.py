"""Folders per scope, a folder and an OCRed object per document (document-archive).

Existing documents stay in the scope's root, ``Unsorted`` (ARC-006).

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "folder",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("parent_id", sa.Integer(), sa.ForeignKey("folder.id")),
        sa.Column("name", sa.Text()),
        sa.Column("subject_id", sa.Integer(), sa.ForeignKey("item.id")),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_folder_scope", "folder", ["scope_id"])
    op.create_index("ux_folder_subject", "folder", ["scope_id", "subject_id"], unique=True)
    with op.batch_alter_table("document") as batch:
        batch.add_column(sa.Column("folder_id", sa.Integer()))
        batch.add_column(sa.Column("ocr_sha", sa.Text()))


def downgrade() -> None:
    with op.batch_alter_table("document") as batch:
        batch.drop_column("ocr_sha")
        batch.drop_column("folder_id")
    op.drop_index("ux_folder_subject", "folder")
    op.drop_index("ix_folder_scope", "folder")
    op.drop_table("folder")
