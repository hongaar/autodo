"""Papers across areas: folder tiles by path, the year of a paper, Just in (ARC-017 to ARC-019).

Pure rules over documents and folder trees; the Papers service feeds them. A folder is addressed
by its path of names, compared without case, so the same folder of several areas is one tile
(design D1). A paper in no folder sits in ``Unsorted``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from autodo.core.archive.folders import UNSORTED, Tree, key
from autodo.ports.archive import Document

OLDER = "older"
JUST_IN_DAYS = 7
JUST_IN_MAX = 5


def year_of(doc: Document) -> int:
    """The year of its date, or of the day it was filed when it has none (ARC-018, design D2)."""
    return (doc.date or doc.created_at.date()).year


def years(today: date) -> list[str]:
    """The year switch: this year, the one before, and older."""
    return [str(today.year), str(today.year - 1), OLDER]


def in_year(doc: Document, chosen: str | None, today: date) -> bool:
    """Whether a paper belongs to the chosen year; ``None`` is all years (ARC-018)."""
    if chosen is None:
        return True
    year = year_of(doc)
    if chosen == OLDER:
        return year < today.year - 1
    return str(year) == chosen


def check_year(chosen: str | None, today: date) -> bool:
    return chosen is None or chosen in years(today)


@dataclass(frozen=True, slots=True)
class Shelf:
    """One area's papers and folders."""

    area: int
    tree: Tree
    documents: Sequence[Document]


def names(tree: Tree, folder_id: int | None) -> list[str]:
    """A folder's path as names, root first; ``[Unsorted]`` for no folder."""
    if folder_id is None or folder_id not in tree.folders:
        return [UNSORTED]
    return [tree.name(i) for i in tree.chain(folder_id)]


def path_id(parts: Iterable[str]) -> str:
    """The address of a folder across areas: its names without case, joined by ``/``."""
    return "/".join(key(p) for p in parts)


def split(address: str) -> list[str]:
    return [p for p in address.split("/") if p]


@dataclass(frozen=True, slots=True)
class Tile:
    id: str
    name: str
    count: int


@dataclass(frozen=True, slots=True)
class Place:
    """A folder across areas: its tiles below, its parent, and its papers in and below it."""

    id: str
    name: str
    parent: Tile | None
    subfolders: list[Tile]
    papers: list[Document]


def _below(shelf: Shelf, prefix: list[str]) -> dict[str, tuple[str, list[int]]]:
    """For each folder one level below ``prefix`` in this area: its key, shown name and ids."""
    found: dict[str, tuple[str, list[int]]] = {}
    tree = shelf.tree
    depth = len(prefix)
    for folder_id in tree.folders:
        chain = names(tree, folder_id)
        if len(chain) != depth + 1 or [key(p) for p in chain[:depth]] != prefix:
            continue
        k = key(chain[-1])
        name, ids = found.get(k, (chain[-1], []))
        found[k] = (name, [*ids, folder_id])
    return found


def _inside(shelf: Shelf, doc: Document, prefix: list[str]) -> bool:
    chain = [key(p) for p in names(shelf.tree, doc.folder_id)]
    return chain[: len(prefix)] == prefix


def tiles(
    shelves: Sequence[Shelf], prefix: list[str], chosen: str | None, today: date
) -> list[Tile]:
    """The folders one level below ``prefix`` in every area, merged by name, with the number of
    papers of the chosen year in and below them (ARC-017). ``Unsorted`` shows only when it holds
    papers; the others show even when empty, in name order."""
    merged: dict[str, tuple[str, int]] = {}
    for shelf in shelves:
        for k, (name, _ids) in _below(shelf, prefix).items():
            merged.setdefault(k, (name, 0))
        for doc in shelf.documents:
            if not in_year(doc, chosen, today):
                continue
            chain = [key(p) for p in names(shelf.tree, doc.folder_id)]
            if len(chain) <= len(prefix) or chain[: len(prefix)] != prefix:
                continue
            k = chain[len(prefix)]
            shown = names(shelf.tree, doc.folder_id)[len(prefix)]
            name, count = merged.get(k, (shown, 0))
            merged[k] = (name, count + 1)
    found = [
        Tile(path_id([*prefix, k]), name, count)
        for k, (name, count) in merged.items()
        if count or not (len(prefix) == 0 and k == key(UNSORTED))
    ]
    return sorted(found, key=lambda t: (key(t.name) == key(UNSORTED), key(t.name)))


def place(shelves: Sequence[Shelf], address: str, chosen: str | None, today: date) -> Place | None:
    """The folder at ``address`` across areas, or ``None`` when no area has it (ARC-017.b)."""
    prefix = [key(p) for p in split(address)]
    if not prefix:
        return None
    shown: str | None = None
    parent_name: str | None = None
    for shelf in shelves:
        here = _below(shelf, prefix[:-1]).get(prefix[-1])
        if here is not None:
            shown = here[0]
            if len(prefix) > 1:
                parent_name = names(shelf.tree, shelf.tree.folders[here[1][0]].parent_id)[-1]
            break
    if shown is None and prefix == [key(UNSORTED)]:
        shown = UNSORTED
    if shown is None:
        return None
    parent = Tile(path_id(prefix[:-1]), parent_name, 0) if parent_name is not None else None
    papers = [
        d
        for shelf in shelves
        for d in shelf.documents
        if in_year(d, chosen, today) and _inside(shelf, d, prefix)
    ]
    return Place(
        path_id(prefix), shown, parent, tiles(shelves, prefix, chosen, today), newest(papers)
    )


def newest(docs: Iterable[Document]) -> list[Document]:
    """Newest first: by the paper's date, else the day it was filed."""
    return sorted(
        docs,
        key=lambda d: (d.date or d.created_at.date(), d.created_at, d.item_id),
        reverse=True,
    )


def just_in(docs: Iterable[Document], today: date) -> list[Document]:
    """The papers filed in the last 7 days, newest filed first, at most 5 (ARC-019)."""
    since = today - timedelta(days=JUST_IN_DAYS - 1)
    fresh = [d for d in docs if d.created_at.date() >= since]
    fresh.sort(key=lambda d: (d.created_at, d.item_id), reverse=True)
    return fresh[:JUST_IN_MAX]


def corrected(extracted: Mapping[str, object], now: Mapping[str, object]) -> list[str]:
    """The fields a user changed since the model read them (ARC-021)."""
    return sorted(k for k, v in now.items() if k in extracted and extracted[k] != v)
