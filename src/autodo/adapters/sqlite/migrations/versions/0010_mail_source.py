"""Mail connections, mailboxes, import batches, mails and their locations (mail-source).

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "mail_connection",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("host", sa.Text(), nullable=False),
        sa.Column("port", sa.Integer(), nullable=False),
        sa.Column("security", sa.Text(), nullable=False),
        sa.Column("user_name", sa.Text(), nullable=False),
        sa.Column("password", sa.Text(), nullable=False),
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("sweep_sent", sa.Integer(), nullable=False),
        sa.Column("pinned", sa.Text()),
        sa.Column("pending_cert", sa.Text()),
        sa.Column("tied_instance_id", sa.Text(), nullable=False),
        sa.Column("state", sa.Text()),
        sa.Column("last_error", sa.Text()),
        sa.Column("last_attempt_at", sa.Text()),
        sa.Column("last_success_at", sa.Text()),
        sa.Column("last_test_at", sa.Text()),
        sa.Column("last_test_ok", sa.Integer()),
        sa.Column("last_test_message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sa.Column("removed_at", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index(
        "ux_mail_connection_name",
        "mail_connection",
        ["name"],
        unique=True,
        sqlite_where=sa.text("removed_at IS NULL"),
    )
    op.create_table(
        "mail_mailbox",
        sa.Column(
            "connection_id", sa.Integer(), sa.ForeignKey("mail_connection.id"), nullable=False
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("uidvalidity", sa.Integer(), nullable=False),
        sa.Column("last_uid", sa.Integer(), nullable=False),
        sa.Column("start_uid", sa.Integer(), nullable=False),
        sa.Column("from_at", sa.Text(), nullable=False),
        sa.Column("backfill_days", sa.Integer()),
        sa.Column("backfill_since", sa.Text()),
        sa.Column("backfill_by", sa.Text()),
        sa.Column("backfill_at", sa.Text()),
        sa.Column("backfill_done", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("connection_id", "name"),
        sqlite_strict=True,
    )
    op.create_table(
        "import_batch",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("adapter_version", sa.Text(), nullable=False),
        sa.Column("started_at", sa.Text(), nullable=False),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "mail_message",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column(
            "connection_id", sa.Integer(), sa.ForeignKey("mail_connection.id"), nullable=False
        ),
        sa.Column("stable_id", sa.Text(), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("message_id", sa.Text()),
        sa.Column("adapter_version", sa.Text(), nullable=False),
        sa.Column("batch_id", sa.Integer(), sa.ForeignKey("import_batch.id"), nullable=False),
        sa.Column("internal_date", sa.Text()),
        sa.Column("sender", sa.Text(), nullable=False),
        sa.Column("recipients", sa.Text(), nullable=False),
        sa.Column("cc", sa.Text(), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("sent_at", sa.Text()),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("backfill", sa.Integer(), nullable=False),
        sa.Column("imported_at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index(
        "ux_mail_message_stable", "mail_message", ["connection_id", "stable_id"], unique=True
    )
    op.create_index("ix_mail_message_date", "mail_message", ["sent_at"])
    op.create_table(
        "mail_location",
        sa.Column("connection_id", sa.Integer(), nullable=False),
        sa.Column("mailbox", sa.Text(), nullable=False),
        sa.Column("uidvalidity", sa.Integer(), nullable=False),
        sa.Column("uid", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), nullable=False),
        sa.PrimaryKeyConstraint("connection_id", "mailbox", "uidvalidity", "uid"),
        sqlite_strict=True,
    )
    op.create_index("ix_mail_location_item", "mail_location", ["item_id"])


def downgrade() -> None:
    for name in ("mail_location", "mail_message", "import_batch", "mail_mailbox"):
        op.drop_table(name)
    op.drop_index("ux_mail_connection_name", "mail_connection")
    op.drop_table("mail_connection")
