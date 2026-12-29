"""The migrations create exactly the tables, columns and indexes of ``tables.py`` (design D4)."""

from __future__ import annotations

import secrets
from pathlib import Path

from autodo.adapters.sqlite import tables as t
from autodo.adapters.sqlite.store import SqliteStore


def test_migrations_match_the_table_definitions(tmp_path: Path) -> None:
    store = SqliteStore.open(tmp_path / "db" / "autodo.db", secrets.token_bytes(32))
    try:
        with store.engine.connect() as c:
            names = {
                r[0]
                for r in c.exec_driver_sql(
                    "SELECT name FROM sqlite_master"
                    " WHERE type='table' AND name != 'alembic_version'"
                )
                # the FTS5 table of the search index and its shadow tables (migration 0023)
                if not str(r[0]).startswith(t.SEARCH_FTS)
            }
            assert names == set(t.metadata.tables)
            for name, table in t.metadata.tables.items():
                columns = {
                    row[1]: (row[2], bool(row[3]), bool(row[5]))
                    for row in c.exec_driver_sql(f'PRAGMA table_info("{name}")')
                }
                expected = {
                    col.name: (
                        {"Integer": "INTEGER", "LargeBinary": "BLOB"}.get(
                            col.type.__class__.__name__, "TEXT"
                        ),
                        not col.nullable and not col.primary_key,
                        bool(col.primary_key),
                    )
                    for col in table.columns
                }
                actual = {k: (v[0], v[1] and not v[2], v[2]) for k, v in columns.items()}
                assert actual == expected, name
                strict = c.exec_driver_sql(
                    "SELECT sql FROM sqlite_master WHERE name = ?", (name,)
                ).scalar_one()
                assert str(strict).rstrip().endswith("STRICT"), name
                indexes = {
                    row[1]
                    for row in c.exec_driver_sql(f'PRAGMA index_list("{name}")')
                    if not str(row[1]).startswith("sqlite_autoindex")
                }
                assert indexes == {ix.name for ix in table.indexes}, name
            fts = c.exec_driver_sql(
                "SELECT sql FROM sqlite_master WHERE name = ?", (t.SEARCH_FTS,)
            ).scalar_one()
            assert "fts5" in str(fts)
            triggers = {
                str(r[0])
                for r in c.exec_driver_sql(
                    "SELECT tbl_name FROM sqlite_master WHERE type='trigger'"
                )
            }
            # a migration that rebuilds one of these tables must make its search triggers again
            assert triggers >= {"item", "document", "todo", "memory_fact", "memory_rule", "subject"}
    finally:
        store.close()


def test_pending_proposals_become_actions(tmp_path: Path) -> None:
    """Migration 0004 gives each pending memory proposal a proposed action (design D11)."""
    from datetime import UTC, datetime

    from alembic import command
    from alembic.config import Config

    from autodo.adapters.sqlite.store import MIGRATIONS, SqliteSession, create_cipher_engine
    from autodo.ports.assistant import State
    from autodo.ports.store import Attribution

    path = tmp_path / "db" / "autodo.db"
    path.parent.mkdir()
    key = secrets.token_bytes(32)
    engine = create_cipher_engine(path, key)
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    by = Attribution("job:memory-update", "inst-1", datetime(2026, 12, 1, tzinfo=UTC))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0003")
        session = SqliteSession(connection)
        session.add_instance("inst-1", "test", by)
        scope_id = session.add_scope("Example BV", by)
        proposal = session.add_proposal(
            scope_id, "add_rule", None, "Invoices go here", "Seen twice", (), 900, "c1", 0, by
        )
    engine.dispose()
    store = SqliteStore.open(path, key)
    try:
        with store.session() as session:
            found = session.get_proposal(proposal)
            assert found is not None and found.action_id is not None
            action = session.get_action(found.action_id)
            assert action is not None
            assert (action.tool, action.state, action.scope_id) == (
                "memory.change",
                State.PROPOSED,
                scope_id,
            )
            assert action.inputs == {"proposal_id": proposal}
            assert action.call_ids == ("c1",)
    finally:
        store.close()


def test_moves_waiting_for_a_noise_folder_go_to_the_inbox_check(tmp_path: Path) -> None:
    """Migration 0046: a move that waited for the noise folder no longer waits for it."""
    from alembic import command
    from alembic.config import Config

    from autodo.adapters.sqlite.store import MIGRATIONS, create_cipher_engine

    path = tmp_path / "autodo.db"
    engine = create_cipher_engine(path, secrets.token_bytes(32))
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    with engine.connect() as c:
        c.exec_driver_sql("PRAGMA foreign_keys = OFF")
        c.commit()
        with c.begin():
            config.attributes["connection"] = c
            command.upgrade(config, "0045")
            for number, tool, box in ((1, "mail.move", "Noise"), (2, "mail.label", "Labels/A")):
                columns = c.exec_driver_sql("PRAGMA table_info(action)").fetchall()
                needed = {r[1]: 0 if r[2] == "INTEGER" else "{}" for r in columns if r[3]}
                needed |= {"id": number, "tool": "mail.create_mailbox", "state": "proposed"}
                c.exec_driver_sql(
                    f"INSERT INTO action ({', '.join(needed)})"  # noqa: S608 - names of the schema
                    f" VALUES ({', '.join('?' * len(needed))})",
                    tuple(needed.values()),
                )
                c.exec_driver_sql(
                    "INSERT INTO mail_waiting VALUES (?, 1, 1, 1, ?, '{}', 'why', ?, ?)",
                    (number, tool, box, number),
                )
            command.upgrade(config, "0046")
            states = c.exec_driver_sql("SELECT state FROM action ORDER BY id").scalars().all()
            boxes = c.exec_driver_sql("SELECT mailbox FROM mail_waiting ORDER BY id").scalars()
            assert list(states) == ["dismissed", "proposed"]
            assert boxes.all() == ["INBOX", "Labels/A"]
    engine.dispose()
