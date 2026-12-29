"""All mail that leaves the inbox goes to the completed folder (``inbox-until-put-away``, MTR-006).

Moves that waited for a noise folder to be made are requested at the next check, and the
question to make that folder goes.

Revision ID: 0046
Revises: 0045
Create Date: 2026-12-29
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0046"
down_revision = "0045"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE action SET state = 'dismissed' WHERE state = 'proposed' AND id IN"
        " (SELECT create_action_id FROM mail_waiting WHERE tool = 'mail.move')"
    )
    op.execute("UPDATE mail_waiting SET mailbox = 'INBOX' WHERE tool = 'mail.move'")
    op.drop_column("mail_connection", "noise_folder")
    op.drop_column("mail_connection", "folder_prefix")


def downgrade() -> None:
    op.add_column(
        "mail_connection",
        sa.Column("folder_prefix", sa.Text(), nullable=False, server_default=sa.text("''")),
    )
    op.add_column(
        "mail_connection",
        sa.Column("noise_folder", sa.Text(), nullable=False, server_default=sa.text("'Noise'")),
    )
