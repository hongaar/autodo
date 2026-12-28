"""What a todo may hold and how todos are ordered (TDO-001, TDO-002, TDO-006, TDO-007)."""

from __future__ import annotations

import calendar
import re
from collections.abc import Callable, Iterable, Mapping
from datetime import date, timedelta
from typing import Any
from urllib.parse import urlsplit

from autodo.ports.todos import (
    DEFAULT_LEAD_DAYS,
    ActionKind,
    CardDetails,
    Repeat,
    RepeatUnit,
    StepAction,
    Todo,
    TodoState,
)

TODO_KIND = "todo"
TITLE_MAX = 200
NOTES_MAX = 4000
LEAD_MAX = 365
EVERY_MAX = 99
FOLLOWS_UP = "follows_up"
CREATE = "todo.create"
DONE = "todo.done"
NOT_WANTED, HANDLED, DUPLICATE, WRONG = "not_wanted", "handled", "duplicate", "wrong"
NOT_NEEDED = "not_needed"
DISMISS_REASONS: dict[str, str] = {
    NOT_WANTED: "Not something to do",
    NOT_NEEDED: "Not needed",
    HANDLED: "Already handled",
    DUPLICATE: "Duplicate",
    WRONG: "Wrong details",
}
"""Why a user may dismiss a todo (TDO-009)."""
NO_FAULT = frozenset({NOT_NEEDED, HANDLED, DUPLICATE})
"""Dismissals that are not the model's error: no example (TDO-009, MTR-025)."""


def stands(todo: Todo) -> bool:
    """Whether a todo stands as what its user wanted: not dismissed, or dismissed for a reason
    that is not the model's error (MTR-025)."""
    return todo.state is not TodoState.DISMISSED or todo.dismiss_reason in NO_FAULT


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


def check_lead(raw: str | int | None, due: date | None) -> int:
    """A lead time of 0 to 365 days; one set on a todo without a due date is refused (TDO-006)."""
    text = str(raw if raw is not None else "").strip()
    if not text:
        return DEFAULT_LEAD_DAYS
    try:
        days = int(text)
    except ValueError:
        raise TodoRejected("the lead time is not a whole number of days") from None
    if not 0 <= days <= LEAD_MAX:
        raise TodoRejected(f"the lead time is 0 to {LEAD_MAX} days")
    if due is None and days != DEFAULT_LEAD_DAYS:
        raise TodoRejected("a lead time needs a due date")
    return days


def check_repeat(unit: str | None, every: str | int | None, due: date | None) -> RepeatUnit | None:
    """``None`` for no recurrence; otherwise the unit, with ``every`` checked (TDO-007)."""
    text = (unit or "").strip()
    if not text:
        return None
    try:
        found = RepeatUnit(text)
    except ValueError:
        raise TodoRejected("the repeat is not days, weeks, months or years") from None
    if due is None:
        raise TodoRejected("a repeating todo needs a due date")
    check_every(every)
    return found


def check_every(raw: str | int | None) -> int:
    try:
        number = int(str(raw if raw is not None else "1").strip() or "1")
    except ValueError:
        raise TodoRejected("the repeat is not a whole number") from None
    if not 1 <= number <= EVERY_MAX:
        raise TodoRejected(f"a todo repeats every 1 to {EVERY_MAX} days, weeks, months or years")
    return number


def _add_months(start: date, months: int) -> date:
    year, month = divmod(start.month - 1 + months, 12)
    year += start.year
    day = min(start.day, calendar.monthrange(year, month + 1)[1])
    return date(year, month + 1, day)


def nth_due(repeat: Repeat, n: int) -> date:
    """The due date of the n-th todo of a series, the day of the month kept (TDO-007)."""
    step = repeat.every * n
    if repeat.unit is RepeatUnit.DAY:
        return repeat.start + timedelta(days=step)
    if repeat.unit is RepeatUnit.WEEK:
        return repeat.start + timedelta(weeks=step)
    if repeat.unit is RepeatUnit.MONTH:
        return _add_months(repeat.start, step)
    return _add_months(repeat.start, 12 * step)


def comes_up(todo: Todo) -> date | None:
    """The day a todo comes up: its due date minus its lead time (TDO-006)."""
    return None if todo.due is None else todo.due - timedelta(days=todo.lead_days)


def open_order(todos: Iterable[Todo]) -> list[Todo]:
    """Open todos by due date, undated ones last (TDO-002.a)."""
    found = [t for t in todos if t.state is TodoState.OPEN]
    return sorted(found, key=lambda t: (t.due is None, t.due or date.max, t.item_id))


