"""The buttons that fit what a todo autodo made by rule asks (TDO-016, TDO-017).

A todo that asks for a choice has two answers: one finishes it, the other turns it into the thing
to do. A todo with one thing to do has its own open and done words. The kind comes from where the
todo came from, so nothing is stored until a person answers. The texts are in
:mod:`autodo.core.reasons`.
"""

from __future__ import annotations

from dataclasses import dataclass

from autodo.core import reasons as rs
from autodo.core.archive.fields import CONTRACT_END
from autodo.core.identity import paper_of
from autodo.core.subscriptions import CANCEL_BY, DEVICE_PAID_OFF, FIXED_UNTIL, RENEWS_ON
from autodo.core.todos.rules import TITLE_MAX

FROM_SUBSCRIPTIONS = "subscriptions"
FROM_DEADLINE = "deadline"
FROM_BANK = "bank"
"""The sources of the todos autodo makes by rule (TDO-001)."""
KEEP, TURN = "keep", "turn"
"""The answers to a choice: it stays as it is, or there is something to do."""
CANCEL, SWITCH = "cancel", "switch"
COMPARE, RENEW_ID, RENEW_BANK = "compare", "renew_id", "renew_bank"
CHOICES: dict[str, str] = {
    CANCEL_BY: CANCEL,
    RENEWS_ON: CANCEL,
    CONTRACT_END: CANCEL,
    DEVICE_PAID_OFF: SWITCH,
}
"""What turning the choice about a deadline leaves to do, by its fact's key."""


@dataclass(frozen=True, slots=True)
class Words:
    """The words of the button that opens a todo and of the one that says it is done."""

    open: str
    done: str


@dataclass(frozen=True, slots=True)
class Turned:
    """The todo a choice becomes."""

    title: str
    words: Words


def choice(source: str, key: str | None) -> str | None:
    """What a todo's choice is about; ``None`` when it asks for none."""
    if source == FROM_SUBSCRIPTIONS:
        return CANCEL
    return CHOICES.get(key or "") if source == FROM_DEADLINE else None


def one_thing(source: str, key: str | None) -> str | None:
    """Which kind of one thing to do a todo is, when that kind has its own words."""
    if source == FROM_BANK:
        return RENEW_BANK
    if source != FROM_DEADLINE or key is None:
        return None
    if key == FIXED_UNTIL:
        return COMPARE
    paper = paper_of(key)
    return RENEW_ID if paper is not None and paper[1] == "expiry" else None


def words(kind: str, language: str) -> Words:
    return Words(rs.reason(f"todo.{kind}.open", language), rs.reason(f"todo.{kind}.done", language))


def answers(kind: str, language: str) -> tuple[tuple[str, str], ...]:
    return tuple((a, rs.reason(f"todo.{kind}.{a}", language)) for a in (KEEP, TURN))


def turned(kind: str, name: str, language: str) -> Turned:
    title = rs.reason(f"todo.{kind}.title", language, name=name)[:TITLE_MAX]
    return Turned(title, words(kind, language))


def cancels(answer: str) -> bool:
    """Whether a fixed answer to a price rise says the person cancels (SUB-017)."""
    return any(answer == texts["todo.cancel.turn"] for texts in rs.REASONS.values())
