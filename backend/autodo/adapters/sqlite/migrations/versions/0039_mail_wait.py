"""Mail you sent that waits for an answer (``waiting-on-others``, MTR-036 to MTR-039).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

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


def upgrade() -> None:
    with op.batch_alter_table("mail_message") as batch:
        batch.add_column(sa.Column("in_reply_to", sa.Text()))
        batch.add_column(sa.Column("refs", sa.Text()))
    op.create_table(
        "mail_wait",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column(
            "connection_id", sa.Integer(), sa.ForeignKey("mail_connection.id"), nullable=False
        ),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("sent_at", sa.Text(), nullable=False),
        sa.Column("ask", sa.Text()),
        sa.Column("reason", sa.Text()),
        sa.Column("call_id", sa.Text()),
        sa.Column("answer_item_id", sa.Integer(), sa.ForeignKey("item.id")),
        sa.Column("todo_action_id", sa.Integer(), sa.ForeignKey("action.id")),
        sa.Column("ended_by", sa.Text()),
        sa.Column("ended_at", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index("ix_mail_wait_state", "mail_wait", ["connection_id", "state"])


def downgrade() -> None:
    op.drop_index("ix_mail_wait_state", table_name="mail_wait")
    op.drop_table("mail_wait")
    with op.batch_alter_table("mail_message") as batch:
        batch.drop_column("refs")
        batch.drop_column("in_reply_to")
