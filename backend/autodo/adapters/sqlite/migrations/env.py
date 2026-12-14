"""Alembic environment. Migrations run programmatically on a connection the store passes in."""

from __future__ import annotations

from alembic import context
from sqlalchemy.engine import Connection

from autodo.adapters.sqlite.tables import metadata

connection = context.config.attributes.get("connection")
if not isinstance(connection, Connection):  # pragma: no cover - only used programmatically
    raise RuntimeError("autodo migrations must be run through the SQLite store")

context.configure(connection=connection, target_metadata=metadata, render_as_batch=True)
with context.begin_transaction():
    context.run_migrations()
