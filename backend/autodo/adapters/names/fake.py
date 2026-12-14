"""A name finder for tests: finds the names it was given, or fails on purpose (RED-010)."""

from __future__ import annotations

from dataclasses import dataclass, field

from autodo.ports.names import Found, Kind, NameFinderFailed


@dataclass
class FakeNameFinder:
    """Finds each of ``known`` where it appears; with ``fail`` set it cannot run."""

    known: dict[str, Kind] = field(default_factory=dict[str, Kind])
    fail: bool = False
    calls: int = 0

    def find(self, texts: list[str]) -> list[Found]:
        self.calls += 1
        if self.fail:
            raise NameFinderFailed("the fake name finder was told to fail")
        found = [
            Found(kind, text) for text, kind in self.known.items() if any(text in t for t in texts)
        ]
        return sorted(found, key=lambda f: -len(f.text))
