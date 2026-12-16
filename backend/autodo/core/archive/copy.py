"""The readable copy of the papers: which files belong where, what changed there, and what to
write (ARC-014, ARC-033 to ARC-038).

Each document is kept at ``<area>/<folder path>/<name>.<extension>``, with names made safe for
every file system and clashes numbered `` (2)``, `` (3)``. Before each write the copy is read back:
a file autodo wrote that moved, was renamed, removed or edited there, and a file a user added, is
found here; the service applies them to the archive. Only paths autodo wrote are ever replaced or
removed.
"""

from __future__ import annotations

import mimetypes
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from autodo.ports.storage import PapersEntry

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
    sources: Iterable[Source],
    foreign: Callable[[str], bool] = lambda _path: False,
    held: Mapping[int, str] | None = None,
) -> dict[str, Source]:
    """Every path of the copy and the document that belongs there, in a stable order so the same
    archive gives the same paths. A document keeps the path in ``held`` it was written at while
    that is still its folder and name, numbered or not. A path ``foreign`` says holds someone
    else's file is skipped for the next number, so their file is never replaced."""
    held = held or {}
    found: dict[str, Source] = {}
    taken: set[str] = set()
    placed: list[tuple[Source, str, str, str]] = []
    for source in sorted(sources, key=lambda s: s.item_id):
        ext = extension(source.filename, source.mime)
        stem_ = safe(source.title.removesuffix(ext) if ext else source.title)
        folder = "/".join((area_folder(source.area), *(safe(p) for p in source.folders)))
        placed.append((source, folder, stem_, ext))
    rest: list[tuple[Source, str, str, str]] = []
    for source, folder, stem_, ext in placed:
        path = held.get(source.item_id)
        if (
            path is not None
            and path.casefold() not in taken
            and _is_named(path, folder, stem_, ext)
        ):
            taken.add(path.casefold())
            found[path] = source
        else:
            rest.append((source, folder, stem_, ext))
    for source, folder, stem_, ext in rest:
        path = f"{folder}/{stem_}{ext}"
        n = 2
        while path.casefold() in taken or foreign(path):
            path = f"{folder}/{stem_} ({n}){ext}"
            n += 1
        taken.add(path.casefold())
        found[path] = source
    return dict(sorted(found.items(), key=lambda kv: kv[1].item_id))


def _is_named(path: str, folder: str, stem_: str, ext: str) -> bool:
    """``path`` is ``<folder>/<stem><ext>`` or that name numbered."""
    head, _, name = path.rpartition("/")
    if head != folder or not name.endswith(ext):
        return False
    base = name.removesuffix(ext) if ext else name
    numbered = re.fullmatch(re.escape(stem_) + r" \(([1-9]\d*)\)", base)
    return base == stem_ or (numbered is not None and int(numbered[1]) >= 2)


def area_folder(area: str) -> str:
    """An area's folder at the top of the copy; never the inbox folder (ARC-033.b)."""
    top = safe(area)
    return f"{top} (area)" if top.casefold() == INBOX.casefold() else top


@dataclass(frozen=True, slots=True)
class Written:
    """A file autodo wrote: what it wrote, the fingerprint the place gave back, and the place's
    id for it once a listing showed one."""

    sha: str
    fingerprint: str
    id: str | None = None
    item_id: int | None = None
    """The document it is the copy of."""


@dataclass(frozen=True, slots=True)
class ReadBack:
    """What changed in the copy since autodo last wrote it (ARC-033)."""

    moved: dict[str, str] = field(default_factory=dict[str, str])
    """A path autodo wrote → where that file is now."""
    removed: list[str] = field(default_factory=list[str])
    edited: list[str] = field(default_factory=list[str])
    """Paths autodo wrote whose bytes are no longer what it wrote."""
    added: list[str] = field(default_factory=list[str])
    """Paths of files autodo didn't write and hasn't taken before."""
    seen: dict[str, Written] = field(default_factory=dict[str, Written])
    """Paths autodo wrote that are as it left them, with the fingerprint and id listed now."""


def read_back(
    listing: Iterable[PapersEntry],
    written: Mapping[str, Written],
    taken: Mapping[str, str],
    sha_of: Callable[[str], str],
) -> ReadBack:
    """Compare a listing of the copy with what autodo wrote. A file that is gone is found again by
    the place's id or, without one, by size and sha256; ``taken`` holds the fingerprints of files
    already taken in, and ``sha_of`` reads a file's sha256 (ARC-033, ARC-034, ARC-035)."""
    here = {e.path: e for e in listing}
    unknown = {p: e for p, e in here.items() if p not in written and taken.get(p) != e.fingerprint}
    found = ReadBack()
    gone: list[str] = []
    for path, done in sorted(written.items()):
        entry = here.get(path)
        if entry is None:
            gone.append(path)
        elif entry.fingerprint == done.fingerprint or sha_of(path) == done.sha:
            found.seen[path] = Written(
                done.sha, entry.fingerprint, entry.id or done.id, done.item_id
            )
        else:
            found.edited.append(path)
    for path in gone:
        done = written[path]
        match = next((p for p, e in unknown.items() if done.id and e.id == done.id), None)
        if match is None:
            match = next(
                (
                    p
                    for p, e in sorted(unknown.items())
                    if (e.id is None or done.id is None)
                    and _size(done.fingerprint) in (None, e.size)
                    and sha_of(p) == done.sha
                ),
                None,
            )
        if match is None:
            found.removed.append(path)
        else:
            found.moved[path] = match
            unknown.pop(match)
    found.added.extend(sorted(unknown))
    return found


def _size(fingerprint: str) -> int | None:
    """The size every place puts first in its fingerprints, if it is there."""
    head = fingerprint.split(":", 1)[0]
    return int(head) if head.isdigit() else None


def stem(path: str) -> str:
    """A file's name without its folders and extension, as :func:`wanted` makes it."""
    name = PurePosixPath(path).name
    ext = extension(name, "")
    return name.removesuffix(ext) if ext else name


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
    wrote other content, or it is gone and the read-back left it to write again (ARC-033). Only
    paths in ``written`` are ever removed."""
    write = [
        path
        for path, source in want.items()
        if (done := written.get(path)) is None
        or done.sha != source.sha
        or fingerprint(path) != done.fingerprint
    ]
    remove = [path for path in written if path not in want]
    return Plan(sorted(write), sorted(remove))
