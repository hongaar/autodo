"""The readable copy of the papers: which files belong where, and what to change (ARC-014, ARC-015).

The archive is the source; the copy is derived and can be rebuilt at any time. Each document is
kept at ``<area>/<folder path>/<name>.<extension>``, with names made safe for every file system
and clashes numbered `` (2)``, `` (3)``. Only paths autodo wrote are ever replaced or removed;
a file that changed outside autodo is written again.
"""

from __future__ import annotations

import mimetypes
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import PurePosixPath

NAME_MAX = 120
INBOX = "Inbox"
"""The inbox folder at the top of the place (INB-003), which the copy never writes into."""
_UNSAFE = re.compile(r'[/\\:*?"<>|\x00-\x1f\x7f]')


def safe(name: str) -> str:
    """A name every file system takes: no separators, reserved or control characters, no
    leading dots or trailing dots and spaces."""
    found = _UNSAFE.sub("-", name)
    found = " ".join(found.split()).strip(". ")[:NAME_MAX].strip(". ")
    return found or "untitled"


def extension(filename: str, mime: str) -> str:
    """``.pdf`` from the original name, else from its type."""
    suffix = PurePosixPath(filename).suffix.lower()
    if re.fullmatch(r"\.[a-z0-9]{1,8}", suffix):
        return suffix
    return mimetypes.guess_extension(mime) or ""


@dataclass(frozen=True, slots=True)
class Source:
    """One document as the copy needs it."""

    item_id: int
    area: str
    folders: tuple[str, ...]
    """Its folder's names, root first; empty for none."""
    title: str
    filename: str
    mime: str
    sha: str


def wanted(
    sources: Iterable[Source], foreign: Callable[[str], bool] = lambda _path: False
) -> dict[str, Source]:
    """Every path of the copy and the document that belongs there, in a stable order so the same
    archive gives the same paths. A path ``foreign`` says holds someone else's file is skipped for
    the next number, so their file is never replaced (ARC-015)."""
    found: dict[str, Source] = {}
    taken: set[str] = set()
    for source in sorted(sources, key=lambda s: s.item_id):
        ext = extension(source.filename, source.mime)
        stem = safe(source.title.removesuffix(ext) if ext else source.title)
        top = safe(source.area)
        if top.casefold() == INBOX.casefold():
            top = f"{top} (area)"  # ARC-015.b
        folder = "/".join((top, *(safe(p) for p in source.folders)))
        path = f"{folder}/{stem}{ext}"
        n = 2
        while path.casefold() in taken or foreign(path):
            path = f"{folder}/{stem} ({n}){ext}"
            n += 1
        taken.add(path.casefold())
        found[path] = source
    return found


@dataclass(frozen=True, slots=True)
class Written:
    """A file autodo wrote: what it wrote, and the fingerprint the place gave back."""

    sha: str
    fingerprint: str


@dataclass(frozen=True, slots=True)
class Plan:
    write: list[str] = field(default_factory=list[str])
    remove: list[str] = field(default_factory=list[str])


def plan(
    want: Mapping[str, Source],
    written: Mapping[str, Written],
    fingerprint: Callable[[str], str | None],
) -> Plan:
    """What to write and what to remove. A wanted file is written when autodo never wrote it,
    wrote other content, or it changed or went away outside autodo (ARC-015). Only paths in
    ``written`` are ever removed."""
    write = [
        path
        for path, source in want.items()
        if (done := written.get(path)) is None
        or done.sha != source.sha
        or fingerprint(path) != done.fingerprint
    ]
    remove = [path for path in written if path not in want]
    return Plan(sorted(write), sorted(remove))
