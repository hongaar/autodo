"""Versions, channels and the changelog (spec REL-002, REL-005.c, REL-008). Pure: no I/O.

A release version is SemVer ``X.Y.Z`` (channel ``stable``) or ``X.Y.Z-rc.N`` with ``N >= 1``
(channel ``next``). ``0.0.0`` means "not released". The changelog is Markdown with one
``## <version>`` section per release, newest first.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import total_ordering

STABLE = "stable"
NEXT = "next"
UNRELEASED = "0.0.0"
EXPECTED_FORMS = "X.Y.Z (stable) or X.Y.Z-rc.N with N >= 1 (next)"

_VERSION = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-rc\.([1-9]\d*))?$")
_SECTION = re.compile(r"^## (\S+)(?:\s.*)?$", re.MULTILINE)


class InvalidVersionError(ValueError):
    def __init__(self, text: str) -> None:
        super().__init__(f"{text!r} is not a release version: expected {EXPECTED_FORMS}")


@total_ordering
@dataclass(frozen=True)
class Version:
    major: int
    minor: int
    patch: int
    rc: int | None = None

    @classmethod
    def parse(cls, text: str) -> Version:
        match = _VERSION.match(text.strip())
        if not match:
            raise InvalidVersionError(text)
        major, minor, patch, rc = match.groups()
        return cls(int(major), int(minor), int(patch), int(rc) if rc else None)

    @property
    def channel(self) -> str:
        return STABLE if self.rc is None else NEXT

    @property
    def is_stable(self) -> bool:
        return self.rc is None

    @property
    def base(self) -> Version:
        """The stable version this one leads to: ``1.0.0`` for ``1.0.0-rc.2``."""
        return Version(self.major, self.minor, self.patch)

    def _key(self) -> tuple[int, int, int, int, int]:
        # SemVer precedence: a prerelease sorts before its release.
        return (self.major, self.minor, self.patch, 0 if self.rc is not None else 1, self.rc or 0)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self._key() < other._key()

    def __str__(self) -> str:
        core = f"{self.major}.{self.minor}.{self.patch}"
        return core if self.rc is None else f"{core}-rc.{self.rc}"


_PEP440_RC = re.compile(r"^(\d+\.\d+\.\d+)rc(\d+)$")


def from_package_version(text: str) -> str:
    """The release form of a package metadata version: Python normalises ``1.0.0-rc.1`` in
    ``pyproject.toml`` to ``1.0.0rc1`` (PEP 440), and autodo shows, stamps and compares the release
    form (REL-001, REL-007)."""
    match = _PEP440_RC.match(text.strip())
    return f"{match[1]}-rc.{match[2]}" if match else text


def parse_or_none(text: str | None) -> Version | None:
    """A version, or ``None`` for anything that isn't one (old or missing stamps)."""
    if not text:
        return None
    try:
        return Version.parse(text)
    except InvalidVersionError:
        return None


@dataclass(frozen=True)
class Section:
    """One ``## <version>`` section of the changelog: its heading line and its body."""

    version: Version
    heading: str
    body: str

    def markdown(self) -> str:
        return f"{self.heading}\n\n{self.body}".rstrip() + "\n"


def sections(changelog: str) -> list[Section]:
    """Every release section, newest first as in the file. Text before the first one is skipped."""
    found: list[Section] = []
    matches = list(_SECTION.finditer(changelog))
    for i, match in enumerate(matches):
        version = parse_or_none(match.group(1))
        if version is None:
            continue
        end = matches[i + 1].start() if i + 1 < len(matches) else len(changelog)
        body = changelog[match.end() : end].strip("\n")
        found.append(Section(version, match.group(0).strip(), body.rstrip()))
    return found


def section_for(changelog: str, version: Version) -> Section | None:
    return next((s for s in sections(changelog) if s.version == version), None)


def newer_than(changelog: str, seen: Version, running: Version) -> list[Section]:
    """The sections a user hasn't seen: newer than ``seen``, up to ``running`` (REL-008.a)."""
    return [s for s in sections(changelog) if seen < s.version <= running]


NEWER_STATE = (
    "This data was written by a newer autodo ({written}) than this one ({running}). "
    "Nothing was changed. Use a newer autodo, or go back to the version you had "
    "(autodo rollback)."
)
NEWER_DATABASE = (
    "This data was written by a newer autodo than this one ({running}). Nothing was changed. "
    "Use a newer autodo, or go back to the version you had (autodo rollback)."
)


def newer_state_refusal(written: str | None, running: str) -> str | None:
    """The message when state was written by a newer version than ``running`` (REL-007.a).

    ``None`` when the state may be opened. An unparsable stamp counts as newer: only a future
    format could have written it.
    """
    if not written:
        return None
    stamp = parse_or_none(written)
    current = parse_or_none(running)
    if stamp is None or (current is not None and current < stamp):
        return NEWER_STATE.format(written=written, running=running)
    return None


# ── the release check (REL-019, REL-021) ─────────────────────────────────────
CHANNELS = (STABLE, NEXT)


def newer_release(running: Version, listed: str, channel: str) -> Version | None:
    """The version a channel lists, when it is newer than ``running``; else ``None``.

    Raises :class:`InvalidVersionError` when ``listed`` is not a release version, or not one the
    channel may carry: ``stable`` lists only stable versions, ``next`` either kind (REL-019.c).
    """
    version = Version.parse(listed)
    if channel == STABLE and not version.is_stable:
        raise InvalidVersionError(listed)
    return version if running < version else None
