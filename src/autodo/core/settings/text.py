"""The settings as one text: written (SET-007) and checked line by line (SET-008).

``key = value`` lines with ``#`` comments. A ``#`` only starts a comment at the start of a line;
inside a value it is part of it. A line that is left out keeps its value.
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from autodo.core.settings import Code, Definition, Refused, Value, parse, show

HEADER = (
    "# autodo settings. One setting on a line: key = value",
    "# A line you leave out keeps the value it has.",
    "# The areas.<area> keys follow the area's name, so they change when an area is renamed.",
)
"""The app shows these lines, and the group comments, in the page's language: it finds them by
their English words (``commentsIn`` in ``frontend/src/screens/settings/model.ts``)."""

LINE = re.compile(r"^([^=\s]+)\s*=\s*(.*)$")


class TextCode:
    UNREADABLE = "unreadable"
    UNKNOWN_KEY = "unknown_key"
    DUPLICATE = "duplicate"


@dataclass(frozen=True)
class Entry:
    """A setting as the text sees it: its definition, its value, and a choice's options."""

    definition: Definition
    value: Value
    options: tuple[str, ...] | None = None


@dataclass(frozen=True)
class Problem:
    """A wrong line: its number, a code, and what the frontend needs to say why."""

    line: int
    code: str
    key: str | None = None
    suggestion: str | None = None
    """The nearest key, for ``unknown_key``."""
    other: int | None = None
    """The line a ``duplicate`` repeats."""
    low: int | str | None = None
    high: int | str | None = None
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class Checked:
    problems: list[Problem]
    changes: dict[str, Value]
    """The keys whose value the text changes, with their new value."""


def write(entries: Sequence[Entry]) -> str:
    """The text: the header, then per group a ``# <group>`` comment and its lines."""
    lines: list[str] = list(HEADER)
    group: str | None = None
    for entry in entries:
        if entry.definition.group != group:
            group = entry.definition.group
            lines += ["", f"# {group}"]
        value = show(entry.definition, entry.value)
        lines.append(f"{entry.definition.key} = {value}".rstrip())
    return "\n".join(lines) + "\n"


def nearest(key: str, keys: Sequence[str]) -> str | None:
    found = difflib.get_close_matches(key, keys, n=1, cutoff=0.75)
    return found[0] if found else None


def check(text: str, entries: Mapping[str, Entry]) -> Checked:
    """Every wrong line in line order, and the changes the text makes when none is wrong."""
    problems: list[Problem] = []
    changes: dict[str, Value] = {}
    seen: dict[str, int] = {}
    for number, raw in enumerate(text.split("\n"), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = LINE.match(line)
        if match is None:
            problems.append(Problem(number, TextCode.UNREADABLE))
            continue
        key, value = match.group(1), match.group(2)
        entry = entries.get(key)
        if entry is None:
            suggestion = nearest(key, list(entries))
            problems.append(Problem(number, TextCode.UNKNOWN_KEY, key, suggestion))
            continue
        if key in seen:
            problems.append(Problem(number, TextCode.DUPLICATE, key, other=seen[key]))
            continue
        seen[key] = number
        try:
            new = parse(entry.definition, value, entry.options)
        except Refused as refused:
            problems.append(
                Problem(
                    number,
                    refused.code.value,
                    key,
                    low=refused.low,
                    high=refused.high,
                    options=refused.options,
                )
            )
            continue
        if new != entry.value:
            changes[key] = new
    return Checked(problems, {} if problems else changes)


__all__ = ["HEADER", "Checked", "Code", "Entry", "Problem", "TextCode", "check", "nearest", "write"]
