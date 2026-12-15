"""What the website reads from elsewhere (capability site/website, design §2).

The formats here are the contract with the ``release-pipeline`` change (PR #66): the compiled
``CHANGELOG.md`` and one ``release.json`` record per published GitHub Release. Keep every format
detail in this module, so a change on the release side stays local.
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

CHANNELS = ("stable", "next")
RECORD_FIELDS = ("version", "channel", "image", "digest", "launcher_sha256", "published")

_VERSION = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-rc\.([1-9]\d*))?$")
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HEADING = re.compile(r"^## (\S+)(?: \((\d{4}-\d{2}-\d{2})\))?\s*$")


class InputError(ValueError):
    """An input the site can't be built from; the message names the file and the problem."""


# ── versions (REL-002: X.Y.Z on stable, X.Y.Z-rc.N on next) ─────────────────────
@dataclass(frozen=True, order=True)
class Version:
    major: int
    minor: int
    patch: int
    final: int  # 1 for X.Y.Z, 0 for a release candidate, so 1.0.0-rc.2 < 1.0.0
    rc: int

    @classmethod
    def parse(cls, text: str) -> Version:
        m = _VERSION.match(text)
        if not m:
            raise ValueError(f"{text!r} is not X.Y.Z or X.Y.Z-rc.N")
        rc = m.group(4)
        return cls(int(m.group(1)), int(m.group(2)), int(m.group(3)), 0 if rc else 1, int(rc or 0))

    @property
    def prerelease(self) -> bool:
        return not self.final

    def __str__(self) -> str:
        base = f"{self.major}.{self.minor}.{self.patch}"
        return base if self.final else f"{base}-rc.{self.rc}"


# ── release records ─────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Release:
    version: Version
    channel: str
    image: str
    digest: str
    launcher_sha256: str | None
    published: str


def _record(path: Path, label: str) -> Release:
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputError(f"{label}: not readable JSON ({exc})") from exc
    if not isinstance(data, dict):
        raise InputError(f"{label}: not a JSON object")
    fields = cast(dict[str, Any], data)
    missing = [f for f in RECORD_FIELDS if f not in fields]
    if missing:
        raise InputError(f"{label}: missing field(s) {', '.join(missing)}")
    version, channel = fields["version"], fields["channel"]
    if not isinstance(version, str):
        raise InputError(f"{label}: version must be a string")
    try:
        parsed = Version.parse(version)
    except ValueError as exc:
        raise InputError(f"{label}: {exc}") from exc
    if channel not in CHANNELS:
        raise InputError(f"{label}: channel {channel!r} is not stable or next")
    if channel == "stable" and parsed.prerelease:
        raise InputError(f"{label}: pre-release {version} can't be on the stable channel")
    if channel == "next" and not parsed.prerelease:
        raise InputError(f"{label}: {version} has no pre-release part, so it belongs on stable")
    image, digest, launcher = fields["image"], fields["digest"], fields["launcher_sha256"]
    if not isinstance(image, str) or not image or "@" in image or ":" in image.rsplit("/", 1)[-1]:
        raise InputError(f"{label}: image must be a repository name without tag or digest")
    if not isinstance(digest, str) or not _DIGEST.match(digest):
        raise InputError(f"{label}: digest must be sha256: followed by 64 hex characters")
    if launcher is not None and (not isinstance(launcher, str) or not _SHA256.match(launcher)):
        raise InputError(f"{label}: launcher_sha256 must be null or 64 hex characters")
    published = fields["published"]
    if not isinstance(published, str) or not _DATE.match(published):
        raise InputError(f"{label}: published must be a YYYY-MM-DD date")
    return Release(parsed, channel, image, digest, launcher, published)


def load_releases(directory: Path | None) -> list[Release]:
    """Every ``*.json`` record under ``directory``, one per tag folder."""
    if directory is None:
        return []
    if not directory.is_dir():
        raise InputError(f"{directory}: release records folder not found")
    releases = [
        _record(p, p.relative_to(directory).as_posix()) for p in sorted(directory.rglob("*.json"))
    ]
    seen: dict[Version, str] = {}
    for r in releases:
        if r.version in seen:
            raise InputError(f"two records for version {r.version}")
        seen[r.version] = r.channel
    return releases


def newest(releases: list[Release], channel: str) -> Release | None:
    """``stable``: the newest stable record. ``next``: the newest record of either channel."""
    allowed = [r for r in releases if channel == "next" or r.channel == "stable"]
    return max(allowed, key=lambda r: r.version, default=None)


# ── the compiled changelog ──────────────────────────────────────────────────────
@dataclass(frozen=True)
class Section:
    version: Version
    date: str | None
    body: str  # Markdown, the ### type headings and their entries

    @property
    def anchor(self) -> str:
        return f"v{self.version}"

    @property
    def highlight(self) -> str | None:
        """The first entry under ``### New``, or else the first entry of the section."""
        entries: list[tuple[str, str]] = []
        kind = ""
        for line in self.body.splitlines():
            if line.startswith("### "):
                kind = line[4:].strip()
            elif line.startswith("- "):
                entries.append((kind, line[2:].strip()))
        new = [text for kind, text in entries if kind == "New"]
        return (new or [text for _, text in entries] or [None])[0]


def load_changelog(path: Path | None) -> list[Section]:
    """``## X.Y.Z[-rc.N] (YYYY-MM-DD)`` sections, newest first; text above the first is ignored."""
    if path is None or not path.is_file():
        return []
    sections: list[Section] = []
    head: tuple[Version, str | None] | None = None
    body: list[str] = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("## "):
            m = _HEADING.match(line)
            try:
                version = Version.parse(m.group(1)) if m else None
            except ValueError:
                version = None
            if m is None or version is None:
                raise InputError(
                    f"{path.name}:{n}: expected '## X.Y.Z[-rc.N] (YYYY-MM-DD)', got {line!r}"
                )
            if head:
                sections.append(Section(head[0], head[1], "\n".join(body).strip()))
            head, body = (version, m.group(2)), []
        elif head:
            body.append(line)
    if head:
        sections.append(Section(head[0], head[1], "\n".join(body).strip()))
    ordered = sorted(sections, key=lambda s: s.version, reverse=True)
    if len({s.version for s in ordered}) != len(ordered):
        raise InputError(f"{path.name}: a version appears twice")
    return ordered


# ── features ────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Feature:
    title: str
    text: str
    since: Version | None  # None: planned

    def shipped_in(self, release: Version | None) -> bool:
        return release is not None and self.since is not None and self.since <= release


def load_features(path: Path) -> list[Feature]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    features: list[Feature] = []
    for i, raw in enumerate(data.get("feature", []), 1):
        title, text, since = raw.get("title"), raw.get("text"), raw.get("since")
        if not (isinstance(title, str) and isinstance(text, str) and isinstance(since, str)):
            raise InputError(f"{path.name}: feature {i} needs title, text and since")
        try:
            features.append(
                Feature(title, text, None if since == "planned" else Version.parse(since))
            )
        except ValueError as exc:
            raise InputError(
                f"{path.name}: feature {title!r}: since must be a version or 'planned'"
            ) from exc
    return features


def load_highlights(path: Path) -> dict[str, str]:
    """``[highlights]``: the changelog line picked for a version instead of its first "New" one."""
    data = tomllib.loads(path.read_text(encoding="utf-8")).get("highlights", {})
    if not isinstance(data, dict) or not all(
        isinstance(k, str) and isinstance(v, str)
        for k, v in cast(dict[object, object], data).items()
    ):
        raise InputError(f"{path.name}: highlights maps a version to one line of text")
    return cast(dict[str, str], data)
