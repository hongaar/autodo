"""The dev instance keeps its data across schema edits (DEV-007).

Before v1.0.0 a change edits the schema in place instead of adding a migration, so a dev
database made by an older schema can sit at the newest revision with a column missing. In the dev
loop only, the tables are compared with the schema the migrations make today, and each table that
differs is rebuilt with its rows kept, the way SQLite asks for a table to be changed: make the new
table, copy, drop the old one, rename.
"""

from __future__ import annotations

import logging
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, Engine, create_engine

log = logging.getLogger(__name__)

EMPTY = {"INTEGER": "0", "REAL": "0", "BLOB": "x''"}


@dataclass(frozen=True)
class Shape:
    sql: str
    columns: dict[str, tuple[str, bool, str | None]]
    """Each column's type, whether it is NOT NULL, and its default as SQL."""
    extras: list[str]
    """The CREATE statements of the table's own indexes and triggers."""


def _shapes(connection: Connection) -> dict[str, Shape]:
    rows = connection.exec_driver_sql(
        "SELECT name, sql FROM sqlite_master WHERE type = 'table' AND sql IS NOT NULL"
        " AND name NOT LIKE 'sqlite_%' AND name != 'alembic_version'"
    ).all()
    virtual = [str(name) for name, sql in rows if str(sql).upper().startswith("CREATE VIRTUAL")]
    shapes: dict[str, Shape] = {}
    for name, sql in rows:
        name = str(name)
        # A virtual table (the search index) and its shadow tables belong to their migration.
        if any(name == v or name.startswith(f"{v}_") for v in virtual):
            continue
        info = connection.exec_driver_sql(f'PRAGMA table_info("{name}")').all()
        columns = {
            str(r[1]): (str(r[2]).upper(), bool(r[3]), None if r[4] is None else str(r[4]))
            for r in info
        }
        extras = [
            str(row[0])
            for row in connection.exec_driver_sql(
                "SELECT sql FROM sqlite_master WHERE tbl_name = ? AND type IN ('index', 'trigger')"
                " AND sql IS NOT NULL",
                (name,),
            )
        ]
        shapes[name] = Shape(str(sql), columns, extras)
    return shapes


def _today() -> dict[str, Shape]:
    """The tables the migrations make today, read from a scratch database."""
    from autodo.adapters.sqlite.store import migrate

    with tempfile.TemporaryDirectory() as scratch:
        engine = create_engine(f"sqlite:///{Path(scratch) / 'today.db'}")
        try:
            migrate(engine)
            with engine.connect() as connection:
                return _shapes(connection)
        finally:
            engine.dispose()


def _rebuild(connection: Connection, name: str, old: Shape, new: Shape) -> None:
    temporary = f"_dev_new_{name}"
    # A table a batch migration remade is stored with its name quoted. No \b after the quote:
    # between `"` and a space there is no word boundary.
    head = rf'^CREATE TABLE\s+(?:"{name}"|{name}\b)'
    made = re.sub(head, f'CREATE TABLE "{temporary}"', new.sql, count=1)
    connection.exec_driver_sql(made)
    targets: list[str] = []
    sources: list[str] = []
    for column, (kind, not_null, default) in new.columns.items():
        if column in old.columns:
            targets.append(f'"{column}"')
            sources.append(f'"{column}"')
        elif not_null and default is None:
            targets.append(f'"{column}"')
            sources.append(EMPTY.get(kind, "''"))
    # Names come from sqlite_master, not from anyone's input.
    into, select = ", ".join(targets), ", ".join(sources)
    connection.exec_driver_sql(f'INSERT INTO "{temporary}" ({into}) SELECT {select} FROM "{name}"')  # noqa: S608
    connection.exec_driver_sql(f'DROP TABLE "{name}"')
    connection.exec_driver_sql(f'ALTER TABLE "{temporary}" RENAME TO "{name}"')
    for statement in new.extras:
        connection.exec_driver_sql(statement)


def reconcile(engine: Engine) -> list[str]:
    """Bring each table that differs from today's schema in line, keeping its rows.

    Returns the tables it changed."""
    today = _today()
    changed: list[str] = []
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.exec_driver_sql("PRAGMA legacy_alter_table=ON")
        connection.commit()
        try:
            with connection.begin():
                found = _shapes(connection)
                for name, new in today.items():
                    old = found.get(name)
                    if old is None:
                        connection.exec_driver_sql(new.sql)
                        for statement in new.extras:
                            connection.exec_driver_sql(statement)
                    elif old.columns != new.columns:
                        _rebuild(connection, name, old, new)
                    else:
                        continue
                    changed.append(name)
                broken: Any = connection.exec_driver_sql("PRAGMA foreign_key_check").first()
                if broken is not None:
                    raise RuntimeError(f"rows in {broken[0]} point at nothing after the rebuild")
        finally:
            connection.exec_driver_sql("PRAGMA legacy_alter_table=OFF")
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()
    for name in changed:
        log.warning("dev: brought the table %s in line with today's schema, keeping its rows", name)
    return changed
