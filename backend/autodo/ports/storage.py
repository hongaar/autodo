"""The storage backend port (spec platform/storage-backends, design D5).

A small object store: whole objects addressed by a relative name. Every driver passes the shared
contract suite in ``tests/contract/storage_contract.py``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, cast

_PART = re.compile(r"^[a-z0-9_.-]+$")


class StorageError(Exception):
    """The backend failed. The message is safe to show."""


class ObjectMissing(StorageError):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"no object named {name!r}")


class InvalidName(StorageError):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(
            f"invalid object name {name!r}: use a relative path of lowercase letters, digits, "
            "'-', '_' and '.', with no empty, '.' or '..' part"
        )


INBOX = "inbox"
"""The folder in cloud storage where users drop files for the file inbox (STO-016, INB-003).
Object names never start with it (STO-016.a); only the inbox operations reach it."""


def check_name(name: str) -> str:
    """Return ``name`` if it is a safe object name, else raise :class:`InvalidName` (STO-001.c,
    STO-016.a: nothing under ``inbox/``)."""
    parts = name.split("/")
    if not name or any(not p or p in {".", ".."} or not _PART.match(p) for p in parts):
        raise InvalidName(name)
    if parts[0] == INBOX:
        raise InvalidName(name)
    return name


class InvalidInboxPath(StorageError):
    def __init__(self, path: str) -> None:
        self.path = path
        super().__init__(f"{path!r} is not a path inside the inbox folder")


def check_inbox_path(path: str) -> str:
    """Return ``path`` if it names something inside the inbox folder (STO-016): relative, with no
    empty, ``.`` or ``..`` part and no control characters. Any other name the user gave is fine."""
    parts = path.split("/")
    if (
        not path
        or "\\" in path
        or any(not p or p in {".", ".."} for p in parts)
        or any(ord(c) < 32 or ord(c) == 127 for c in path)
    ):
        raise InvalidInboxPath(path)
    return path


@dataclass(frozen=True, slots=True)
class Capabilities:
    atomic_rename: bool = False
    conditional_put: bool = False
    change_notifications: bool = False
    inbox: bool = False
    """The driver can list, read and move the files users put in its inbox folder (STO-016)."""
    papers: bool = False
    """The driver can keep the readable copy of the papers in ``autodo papers`` (STO-017)."""


@dataclass(frozen=True, slots=True)
class ObjectInfo:
    name: str
    size: int
    modified: datetime


class StorageBackend(Protocol):
    driver: str
    capabilities: Capabilities

    def describe(self) -> str:
        """A short, user-facing description, such as the folder."""
        ...

    def get(self, name: str) -> bytes: ...
    def put(self, name: str, data: bytes) -> None:
        """Store the whole object atomically: readers see the old or the new content."""
        ...

    def list(self, prefix: str = "") -> list[str]:
        """Names starting with ``prefix``, sorted."""
        ...

    def delete(self, name: str) -> None: ...
    def stat(self, name: str) -> ObjectInfo | None: ...


@dataclass(frozen=True, slots=True)
class InboxEntry:
    """One file in the inbox folder, by its path relative to that folder (STO-016)."""

    path: str
    size: int
    modified: datetime


class InboxFolder(Protocol):
    """The ``inbox`` ability (STO-016): read and move what users put in the inbox folder. There is
    no way to write new content or delete there."""

    def inbox_location(self) -> str:
        """Where the inbox folder is, as the user sees it in the provider's app."""
        ...

    def inbox_list(self) -> list[InboxEntry]:
        """Every file in the inbox folder, at any depth, sorted by path."""
        ...

    def inbox_get(self, path: str) -> bytes: ...
    def inbox_move(self, source: str, target: str) -> None:
        """Move a file within the inbox folder, creating the target's folders."""
        ...


def inbox_of(backend: object) -> InboxFolder | None:
    """The backend's inbox ability, if it has one (STO-016)."""
    capabilities = getattr(backend, "capabilities", None)
    if isinstance(capabilities, Capabilities) and capabilities.inbox:
        return cast(InboxFolder, backend)
    return None


PAPERS = "autodo papers"
"""The default path of the folder that holds the readable copy of the papers, from the top of the
service (STO-017); a user can pick another (STO-022)."""
INBOX_FOLDER = "Inbox"
"""The inbox folder inside the papers folder (STO-016, INB-003). The copy never writes there."""
FOLDER_NAME_MAX = 80
FOLDER_DEPTH_MAX = 5


class InvalidFolderName(StorageError):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"{name!r} can't be used as a folder name")


