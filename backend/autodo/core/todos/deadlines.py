"""Deadlines derived from dated keyed facts (tasks/deadlines, TSK-001, TSK-004; design D2).

A deadline is not stored: it is read from every current fact whose well-known key has a deadline
rule. Nothing here looks at a subject kind's or a scope's name (P11, TSK-001.b).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from autodo.core.assistant.keys import FactKey, ValueType


class DeadlineState(StrEnum):
    OVERDUE = "overdue"
    UPCOMING = "upcoming"
    LATER = "later"


@dataclass(frozen=True, slots=True)
class KeyedValue:
    """A current fact with a well-known key, as the deadlines see it."""

    fact_id: int
    subject_id: int | None
    anchor: str
    """The subject's name; for a fact on a scope, its source item's title or the scope's."""
    scope_id: int
    key: str
    value: str
    sensitive: bool = False
    source_item: int | None = None


@dataclass(frozen=True, slots=True)
class Deadline:
    fact_id: int
    subject_id: int | None
    subject_name: str
    """The anchor's name (see :class:`KeyedValue`)."""
    scope_id: int
    key: str
    label: str
    due: date
    lead_days: int
    state: DeadlineState
    sensitive: bool = False
    source_item: int | None = None

    @property
    def overdue(self) -> bool:
        return self.state is DeadlineState.OVERDUE

    @property
    def up(self) -> bool:
        """Upcoming or overdue: its lead time has started (TSK-003)."""
        return self.state is not DeadlineState.LATER

    @property
    def title(self) -> str:
        """``<label>: <name>``; never the fact's value (TSK-004)."""
        return f"{self.label}: {self.subject_name}"[:200]


def state_of(due: date, lead_days: int, today: date) -> DeadlineState:
    if due < today:
        return DeadlineState.OVERDUE
    if due - timedelta(days=lead_days) <= today:
        return DeadlineState.UPCOMING
    return DeadlineState.LATER


def derive(
    values: Iterable[KeyedValue], keys: Mapping[str, FactKey], today: date, language: str = "en"
) -> list[Deadline]:
    """Every keyed date with a deadline rule, by date (TSK-001), labelled in ``language``."""
    found: list[Deadline] = []
    for v in values:
        key = keys.get(v.key)
        if key is None or key.lead_days is None or key.value_type is not ValueType.DATE:
            continue
        try:
            due = date.fromisoformat(v.value)
        except ValueError:
            continue
        found.append(
            Deadline(
                v.fact_id,
                v.subject_id,
                v.anchor,
                v.scope_id,
                v.key,
                key.named(language),
                due,
                key.lead_days,
                state_of(due, key.lead_days, today),
                v.sensitive,
                v.source_item,
            )
        )
    return sorted(found, key=lambda d: (d.due, d.subject_name, d.fact_id))
