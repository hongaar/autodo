"""What a todo may hold and how todos are ordered (TDO-001, TDO-002, BRF-004)."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta

from autodo.ports.todos import Todo, TodoState

TODO_KIND = "todo"
TITLE_MAX = 200
NOTES_MAX = 4000
DUE_SOON = timedelta(days=7)
"""Open todos due within this window are on the briefing (BRF-004.b)."""
FOLLOWS_UP = "follows_up"
CREATE = "todo.create"


class TodoRejected(Exception):
    """A todo that breaks TDO-001. The message names the field and is user-facing."""


def check_title(raw: str) -> str:
    title = " ".join(raw.split())
    if not title:
        raise TodoRejected("a todo needs a title")
    if len(title) > TITLE_MAX:
        raise TodoRejected(f"a title has at most {TITLE_MAX} characters")
    return title


def check_notes(raw: str) -> str | None:
    notes = raw.strip()
    if len(notes) > NOTES_MAX:
        raise TodoRejected(f"notes have at most {NOTES_MAX} characters")
    return notes or None


def parse_due(raw: str | None) -> date | None:
    text = (raw or "").strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise TodoRejected("the due date is not a date (use YYYY-MM-DD)") from None


def open_order(todos: Iterable[Todo]) -> list[Todo]:
    """Open todos by due date, undated ones last (TDO-002.a)."""
    found = [t for t in todos if t.state is TodoState.OPEN]
    return sorted(found, key=lambda t: (t.due is None, t.due or date.max, t.item_id))


def overdue(todo: Todo, today: date) -> bool:
    return todo.state is TodoState.OPEN and todo.due is not None and todo.due < today


def due_soon(todos: Iterable[Todo], today: date) -> list[Todo]:
    """Open todos due within 7 days or overdue, by date (BRF-004.b)."""
    return [t for t in open_order(todos) if t.due is not None and t.due <= today + DUE_SOON]
