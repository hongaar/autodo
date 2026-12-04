"""Subjects: kind names, redaction labels and deadlines (SBJ, BRF-004, ADR 0011).

No behaviour depends on a subject kind's name. The only use of the name is the redaction label,
which is derived from it without branching (SBJ-009).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

from autodo.core.assistant.keys import FactKey

LABEL = re.compile(r"^[A-Z][A-Z0-9]{0,23}$")
FALLBACK_LABEL = "SUBJECT"
MAX_NAME, MAX_KIND = 200, 40


class SubjectRejected(Exception):
    """A subject or kind that breaks SBJ-001. The message is user-facing."""


def check_name(name: str) -> str:
    name = " ".join(name.split())
    if not name or len(name) > MAX_NAME:
        raise SubjectRejected(f"a subject needs a name of 1 to {MAX_NAME} characters")
    return name


def check_kind(name: str) -> str:
    name = " ".join(name.split())
    if not name or len(name) > MAX_KIND:
        raise SubjectRejected(f"a subject kind needs a name of 1 to {MAX_KIND} characters")
    return name


def label_for(kind: str) -> str:
    """The redaction label of a kind: uppercase letters and digits only, else ``SUBJECT``."""
    label = re.sub(r"[^A-Z0-9]", "", kind.upper())
    return label if LABEL.match(label) else FALLBACK_LABEL


@dataclass(frozen=True, slots=True)
class KeyedValue:
    """A current fact with a well-known key, as the deadline list sees it."""

    fact_id: int
    subject_id: int | None
    subject_name: str
    scope_id: int
    key: str
    value: str


@dataclass(frozen=True, slots=True)
class Deadline:
    fact_id: int
    subject_id: int | None
    subject_name: str
    scope_id: int
    key: str
    due: date
    overdue: bool


def deadlines(
    values: Iterable[KeyedValue], keys: dict[str, FactKey], today: date
) -> list[Deadline]:
    """Dates whose lead time has started, by date; past dates are overdue (BRF-004)."""
    found: list[Deadline] = []
    for v in values:
        key = keys.get(v.key)
        if key is None or key.lead_days is None:
            continue
        try:
            due = date.fromisoformat(v.value)
        except ValueError:
            continue
        if due - timedelta(days=key.lead_days) <= today:
            found.append(
                Deadline(
                    v.fact_id, v.subject_id, v.subject_name, v.scope_id, v.key, due, due < today
                )
            )
    return sorted(found, key=lambda d: (d.due, d.subject_name, d.fact_id))