def overdue(todo: Todo, today: date) -> bool:
    return todo.state is TodoState.OPEN and todo.due is not None and todo.due < today


def due_soon(todos: Iterable[Todo], today: date) -> list[Todo]:
    """Open todos whose lead time has started, or that are overdue, by date."""
    found: list[Todo] = []
    for todo in open_order(todos):
        up = comes_up(todo)
        if up is not None and up <= today:
            found.append(todo)
    return found


# ── card details (TDO-011, MTR-019) ─────────────────────────────────────────
WHY_MAX = 120
TEXT_MAX = 2000
STEPS_MAX = 5
COPY_MAX = 5
WORDS_MAX = 40
LINE_MAX = 200
ACTIONS_MAX = 2
"""At most this many actions on one step (TDO-013)."""
_PHONE = re.compile(r"\+?[\d\s()./-]+")
DETAIL_FIELDS = (
    "why",
    "explanation",
    "steps",
    "link",
    "link_label",
    "copy",
    "draft",
    "draft_to",
    "done_words",
    "open_words",
    "actions",
)
DETAILS_SCHEMA: dict[str, Any] = {
    "why": {"type": "string", "maxLength": WHY_MAX},
    "explanation": {"type": "string", "maxLength": TEXT_MAX},
    "steps": {
        "type": "array",
        "items": {"type": "string", "maxLength": LINE_MAX},
        "maxItems": STEPS_MAX,
    },
    "link": {"type": "string", "maxLength": LINE_MAX, "pattern": "^https?://[^\\s/]+"},
    "link_label": {"type": "string", "maxLength": WORDS_MAX},
    "copy": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "label": {"type": "string", "maxLength": WORDS_MAX},
                "value": {"type": "string", "maxLength": TEXT_MAX},
            },
            "required": ["label", "value"],
            "additionalProperties": False,
        },
        "maxItems": COPY_MAX,
    },
    "draft": {"type": "string", "maxLength": TEXT_MAX},
    "draft_to": {"type": "string", "maxLength": LINE_MAX},
    "done_words": {"type": "string", "maxLength": WORDS_MAX},
    "open_words": {"type": "string", "maxLength": WORDS_MAX},
    "actions": {
        "type": "array",
        "description": "What each step offers, a list per step. Only what the followed mail holds "
        "is kept.",
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": [k.value for k in ActionKind]},
                    "value": {"type": "string", "maxLength": TEXT_MAX},
                },
                "required": ["kind", "value"],
                "additionalProperties": False,
            },
            "maxItems": ACTIONS_MAX,
        },
        "maxItems": STEPS_MAX,
    },
}
"""The card details as properties of a JSON schema, for ``todo.create`` and the extraction."""
STEPS_SCHEMA: dict[str, Any] = {**DETAILS_SCHEMA["steps"], "minItems": 1}
"""1 to 5 steps that say how to get a todo done (MTR-019, TDO-012)."""
WRITTEN_ACTIONS_SCHEMA: dict[str, Any] = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "step": {"type": "integer"},
            "open": {"type": "integer"},
            "copy": {"type": "string"},
            "call": {"type": "string"},
            "write": {"type": "string"},
            "paper": {"type": "integer"},
        },
        "required": ["step"],
    },
}
"""What the steps offer, as a model answers it: links and attachments by number (MTR-046)."""
ACTION_INSTRUCTIONS = (
    "Where the mail gives what a step needs, add an entry to actions with the step's number and "
    "one of: open, the number of the link to open (the numbers stand in brackets in the text and "
    "in links); copy, a code, reference or other value to fill in, exactly as the mail writes it; "
    "call, a phone number from the mail; write, a mail address from the mail; paper, the number "
    "of the attachment to open. At most two per step. Never write a link's number or a web "
    "address you were not given in a step's words; name the site or the button instead. "
)
WRITTEN_DETAILS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "steps": STEPS_SCHEMA,
        "actions": WRITTEN_ACTIONS_SCHEMA,
        "done_words": DETAILS_SCHEMA["done_words"],
        "why": {"type": "string"},
        "copy": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"label": {"type": "string"}, "value": {"type": "string"}},
                "required": ["label", "value"],
            },
        },
    },
    "required": ["steps"],
}
"""The details of a todo a model writes: steps are required; the other details are checked one
by one and a wrong one is left out (MTR-019)."""


def _text(raw: object, name: str, limit: int) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise TodoRejected(f"{name} is not text")
    text = " ".join(raw.split()) if limit <= LINE_MAX else raw.strip()
    if len(text) > limit:
        raise TodoRejected(f"{name} has at most {limit} characters")
    return text or None


