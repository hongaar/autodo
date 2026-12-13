"""Helpers for the scopes and memory tests. Synthetic scopes and texts only."""

from __future__ import annotations

from typing import Any

from autodo.adapters.sqlite.store import SqliteSession
from autodo.ports.scopes import Outcome
from autodo.ports.store import AuditEvent
from autodo.scopes import ScopeService
from tests.fixtures.llm import Rig


def svc(rig: Rig) -> ScopeService:
    return rig.instance.scopes


def events(rig: Rig) -> list[AuditEvent]:
    with rig.instance.store.session() as session:
        return session.list_events(0, 500)


def line(event: AuditEvent) -> str:
    """An audit entry as a test reads it: its code and facts, e.g. ``area.created area=Garden``."""
    return " ".join([event.code, *(f"{k}={v}" for k, v in sorted(event.facts.items()))])


def summaries(rig: Rig) -> list[str]:
    return [line(e) for e in events(rig)]


def episode(
    rig: Rig, scope_id: int, what: str = "moved an item", outcome: Outcome = Outcome.CORRECTED
) -> int:
    with rig.instance.store.session() as session:
        return _add_episode(session, rig, scope_id, what, outcome)


def _add_episode(
    session: SqliteSession, rig: Rig, scope_id: int, what: str, outcome: Outcome
) -> int:
    return session.add_episode(
        scope_id, None, what, "alex corrected it", outcome, rig.instance.attribution("user:alex")
    )


def assigned(scope_id: int, confidence: float = 0.9) -> dict[str, Any]:
    return {"scope_id": scope_id, "confidence": confidence}
