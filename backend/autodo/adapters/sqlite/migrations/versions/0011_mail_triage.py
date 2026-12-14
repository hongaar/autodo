"""Mail triage, mailbox action settings and the links between mails and actions (mail-triage).

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

_SETTINGS = (
    ("tidy", sa.Integer(), "0"),
    ("label_mode", sa.Text(), "'keywords'"),
    ("label_prefix", sa.Text(), "''"),
    ("completed_folder", sa.Text(), "'\\Archive'"),
    ("folder_prefix", sa.Text(), "''"),
    ("noise_folder", sa.Text(), "'Noise'"),
)


def upgrade() -> None:
    for name, kind, default in _SETTINGS:
        op.add_column(
            "mail_connection",
            sa.Column(name, kind, nullable=False, server_default=sa.text(default)),
        )
    op.add_column("mail_connection", sa.Column("keywords_ok", sa.Integer()))
    op.add_column(
        "mail_mailbox",
        sa.Column("backfill_tidy", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.create_table(
        "mail_triage",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column(
            "connection_id", sa.Integer(), sa.ForeignKey("mail_connection.id"), nullable=False
        ),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("placed", sa.Integer(), nullable=False),
        sa.Column("categorise", sa.Integer(), nullable=False),
        sa.Column("tidy", sa.Integer(), nullable=False),
        sa.Column("seen", sa.Integer(), nullable=False),
        sa.Column("category", sa.Text()),
        sa.Column("confidence_pm", sa.Integer()),
        sa.Column("reason", sa.Text()),
        sa.Column("review", sa.Text()),
        sa.Column("call_id", sa.Text()),
        sa.Column("model", sa.Text()),
        sa.Column("triaged_at", sa.Text()),
        sa.Column("sort_at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_mail_triage_state", "mail_triage", ["connection_id", "state", "sort_at"])
    op.create_table(
        "mail_action",
        sa.Column("action_id", sa.Integer(), sa.ForeignKey("action.id"), primary_key=True),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_mail_action_item", "mail_action", ["item_id"])
    op.create_table(
        "mail_waiting",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), nullable=False),
        sa.Column(
            "connection_id", sa.Integer(), sa.ForeignKey("mail_connection.id"), nullable=False
        ),
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("tool", sa.Text(), nullable=False),
        sa.Column("inputs", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("mailbox", sa.Text(), nullable=False),
        sa.Column("create_action_id", sa.Integer(), sa.ForeignKey("action.id"), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_mail_waiting_mailbox", "mail_waiting", ["connection_id", "mailbox"])


def downgrade() -> None:
    for name in ("mail_waiting", "mail_action", "mail_triage"):
        op.drop_table(name)
    with op.batch_alter_table("mail_mailbox") as batch:
        batch.drop_column("backfill_tidy")
    with op.batch_alter_table("mail_connection") as batch:
        for name, _, _ in _SETTINGS:
            batch.drop_column(name)
        batch.drop_column("keywords_ok")
