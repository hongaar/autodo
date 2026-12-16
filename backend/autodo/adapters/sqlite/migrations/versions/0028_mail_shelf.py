"""A mail keeps its gist, and a user can put mail away in autodo (change ``redesign-mail``,
MTR-020, MTR-023).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0028
Revises: 0027
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0028"
down_revision = "0027"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("mail_triage") as batch:
        batch.add_column(sa.Column("gist", sa.Text()))
        batch.add_column(
            sa.Column("record", sa.Integer(), nullable=False, server_default=sa.text("0"))
        )
    op.create_table(
        "mail_put_away",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("put_at", sa.Text(), nullable=False),
        sa.Column("put_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )


def downgrade() -> None:
    op.drop_table("mail_put_away")
    with op.batch_alter_table("mail_triage") as batch:
        batch.drop_column("record")
        batch.drop_column("gist")
