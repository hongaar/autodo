"""Subjects: kind names and redaction labels (SBJ, ADR 0011). Deadlines: ``core/todos/deadlines``.

No behaviour depends on a subject kind's name. The only use of the name is the redaction label,
which is derived from it without branching (SBJ-009).
"""

from __future__ import annotations

import re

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
