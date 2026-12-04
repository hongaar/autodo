"""Index requirement and scenario IDs from OpenSpec Markdown (spec SPT-001)."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

PREFIX = r"[A-Z][A-Z0-9]{1,4}"
REQUIREMENT_ID_RE = re.compile(rf"^(?P<id>{PREFIX}-\d{{3}})\s+\S")
SCENARIO_ID_RE = re.compile(rf"^(?P<id>(?P<req>{PREFIX}-\d{{3}})\.[a-z])\s+\S")
SCENARIO_ID_FULL_RE = re.compile(rf"^{PREFIX}-\d{{3}}\.[a-z]$")

_REQUIREMENT_HEADER = re.compile(r"^###\s+Requirement:\s*(?P<rest>.*?)\s*$")
_SCENARIO_HEADER = re.compile(r"^####\s+Scenario:\s*(?P<rest>.*?)\s*$")
_SECTION_HEADER = re.compile(r"^##\s+(?P<name>.+?)\s*$")
_ANY_HEADER = re.compile(r"^#{1,4}\s")
_DELTA_SECTIONS = {
    "ADDED Requirements": "ADDED",
    "MODIFIED Requirements": "MODIFIED",
    "REMOVED Requirements": "REMOVED",
    "RENAMED Requirements": "RENAMED",
}

LIVING = "living"


def normalise(text: str) -> str:
    """Collapse all whitespace runs so formatting-only edits don't change hashes (SPT-006.f)."""
    return " ".join(text.split())


def short_hash(text: str) -> str:
    return hashlib.sha256(normalise(text).encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Scenario:
    id: str
    requirement_id: str
    path: str
    line: int
    text_hash: str
    origin: str  # "living" or the change name
    section: str | None  # ADDED / MODIFIED / REMOVED for deltas, None for living specs

    @property
    def location(self) -> str:
        return f"{self.path}:{self.line}"


@dataclass
class SpecIndex:
    living: dict[str, Scenario] = field(default_factory=lambda: {})
    # change name -> scenario id -> scenario (ADDED and MODIFIED only)
    pending: dict[str, dict[str, Scenario]] = field(default_factory=lambda: {})
    # change name -> requirement ids it removes (REMOVED Requirements)
    removed: dict[str, set[str]] = field(default_factory=lambda: {})

    def pending_ids(self) -> set[str]:
        return {sid for scenarios in self.pending.values() for sid in scenarios}

    def removed_ids(self) -> set[str]:
        """Requirements an active change removes: their living scenarios need no test now."""
        return {rid for ids in self.removed.values() for rid in ids}

    def known_ids(self) -> set[str]:
        return set(self.living) | self.pending_ids()


class SpecParseError(Exception):
    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("\n".join(errors))


def _parse_file(path: Path, rel: str, origin: str, errors: list[str]) -> list[Scenario]:
    lines = path.read_text(encoding="utf-8").splitlines()
    scenarios: list[Scenario] = []
    current_req: str | None = None
    section: str | None = None
    is_delta = origin != LIVING

    for index, line in enumerate(lines):
        lineno = index + 1
        if section_match := _SECTION_HEADER.match(line):
            section = _DELTA_SECTIONS.get(section_match["name"]) if is_delta else None
            current_req = None
            continue
        if section == "RENAMED":
            continue
        if req_match := _REQUIREMENT_HEADER.match(line):
            id_match = REQUIREMENT_ID_RE.match(req_match["rest"])
            if id_match is None:
                errors.append(
                    f"{rel}:{lineno}: requirement header has no ID ('<PREFIX>-<NNN> name')"
                )
                current_req = None
            else:
                current_req = id_match["id"]
            continue
        if scn_match := _SCENARIO_HEADER.match(line):
            id_match = SCENARIO_ID_RE.match(scn_match["rest"])
            if id_match is None:
                errors.append(
                    f"{rel}:{lineno}: scenario header has no ID ('<PREFIX>-<NNN>.<x> name')"
                )
                continue
            if current_req is None:
                errors.append(f"{rel}:{lineno}: scenario {id_match['id']} is outside a requirement")
                continue
            if id_match["req"] != current_req:
                errors.append(
                    f"{rel}:{lineno}: scenario {id_match['id']} is under requirement {current_req}"
                )
                continue
            end = index + 1
            while end < len(lines) and not _ANY_HEADER.match(lines[end]):
                end += 1
            text = "\n".join(lines[index:end])
            scenarios.append(
                Scenario(
                    id=id_match["id"],
                    requirement_id=current_req,
                    path=rel,
                    line=lineno,
                    text_hash=short_hash(text),
                    origin=origin,
                    section=section,
                )
            )
    return scenarios


def _collect(files: list[tuple[Path, str]], origin: str, errors: list[str]) -> dict[str, Scenario]:
    found: dict[str, list[Scenario]] = {}
    for path, rel in files:
        for scenario in _parse_file(path, rel, origin, errors):
            found.setdefault(scenario.id, []).append(scenario)
    result: dict[str, Scenario] = {}
    for sid, occurrences in sorted(found.items()):
        if len(occurrences) > 1:
            where = ", ".join(s.location for s in occurrences)
            errors.append(f"duplicate scenario ID {sid} ({origin}): {where}")
        result[sid] = occurrences[0]
    return result


def _removed_requirements(files: list[tuple[Path, str]]) -> set[str]:
    """The requirement ids under ``## REMOVED Requirements`` in a change's deltas."""
    found: set[str] = set()
    for path, _rel in files:
        section: str | None = None
        for line in path.read_text(encoding="utf-8").splitlines():
            if section_match := _SECTION_HEADER.match(line):
                section = _DELTA_SECTIONS.get(section_match["name"])
                continue
            req_match = _REQUIREMENT_HEADER.match(line) if section == "REMOVED" else None
            id_match = REQUIREMENT_ID_RE.match(req_match["rest"]) if req_match else None
            if id_match:
                found.add(id_match["id"])
    return found


def _spec_files(base: Path, root: Path) -> list[tuple[Path, str]]:
    if not base.is_dir():
        return []
    return [(p, p.relative_to(root).as_posix()) for p in sorted(base.rglob("spec.md"))]


def load_index(root: Path) -> SpecIndex:
    """Parse living specs and active change deltas under ``root/openspec``."""
    errors: list[str] = []
    openspec = root / "openspec"
    index = SpecIndex()
    index.living = _collect(_spec_files(openspec / "specs", root), LIVING, errors)

    changes_dir = openspec / "changes"
    if changes_dir.is_dir():
        for change in sorted(p for p in changes_dir.iterdir() if p.is_dir()):
            if change.name == "archive":
                continue
            files = _spec_files(change / "specs", root)
            scenarios = _collect(files, change.name, errors)
            index.removed[change.name] = _removed_requirements(files)
            index.pending[change.name] = {
                sid: s for sid, s in scenarios.items() if s.section in {"ADDED", "MODIFIED"}
            }

    if errors:
        raise SpecParseError(errors)
    return index
