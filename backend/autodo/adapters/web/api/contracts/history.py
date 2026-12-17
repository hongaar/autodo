"""What happened to an item (ACT-015 to ACT-018): its steps, newest first, at the end of a sheet."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model


class Step(Model):
    """One step of an item's story. The frontend writes the sentence from ``code`` and ``facts``."""

    id: str
    at: datetime
    who: str
    """``autodo``, or the name of the user who did it."""
    code: str
    """``came``, ``from``, ``triaged``, ``made``, ``action`` or the audit code of a user's press."""
    facts: dict[str, str]
    """What the sentence names: for ``action`` the kind's name code as ``name``."""
    reason: str
    """autodo's reason, in its own words."""
    learned: int
    """How many of a user's corrections taught autodo this step; 0 when none (ACT-016)."""
    how: Literal["own", "asked"] | None
    undo: Literal["can", "done", "never"]
    """``can``: Put it back; ``done``: put back, with an undo; ``never``: nothing to put back."""
    action: int | None
    """The action Put it back and its undo act on."""


class History(Model):
    steps: list[Step]


ENDPOINTS = [
    Endpoint("history.get", "GET", "/items/{item}/history", History),
    Endpoint("history.put_back", "POST", "/items/{item}/history/{action}/put-back", Done),
    Endpoint("history.undo", "POST", "/items/{item}/history/{action}/undo", Done),
]
