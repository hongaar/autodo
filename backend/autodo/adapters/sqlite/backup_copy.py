"""Consistent, still-encrypted database copies and their facts (spec STO-010)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from autodo.adapters.sqlite.store import connect

PLAIN_SQLITE_HEADER = b"SQLite format 3\x00"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def is_plain_sqlite(path: Path) -> bool:
    """True for an unencrypted SQLite file, which a vault never writes."""
    try:
        with path.open("rb") as handle:
            return handle.read(len(PLAIN_SQLITE_HEADER)) == PLAIN_SQLITE_HEADER
    except OSError:
        return False


def copy_database(live: Path, target: Path, key: bytes) -> None:
    """Copy ``live`` to ``target`` with the online backup API, keyed with the same key.

    The copy is a consistent snapshot of committed data, even while other connections write.
    """
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    source: Any = connect(live, key)
    try:
        destination: Any = connect(target, key)
        try:
            destination.execute("PRAGMA journal_mode=DELETE")
            source.backup(destination)
        finally:
            destination.close()
    finally:
        source.close()
    target.chmod(0o600)


def integrity(database: Path, key: bytes) -> str:
    """``ok`` for a healthy database that opens with ``key``; otherwise the problem."""
    try:
        connection: Any = connect(database, key, read_only=True)
    except Exception as exc:
        return f"cannot open: {type(exc).__name__}"
    try:
        rows = connection.execute("PRAGMA integrity_check").fetchall()
    except Exception as exc:
        return f"cannot be read with this key: {type(exc).__name__}"
    finally:
        connection.close()
    return "; ".join(str(r[0]) for r in rows)


def row_counts(database: Path, key: bytes) -> dict[str, int]:
    connection: Any = connect(database, key, read_only=True)
    try:
        tables = [
            str(r[0])
            for r in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                " ORDER BY name"
            )
        ]
        return {
            table: int(connection.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0])  # noqa: S608 - names from sqlite_master
            for table in tables
        }
    finally:
        connection.close()


VOLATILE_TABLES = frozenset({"job_run"})
"""Tables whose rows don't count as a change worth a new generation: every job run writes one,
so counting them would publish a generation on every sync (STO-008.b)."""
VOLATILE_COLUMNS: dict[str, frozenset[str]] = {
    "mail_connection": frozenset({"last_attempt_at", "last_success_at"}),
    "calendar_feed": frozenset({"last_fetch_at", "last_fetch_client"}),
    "bank_connection": frozenset({"last_fetch_at"}),
    "bank_link": frozenset({"last_fetch_at"}),
}
"""Columns that only say when something was last looked at; not a change either (STO-028)."""


def content_digest(database: Path, key: bytes, skip: frozenset[str] = VOLATILE_TABLES) -> str:
    """A sha256 over every row of every table but ``skip``, in a fixed order, without the
    :data:`VOLATILE_COLUMNS`.

    The SQLCipher copy's bytes differ on every copy (fresh page nonces), so this is how a sync
    tells whether the data changed since the last generation.
    """
    connection: Any = connect(database, key, read_only=True)
    digest = hashlib.sha256()
    try:
        tables = [
            str(r[0])
            for r in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                " ORDER BY name"
            )
        ]
        for table in tables:
            if table in skip:
                continue
            digest.update(f"\x00table:{table}\x00".encode())
            ignored = VOLATILE_COLUMNS.get(table, frozenset())
            columns = ", ".join(
                f'"{r[1]}"'
                for r in connection.execute(f'PRAGMA table_info("{table}")')
                if r[1] not in ignored
            )
            rows = connection.execute(f'SELECT {columns} FROM "{table}"')  # noqa: S608 - names from sqlite_master
            for line in sorted(repr(tuple(row)) for row in rows):
                digest.update(line.encode())
                digest.update(b"\x1e")
    finally:
        connection.close()
    return digest.hexdigest()
