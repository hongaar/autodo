"""Finding names, addresses, email addresses and amounts in text, on this computer (RED-009)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

Kind = Literal["name", "address", "email", "amount"]
TIMEOUT_S = 30.0
"""Longer than this for one call counts as failing (RED-010)."""


class NameFinderFailed(Exception):
    """The name finder could not run: it did not load, raised an error or took too long."""


@dataclass(frozen=True, slots=True)
class Found:
    kind: Kind
    text: str


class NameFinder(Protocol):
    def find(self, texts: list[str]) -> list[Found]:
        """Everything to hide in ``texts``, longest first. Makes no network request.

        Raises :class:`NameFinderFailed` when it cannot run.
        """
        ...
