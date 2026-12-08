"""Search across everything: the search index, its vectors, and embedding model connections
(search-everything, SRH-001, SRH-009, CON-015).

Triggers mark every item whose searchable text may have changed in ``search_dirty``; the search
service refreshes those entries before the next search (design D3). Every existing item starts
marked, so the first search builds the index.

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None

FTS = (
    "CREATE VIRTUAL TABLE search_fts USING fts5("
    "title, names, body, terms, tokenize = 'unicode61 remove_diacritics 2', prefix = '2 3')"
)
WATCHED = {
    # table: the column that names the item whose entry changes
    "item": "id",
    "document": "item_id",
    "todo": "item_id",
    "memory_fact": "item_id",
    "memory_rule": "item_id",
    "subject": "item_id",
    "subject_alias": "subject_id",
}


def _triggers() -> list[str]:
    found: list[str] = []
    for table, column in WATCHED.items():
        for event, row in (("INSERT", "NEW"), ("UPDATE", "NEW"), ("DELETE", "OLD")):
            name = f"search_dirty_{table}_{event.lower()}"
            mark = f"INSERT OR IGNORE INTO search_dirty (item_id) VALUES ({row}.{column})"  # noqa: S608 - constants above
            found.append(f"CREATE TRIGGER {name} AFTER {event} ON {table} BEGIN {mark}; END")
    return found


def _trigger_names() -> list[str]:
    return [f"search_dirty_{t}_{e}" for t in WATCHED for e in ("insert", "update", "delete")]


def upgrade() -> None:
    with op.batch_alter_table("llm_connection") as batch:
        batch.add_column(sa.Column("embedding", sa.Integer(), nullable=False, server_default="0"))
    op.create_table(
        "search_entry",
        sa.Column("item_id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("scope_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("on_date", sa.Text()),
        sa.Column("subject_id", sa.Integer()),
        sa.Column("sensitive", sa.Integer(), nullable=False),
        sa.Column("embed_sha", sa.Text(), nullable=False),
        sa.Column("indexed_at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_search_entry_scope", "search_entry", ["scope_id"])
    op.create_index("ix_search_entry_subject", "search_entry", ["subject_id"])
    op.create_table(
        "search_dirty",
        sa.Column("item_id", sa.Integer(), primary_key=True),
        sqlite_strict=True,
    )
    op.create_table(
        "search_vector",
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("model_key", sa.Text(), nullable=False),
        sa.Column("text_sha", sa.Text(), nullable=False),
        sa.Column("dims", sa.Integer(), nullable=False),
        sa.Column("vector", sa.LargeBinary(), nullable=False),
        sa.PrimaryKeyConstraint("item_id", "model_key"),
        sqlite_strict=True,
    )
    op.execute(FTS)
    for trigger in _triggers():
        op.execute(trigger)
    op.execute("INSERT OR IGNORE INTO search_dirty (item_id) SELECT id FROM item")


def downgrade() -> None:
    for name in _trigger_names():
        op.execute(f"DROP TRIGGER IF EXISTS {name}")
    op.execute("DROP TABLE IF EXISTS search_fts")
    op.drop_table("search_vector")
    op.drop_table("search_dirty")
    op.drop_index("ix_search_entry_subject", "search_entry")
    op.drop_index("ix_search_entry_scope", "search_entry")
    op.drop_table("search_entry")
    with op.batch_alter_table("llm_connection") as batch:
        batch.drop_column("embedding")
