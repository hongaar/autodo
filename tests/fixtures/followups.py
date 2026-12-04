"""Reading what a correction left behind: episodes, model feedback and audit events.

Synthetic data only (constitution P2).
"""

from __future__ import annotations

from datetime import UTC, datetime

from autodo.instance import Instance
from autodo.ports.scopes import Episode
from autodo.ports.store import AuditEvent
from tests.fixtures.synthetic.pdf import pdf


def at(day: str) -> datetime:
    """09:00 UTC on ``day`` (``YYYY-MM-DD``)."""
    return datetime.fromisoformat(day).replace(hour=9, tzinfo=UTC)


def episodes(instance: Instance, scope_id: int) -> list[Episode]:
    with instance.store.session() as session:
        return session.episodes([scope_id], 0, 100)


def feedback(instance: Instance, call_id: str) -> list[tuple[str, str]]:
    with instance.store.session() as session:
        rows = session.c.exec_driver_sql(
            "SELECT user_name, outcome FROM model_feedback WHERE call_id = ?", (call_id,)
        ).all()
    return [(str(r[0]), str(r[1])) for r in rows]


def events(instance: Instance, kind: str) -> list[AuditEvent]:
    with instance.store.session() as session:
        return [e for e in session.list_events(0, 1000) if e.kind == kind]


def invoice_pdf() -> bytes:
    """A synthetic invoice of Example Plumbing for EUR 123.45 (ARC-001.a)."""
    return pdf(
        "Example Plumbing",
        "Invoice 2027-001",
        "Date: 20 January 2027",
        "Repair of the kitchen tap",
        "Total: EUR 123.45",
    )
