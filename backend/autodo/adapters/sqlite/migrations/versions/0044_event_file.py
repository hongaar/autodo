"""What a calendar file knows an event by (``calendar-files-in-mail``, EVT-017).

Revision ID: 0044
Revises: 0043
Create Date: 2026-12-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0044"
down_revision = "0043"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("calendar_event", sa.Column("file_uid", sa.Text()))
    op.add_column("calendar_event", sa.Column("file_sequence", sa.Integer()))
    op.add_column("calendar_event", sa.Column("file_content", sa.Text()))
    op.create_index("ix_calendar_event_file_uid", "calendar_event", ["file_uid"])


def downgrade() -> None:
    op.drop_index("ix_calendar_event_file_uid", "calendar_event")
    op.drop_column("calendar_event", "file_content")
    op.drop_column("calendar_event", "file_sequence")
    op.drop_column("calendar_event", "file_uid")