def check_folder_name(name: str) -> str:
    """One folder name a user typed, trimmed; refused when a file system wouldn't take it as one
    folder (STO-022)."""
    found = name.strip()
    if (
        not found
        or len(found) > FOLDER_NAME_MAX
        or found.startswith(".")
        or found.endswith(".")
        or any(c in found for c in '/\\:*?"<>|')
        or any(ord(c) < 32 or ord(c) == 127 for c in found)
    ):
        raise InvalidFolderName(name)
    return found


def check_folder_path(path: str) -> str:
    """A folder path a user typed, from the top of a cloud service: one to five folder names
    separated by ``/``, each trimmed (STO-022, STO-023)."""
    parts = path.strip().split("/")
    if len(parts) > FOLDER_DEPTH_MAX:
        raise InvalidFolderName(path)
    try:
        return "/".join(check_folder_name(p) for p in parts)
    except InvalidFolderName:
        raise InvalidFolderName(path) from None


def within(path: str, folder: str) -> bool:
    """Whether ``path`` is ``folder`` or lies inside it (case as typed)."""
    return path == folder or path.startswith(folder + "/")


class FolderTaken(StorageError):
    """A folder already exists at the path a folder was to move to (STO-022)."""

    def __init__(self, path: str) -> None:
        self.path = path
        super().__init__(f"there is already a folder {path!r}")


class MovableFolders(Protocol):
    """A cloud folder whose vault and papers folders can move (STO-022, STO-023). Paths are from
    the top of the service, as the user sees them."""

    def folder_path(self) -> str:
        """Where the vault folder is."""
        ...

    def move_folder(self, path: str) -> None:
        """Move the vault folder with everything in it to ``path``, making the folders on the way.
        Raises :class:`FolderTaken` when a folder is there already; deletes nothing."""
        ...

    def papers_move(self, path: str) -> None:
        """Move the papers folder the same way; nothing happens when it doesn't exist yet."""
        ...


def movable(backend: object) -> MovableFolders | None:
    """The backend's folder moves, if it has them."""
    if callable(getattr(backend, "move_folder", None)):
        return cast(MovableFolders, backend)
    return None


class InvalidPapersPath(StorageError):
    def __init__(self, path: str) -> None:
        self.path = path
        super().__init__(f"{path!r} is not a path inside the papers folder")


def check_papers_path(path: str) -> str:
    """Return ``path`` if it names a file inside the papers folder (STO-017, ARC-014): relative,
    with no empty, ``.`` or ``..`` part, no backslash and no control characters."""
    parts = path.split("/")
    if (
        not path
        or "\\" in path
        or ":" in path
        or any(not p or p in {".", ".."} for p in parts)
        or any(ord(c) < 32 or ord(c) == 127 for c in path)
    ):
        raise InvalidPapersPath(path)
    return path


@dataclass(frozen=True, slots=True)
class PapersEntry:
    """One file under the papers folder, by its path relative to it (STO-025)."""

    path: str
    size: int
    fingerprint: str
    """What :meth:`PapersFolder.papers_fingerprint` gives for it."""
    id: str | None = None
    """The service's id for the file, the same after a move or rename; ``None`` without one."""


def listable(path: str) -> bool:
    """Whether a listed path can be named in the papers folder (STO-017)."""
    try:
        check_papers_path(path)
    except InvalidPapersPath:
        return False
    return True


class PapersFolder(Protocol):
    """Where the readable copy of the papers is kept (ARC-014, ARC-033, STO-017): a folder on
    this computer or the papers folder in cloud storage. Plain files only."""

    papers_path: str
    """The papers folder's path in cloud storage, set by whoever opened the backend."""

    def papers_location(self) -> str:
        """Where the folder is, as the user sees it."""
        ...

    def papers_put(self, path: str, data: bytes) -> str:
        """Write or replace a file; returns its fingerprint (see :meth:`papers_fingerprint`)."""
        ...

    def papers_remove(self, path: str) -> None:
        """Remove a file autodo wrote, if it is still there, and folders left empty by it."""
        ...

    def papers_fingerprint(self, path: str) -> str | None:
        """Size and change time of a file, without reading it; ``None`` when it is gone."""
        ...

    def papers_list(self) -> list[PapersEntry]:
        """Every file under the folder at any depth, outside its top ``Inbox`` folder (STO-025).
        A service that can't see files others made lists only its own."""
        ...

    def papers_get(self, path: str) -> bytes:
        """A file's bytes; :class:`ObjectMissing` when it is gone."""
        ...


def papers_of(backend: object) -> PapersFolder | None:
    """The backend's papers ability, if it has one (STO-017)."""
    capabilities = getattr(backend, "capabilities", None)
    if isinstance(capabilities, Capabilities) and capabilities.papers:
        return cast(PapersFolder, backend)
    return None
