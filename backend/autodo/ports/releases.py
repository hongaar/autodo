"""Where the release check learns the newest release on each channel (spec REL-018, REL-019)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Listed:
    """The newest release a channel lists: its version text and changelog URL, as published."""

    version: str
    changelog: str


class FeedFailed(Exception):
    """A check that got no usable answer. The message is user-facing and names the reason."""


class ReleaseFeed(Protocol):
    host: str
    """The one host the feed declares (REL-017, constitution P1)."""

    def latest(self) -> dict[str, Listed]:
        """The newest release per channel (``stable``, ``next``). A channel may be missing."""
        ...
