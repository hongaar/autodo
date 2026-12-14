"""Folder trees of a scope's archive: names, paths and resolving an answer (ARC-008, ARC-023).

Folders are data (P11): nothing here looks at what a folder is called, only at how the tree
is shaped. Paths are shown and answered as names joined by `` / ``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

from autodo.ports.archive import Folder

SEP = " / "
DEPTH_MAX = 3
NAME_MAX = 80
UNSORTED = "Unsorted"


class FolderRejected(Exception):
    """A folder change that breaks ARC-023. The message is user-facing."""


def check_name(raw: str) -> str:
    name = " ".join(raw.split())
    if not name:
        raise FolderRejected("a folder needs a name")
    if len(name) > NAME_MAX:
        raise FolderRejected(f"a folder name has at most {NAME_MAX} characters")
    if "/" in name:
        raise FolderRejected("a folder name cannot hold a /")
    return name


def key(name: str) -> str:
    return name.casefold()


class Tree:
    """One scope's folders, with the names subject folders show."""

    def __init__(self, folders: Iterable[Folder], subject_names: Mapping[int, str]) -> None:
        self.folders = {f.id: f for f in folders}
        self.subject_names = subject_names

    def __bool__(self) -> bool:
        return bool(self.folders)

    def name(self, folder_id: int) -> str:
        f = self.folders[folder_id]
        if f.subject_id is not None:
            return self.subject_names.get(f.subject_id, "?")
        return f.name or "?"

    def chain(self, folder_id: int) -> list[int]:
        """The folder and its ancestors, root first."""
        found: list[int] = []
        current: int | None = folder_id
        while current is not None and current not in found:
            found.insert(0, current)
            current = self.folders[current].parent_id
        return found

    def depth(self, folder_id: int) -> int:
        return len(self.chain(folder_id))

    def path(self, folder_id: int | None) -> str:
        if folder_id is None or folder_id not in self.folders:
            return UNSORTED
        return SEP.join(self.name(i) for i in self.chain(folder_id))

    def children(self, parent_id: int | None) -> list[int]:
        found = [f.id for f in self.folders.values() if f.parent_id == parent_id]
        return sorted(found, key=lambda i: (key(self.name(i)), i))

    def subtree(self, folder_id: int) -> list[int]:
        """The folder and every folder below it."""
        found = [folder_id]
        for child in self.children(folder_id):
            found += self.subtree(child)
        return found

    def inside(self, folder_id: int | None, ancestor: int) -> bool:
        return (
            folder_id is not None
            and folder_id in self.folders
            and (ancestor in self.chain(folder_id))
        )

    def ordered(self) -> list[int]:
        """Every folder, depth first, as a tree is listed."""
        found: list[int] = []

        def walk(parent: int | None) -> None:
            for child in self.children(parent):
                found.append(child)
                walk(child)

        walk(None)
        return found

    def sibling(self, parent_id: int | None, name: str) -> int | None:
        for child in self.children(parent_id):
            if key(self.name(child)) == key(name):
                return child
        return None

    def check_place(self, parent_id: int | None, name: str) -> None:
        """A new folder named ``name`` may sit under ``parent_id`` (ARC-023)."""
        if parent_id is not None and parent_id not in self.folders:
            raise FolderRejected("there is no such folder")
        above = self.depth(parent_id) if parent_id is not None else 0
        if above + 1 > DEPTH_MAX:
            raise FolderRejected(f"folders are at most {DEPTH_MAX} deep")
        if self.sibling(parent_id, name) is not None:
            raise FolderRejected(f"there is a folder {name} here already")

    def find(self, path: str) -> int | None:
        """The folder at ``path``, ignoring case and extra spaces."""
        parent: int | None = None
        for part in parts(path):
            parent = self.sibling(parent, part)
            if parent is None:
                return None
        return parent


def parts(path: str) -> list[str]:
    return [" ".join(p.split()) for p in path.split("/") if p.strip()]


@dataclass(frozen=True, slots=True)
class Placement:
    """Where an answered folder puts a document: an existing folder, a new one, or the root."""

    folder_id: int | None = None
    new_parent: int | None = None
    new_name: str | None = None

    @property
    def is_new(self) -> bool:
        return self.new_name is not None


def resolve(tree: Tree, answer: str, within: int | None = None) -> Placement:
    """An answered path, adopted or extended by one folder, else the root (ARC-008, ARC-003.d).

    With ``within``, only that folder or a place inside it is accepted (ARC-009).
    """
    names = parts(answer)
    if not names or names == [UNSORTED]:
        return Placement()
    found = tree.find(answer)
    if found is not None:
        ok = within is None or tree.inside(found, within)
        return Placement(found) if ok else Placement()
    parent = tree.find(SEP.join(names[:-1])) if len(names) > 1 else None
    if len(names) > 1 and parent is None:
        return Placement()
    if within is not None and not tree.inside(parent, within):
        return Placement()
    try:
        name = check_name(names[-1])
        tree.check_place(parent, name)
    except FolderRejected:
        return Placement()
    return Placement(None, parent, name)


def subject_folder(tree: Tree, subject_id: int) -> int | None:
    for f in tree.folders.values():
        if f.subject_id == subject_id:
            return f.id
    return None


def names_of(answer: object, low: int, high: int, accept: Callable[[str], str]) -> list[str] | None:
    """A list of distinct folder names, between ``low`` and ``high`` long, or ``None``."""
    if not isinstance(answer, list):
        return None
    found: list[str] = []
    for raw in answer:  # pyright: ignore[reportUnknownVariableType]
        try:
            name = accept(str(raw))  # pyright: ignore[reportUnknownArgumentType]
        except FolderRejected:
            return None
        if key(name) in {key(n) for n in found}:
            continue
        found.append(name)
    return found if low <= len(found) <= high else None
