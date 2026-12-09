"""Mail, memory episodes and conversations in the search index
(search-mail-episodes-conversations, SRH-010 to SRH-012).

Triggers mark a changed mail or conversation, and a conversation whose messages change, in
``search_dirty``. Episodes are not items: they are marked with their negated id (design D1).
``search_entry`` gets the user a conversation belongs to (SRH-010). The service rebuilds the
index once, as its version went up.

Revision ID: 0024
Revises: 0023
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None

WATCHED = {
    # table: the expression (of NEW or OLD) that names the entry that changes
    "mail_message": "{row}.item_id",
    "conversation": "{row}.item_id",
    "chat_message": "{row}.conversation_id",
    "episode": "-{row}.id",
}


def _triggers() -> list[str]:
    found: list[str] = []
    for table, key in WATCHED.items():
        for event, row in (("INSERT", "NEW"), ("UPDATE", "NEW"), ("DELETE", "OLD")):
            name = f"search_dirty_{table}_{event.lower()}"
            mark = f"INSERT OR IGNORE INTO search_dirty (item_id) VALUES ({key.format(row=row)})"  # noqa: S608 - constants above
            found.append(f"CREATE TRIGGER {name} AFTER {event} ON {table} BEGIN {mark}; END")
    return found


def _trigger_names() -> list[str]:
    return [f"search_dirty_{t}_{e}" for t in WATCHED for e in ("insert", "update", "delete")]


def upgrade() -> None:
    with op.batch_alter_table("search_entry") as batch:
        batch.add_column(sa.Column("user_name", sa.Text()))
    for trigger in _triggers():
        op.execute(trigger)


def downgrade() -> None:
    for name in _trigger_names():
        op.execute(f"DROP TRIGGER IF EXISTS {name}")
    op.execute("DELETE FROM search_dirty WHERE item_id < 0")
    with op.batch_alter_table("search_entry") as batch:
        batch.drop_column("user_name")