def check_link(raw: object) -> str | None:
    """A web address the person may open: ``http`` or ``https`` with a host (TDO-011.b)."""
    text = _text(raw, "the link", LINE_MAX)
    if text is None:
        return None
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise TodoRejected("the link is not a web address (http or https)")
    return text


def check_draft_to(raw: object) -> str | None:
    text = _text(raw, "the recipient", LINE_MAX)
    if text is None:
        return None
    name, at, host = text.partition("@")
    if not (name and at and "." in host) or any(c in text for c in " ,;<>?&"):
        raise TodoRejected("the recipient is not a mail address")
    return text


def _list(raw: object, name: str, limit: int) -> list[Any]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise TodoRejected(f"{name} is not a list")
    found: list[Any] = list(raw)  # pyright: ignore[reportUnknownArgumentType]
    if len(found) > limit:
        raise TodoRejected(f"{name} has at most {limit} entries")
    return found


def _steps(raw: object) -> tuple[str, ...]:
    steps = (_text(s, "a step", LINE_MAX) for s in _list(raw, "the steps", STEPS_MAX))
    return tuple(s for s in steps if s)


def _copy(raw: object) -> tuple[tuple[str, str], ...]:
    found: list[tuple[str, str]] = []
    for entry in _list(raw, "the details to copy", COPY_MAX):
        if not isinstance(entry, Mapping):
            raise TodoRejected("a detail to copy needs a label and a value")
        pair: Mapping[str, Any] = entry  # pyright: ignore[reportUnknownVariableType]
        label = _text(pair.get("label"), "a detail's label", WORDS_MAX)
        value = _text(pair.get("value"), "a detail's value", TEXT_MAX)
        if not label or not value:
            raise TodoRejected("a detail to copy needs a label and a value")
        found.append((label, value))
    return tuple(found)


def check_action(action: StepAction) -> None:
    """One action of a step (TDO-013): the value fits its kind."""
    value = action.value
    if not value.strip():
        raise TodoRejected("an action needs a value")
    if action.kind is ActionKind.OPEN:
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.netloc or len(value) > TEXT_MAX:
            raise TodoRejected("an action's link is not a web address (http or https)")
        return
    if len(value) > LINE_MAX:
        raise TodoRejected(f"an action's value has at most {LINE_MAX} characters")
    if action.kind is ActionKind.CALL:
        digits = sum(c.isdigit() for c in value)
        if not _PHONE.fullmatch(value) or not 3 <= digits <= 15:
            raise TodoRejected("an action's value is not a phone number")
    elif action.kind is ActionKind.WRITE:
        check_draft_to(value)
    elif action.kind is ActionKind.PAPER and not value.isdecimal():
        raise TodoRejected("an action's paper is not an attachment")


def _actions(raw: object) -> tuple[tuple[StepAction, ...], ...]:
    found: list[tuple[StepAction, ...]] = []
    for step in _list(raw, "the actions", STEPS_MAX):
        actions: list[StepAction] = []
        for entry in _list(step, "a step's actions", ACTIONS_MAX):
            try:
                action = StepAction(ActionKind(entry["kind"]), entry["value"])
                check_action(action)
            except (KeyError, TypeError, ValueError, AttributeError):
                raise TodoRejected("an action needs a kind and a value") from None
            actions.append(action)
        found.append(tuple(actions))
    return tuple(found) if any(found) else ()


def _texts(name: str, limit: int) -> Callable[[object], str | None]:
    return lambda raw: _text(raw, name, limit)


_CHECKS: dict[str, Callable[[object], Any]] = {
    "why": _texts("the why line", WHY_MAX),
    "explanation": _texts("the explanation", TEXT_MAX),
    "steps": _steps,
    "link": check_link,
    "link_label": _texts("the link's label", WORDS_MAX),
    "copy": _copy,
    "draft": _texts("the draft", TEXT_MAX),
    "draft_to": check_draft_to,
    "done_words": _texts("the done words", WORDS_MAX),
    "open_words": _texts("the open words", WORDS_MAX),
    "actions": _actions,
}


def check_details(raw: Mapping[str, Any]) -> CardDetails:
    """Card details checked field by field; the first wrong one is refused by name (TDO-011)."""
    found = {name: _CHECKS[name](raw.get(name)) for name in DETAIL_FIELDS}
    return CardDetails(**found)


def clean_details(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Only the card details that pass their check; the others are left out (MTR-019.b)."""
    kept: dict[str, Any] = {}
    for name in DETAIL_FIELDS:
        if raw.get(name) is None:
            continue
        try:
            _CHECKS[name](raw[name])
        except TodoRejected:
            continue
        kept[name] = raw[name]
    return kept
