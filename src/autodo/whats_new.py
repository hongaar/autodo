"""What's new after an upgrade, from the changelog bundled in the image (spec REL-008).

The image ships ``CHANGELOG.md`` at ``/usr/share/doc/autodo/``; ``AUTODO_CHANGELOG`` points
elsewhere, and a source checkout falls back to the repository's own file. Nothing is fetched.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from autodo.core.release import UNRELEASED, Section, Version, newer_than, parse_or_none, sections

CHANGELOG_ENV = "AUTODO_CHANGELOG"
IMAGE_CHANGELOG = Path("/usr/share/doc/autodo/CHANGELOG.md")
SOURCE_CHANGELOG = Path(__file__).resolve().parents[2] / "CHANGELOG.md"


def bundled_changelog() -> str:
    configured = os.environ.get(CHANGELOG_ENV)
    candidates = [Path(configured)] if configured else [IMAGE_CHANGELOG, SOURCE_CHANGELOG]
    for path in candidates:
        if path.is_file():
            return path.read_text(encoding="utf-8")
    return ""


@dataclass(frozen=True)
class Group:
    title: str
    entries: list[str] = field(default_factory=list[str])


@dataclass(frozen=True)
class Release:
    version: str
    heading: str
    groups: list[Group]


def _release(section: Section) -> Release:
    groups: list[Group] = []
    for line in section.body.splitlines():
        line = line.strip()
        if line.startswith("### "):
            groups.append(Group(line[4:].strip()))
        elif line:
            if not groups:
                groups.append(Group(""))
            groups[-1].entries.append(line.removeprefix("- ").strip())
    return Release(str(section.version), section.heading.removeprefix("## ").strip(), groups)


def releases(changelog: str) -> list[Release]:
    """Every release in the changelog, newest first (REL-008.d)."""
    return [_release(s) for s in sections(changelog)]


def unseen(changelog: str, seen: str | None, running: str) -> list[Release]:
    """The releases newer than ``seen``, up to ``running`` (REL-008.a, REL-008.c)."""
    current = parse_or_none(running)
    if current is None:
        return []
    last = parse_or_none(seen) or Version.parse(UNRELEASED)
    if not last < current:
        return []
    return [_release(s) for s in newer_than(changelog, last, current)]
