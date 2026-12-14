"""Code and docs cite only requirement IDs that exist (ADR 0001).

``spec_trace`` checks the IDs in test tags. This rule checks every other citation: a requirement or
scenario ID in code, docs or a comment must be in a living spec or in an active change. IDs are
recognised by their prefix: one a spec uses, or one of the prefixes that are not used again.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from tools.spec_trace.specs import SpecIndex, SpecParseError, load_index

# Prefixes of capabilities autodo no longer has (docs/capabilities.md): never valid in a citation.
UNUSED_PREFIXES = frozenset({"BAK", "SAB", "SCO", "SEC"})
# The specs themselves, and release notes, which describe what a release did at the time.
EXCLUDES = ("openspec/", "CHANGELOG.md", "changelog.d/")

_CITATION = re.compile(
    r"(?<![\w-])(?P<req>(?P<prefix>[A-Z][A-Z0-9]{1,4})-\d{3})(?:\.(?P<letter>[a-z])(?![\w-]))?(?![\w-])"
)


@dataclass(frozen=True)
class KnownIds:
    requirements: frozenset[str]
    scenarios: frozenset[str]
    prefixes: frozenset[str]

    @classmethod
    def from_index(cls, index: SpecIndex) -> KnownIds:
        scenarios = [*index.living.values()]
        scenarios += [s for pending in index.pending.values() for s in pending.values()]
        requirements = frozenset(s.requirement_id for s in scenarios)
        prefixes = frozenset(r.split("-")[0] for r in requirements) | UNUSED_PREFIXES
        return cls(requirements, frozenset(s.id for s in scenarios), prefixes)


def load_known(root: Path) -> KnownIds | None:
    """The IDs of ``root``'s specs; ``None`` without specs, or when they don't parse."""
    if not (root / "openspec" / "specs").is_dir():
        return None
    try:
        return KnownIds.from_index(load_index(root))
    except SpecParseError:
        return None


def applies_to(rel: str) -> bool:
    return not any(rel.startswith(prefix) or rel == prefix for prefix in EXCLUDES)


def unknown_citations(text: str, known: KnownIds) -> list[tuple[int, str]]:
    """``(line, id)`` for each cited requirement or scenario ID that no spec has."""
    found: list[tuple[int, str]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for match in _CITATION.finditer(line):
            if match["prefix"] not in known.prefixes:
                continue
            req = match["req"]
            if req not in known.requirements:
                found.append((lineno, req))
            elif match["letter"] and match.group(0) not in known.scenarios:
                found.append((lineno, match.group(0)))
    return found
