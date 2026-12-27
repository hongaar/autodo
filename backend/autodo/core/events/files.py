"""Events from the calendar file of a mail, beside those a model reads in its words (MTR-061).

Core: how an answer completes a file's events, and the words of their note. Reading the file itself
is an adapter's work.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from autodo.core.events.extract import Found
from autodo.core.events.rules import LABEL_MAX, NOTE_MAX, related

_WORDS: dict[str, dict[str, str]] = {
    "en": {
        "by": "Invited by {who}.",
        "DAILY": "Repeats every day.",
        "WEEKLY": "Repeats every week.",
        "MONTHLY": "Repeats every month.",
        "YEARLY": "Repeats every year.",
        "OTHER": "Repeats.",
    },
    "nl": {
        "by": "Uitgenodigd door {who}.",
        "DAILY": "Herhaalt zich elke dag.",
        "WEEKLY": "Herhaalt zich elke week.",
        "MONTHLY": "Herhaalt zich elke maand.",
        "YEARLY": "Herhaalt zich elk jaar.",
        "OTHER": "Herhaalt zich.",
    },
}


def calendar_note(organiser: str | None, repeats: str | None, language: str) -> str | None:
    """What the note of a file's event says: that it repeats, and who invites."""
    words = _WORDS.get(language, _WORDS["en"])
    said = [words[repeats]] if repeats else []
    if organiser:
        who = " ".join(organiser.split())
        who = who if len(who) <= LABEL_MAX * 2 else who[: LABEL_MAX * 2 - 1].rstrip() + "…"
        said.append(words["by"].format(who=who))
    return " ".join(said) or None


def _same(file: Found, told: Found) -> bool:
    return file.day == told.day or related(file.title, told.title)


def _completed(file: Found, told: Found) -> Found:
    """A file's event with what only the mail's words hold; its own title and times stay."""
    own, more = dict(file.at_hand or {}), dict(told.at_hand or {})
    notes = [n for n in (own.get("note"), more.get("note")) if n]
    if notes:
        joined = " ".join(notes)
        own["note"] = joined if len(joined) <= NOTE_MAX else notes[0]
    if "link" not in own and "link" in more:
        own |= {k: more[k] for k in ("link", "link_label") if k in more}
    if "copy" in more:
        own["copy"] = more["copy"]
    return replace(file, place=file.place or told.place, todo=told.todo, at_hand=own)


def combined(files: Sequence[Found], told: Sequence[Found]) -> list[Found]:
    """The events of a mail: its calendar file's, each completed by the event of the answer that
    is the same, and the answer's events the file does not hold (MTR-061)."""
    left = list(told)
    found: list[Found] = []
    for file in files:
        same = [t for t in left if _same(file, t)]
        same.sort(key=lambda t: (not related(file.title, t.title), t.day != file.day))
        if same:
            left.remove(same[0])
            found.append(_completed(file, same[0]))
        else:
            found.append(file)
    return found + [t for t in left if not any(_same(f, t) for f in files)]
