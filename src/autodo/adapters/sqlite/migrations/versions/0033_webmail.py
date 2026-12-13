"""A mailbox names its web mail (change ``readable-mail``, CON-016).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0033
Revises: 0032
Create Date: 2026-12-13
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0033"
down_revision = "0032"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("mail_connection") as batch:
        batch.add_column(sa.Column("webmail", sa.Text(), nullable=False, server_default=""))


def downgrade() -> None:
    with op.batch_alter_table("mail_connection") as batch:
        batch.drop_column("webmail")
