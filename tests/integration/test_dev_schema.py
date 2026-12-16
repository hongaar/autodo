"""The dev instance keeps its data across schema edits (DEV-007)."""

from __future__ import annotations

import logging
import secrets
from pathlib import Path

import pytest

from autodo.adapters.sqlite.store import SqliteStore

KEY = secrets.token_bytes(32)


def _columns(store: SqliteStore, table: str) -> list[str]:
    with store.engine.connect() as c:
        return [str(r[1]) for r in c.exec_driver_sql(f'PRAGMA table_info("{table}")')]


def _old_database(path: Path) -> dict[str, object]:
    """A database at the newest revision whose ``llm_attempt`` lost ``masked``, as one made before
    the column was added in place; it holds one row."""
    store = SqliteStore.open(path, KEY)
    with store.engine.connect() as c:
        info = c.exec_driver_sql('PRAGMA table_info("llm_attempt")').all()
        row: dict[str, object] = {
            str(r[1]): 7 if str(r[2]).upper() == "INTEGER" else f"v-{r[1]}" for r in info
        }
        names = ", ".join(f'"{k}"' for k in row)
        marks = ", ".join("?" for _ in row)
        c.exec_driver_sql("PRAGMA foreign_keys=OFF")
        c.exec_driver_sql(
            f"INSERT INTO llm_attempt ({names}) VALUES ({marks})",  # noqa: S608 - fixed names
            tuple(row.values()),
        )
        c.exec_driver_sql('ALTER TABLE llm_attempt DROP COLUMN "masked"')
        c.commit()
    store.close()
    del row["masked"]
    return row


@pytest.mark.spec("DEV-007.a")
def test_a_column_added_in_place(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    path = tmp_path / "db" / "autodo.db"
    row = _old_database(path)
    with caplog.at_level(logging.WARNING):
        store = SqliteStore.open(path, KEY, reconcile=True)
    try:
        assert "masked" in _columns(store, "llm_attempt")
        with store.engine.connect() as c:
            found = c.exec_driver_sql("SELECT * FROM llm_attempt").mappings().one()
        assert found["masked"] == 0
        assert {k: found[k] for k in row} == row
        assert "llm_attempt" in caplog.text
        with store.engine.connect() as c:
            indexes = {str(r[1]) for r in c.exec_driver_sql('PRAGMA index_list("llm_attempt")')}
        assert "ix_llm_attempt_at" in indexes
    finally:
        store.close()


@pytest.mark.spec("DEV-007.b")
def test_not_outside_the_dev_loop(tmp_path: Path) -> None:
    path = tmp_path / "db" / "autodo.db"
    _old_database(path)
    store = SqliteStore.open(path, KEY)
    try:
        assert "masked" not in _columns(store, "llm_attempt")
    finally:
        store.close()


@pytest.mark.spec("DEV-007.a")
def test_an_up_to_date_database_is_left_alone(tmp_path: Path) -> None:
    from autodo.adapters.sqlite.dev_schema import reconcile

    store = SqliteStore.open(tmp_path / "db" / "autodo.db", KEY)
    try:
        assert reconcile(store.engine) == []
    finally:
        store.close()


@pytest.mark.spec("DEV-007.a")
def test_a_table_whose_name_is_stored_quoted(tmp_path: Path) -> None:
    """A table a batch migration remade is stored as ``CREATE TABLE "name"``; it is rebuilt too."""
    path = tmp_path / "db" / "autodo.db"
    store = SqliteStore.open(path, KEY)
    with store.engine.connect() as c:
        made = c.exec_driver_sql(
            "SELECT sql FROM sqlite_master WHERE name = 'mail_triage'"
        ).scalar()
        assert str(made).startswith('CREATE TABLE "mail_triage"')
        c.exec_driver_sql('ALTER TABLE mail_triage DROP COLUMN "record"')
        c.commit()
    store.close()
    store = SqliteStore.open(path, KEY, reconcile=True)
    try:
        assert "record" in _columns(store, "mail_triage")
    finally:
        store.close()
