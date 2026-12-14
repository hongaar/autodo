"""Trust: how much autodo does on its own (AUT-009), when it proposes more autonomy, and when it
steps down (AUT-006, AUT-007)."""

from __future__ import annotations

from autodo.assistant import RAISE_AFTER, TRUST_KEY, UNDO_COUNT, UNDO_WINDOW
from autodo.core.assistant.tools import Trust
from autodo.core.settings import Definition, Kind
from autodo.settings import Entry
from autodo.settings.backings import Stored

SETTINGS = [
    Entry(
        Definition(
            "trust.level",
            Kind.CHOICE,
            Trust.WHEN_SURE.value,
            "Trust",
            "How much I do on my own",
            "What I do without asking first. What cannot be undone I always ask about.",
            options=tuple(t.value for t in Trust),
        ),
        Stored(TRUST_KEY),
    ),
    Entry(
        Definition(
            "trust.raise_after",
            Kind.NUMBER,
            RAISE_AFTER.default,
            "Trust",
            "Propose more after this many kept actions",
            "How many actions you kept before I ask to do more on my own.",
            low=RAISE_AFTER.low,
            high=RAISE_AFTER.high,
            unit="actions",
        ),
        Stored(RAISE_AFTER.key),
    ),
    Entry(
        Definition(
            "trust.step_down_undos",
            Kind.NUMBER,
            UNDO_COUNT.default,
            "Trust",
            "Step down after this many undos",
            "How many put-backs make me ask first again.",
            low=UNDO_COUNT.low,
            high=UNDO_COUNT.high,
            unit="undos",
        ),
        Stored(UNDO_COUNT.key),
    ),
    Entry(
        Definition(
            "trust.step_down_window",
            Kind.NUMBER,
            UNDO_WINDOW.default,
            "Trust",
            "Among the last this many actions",
            "The undos above are counted among this many of my last actions.",
            low=UNDO_WINDOW.low,
            high=UNDO_WINDOW.high,
            unit="actions",
        ),
        Stored(UNDO_WINDOW.key),
    ),
]
