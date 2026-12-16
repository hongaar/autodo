"""The readable copy of the papers in a folder on this computer: ``/papers`` in the container,
mounted by the launcher from the folder a user named (ARC-014, LCH-022).

Writes plain files under the root only, replacing them atomically, and lists and reads them back
(ARC-033, STO-025), with the inode as each file's id.
Its ``Inbox`` folder is the inbox folder while the papers are kept here (INB-003): files there are
listed, read and moved within it, never deleted. Symbolic links there are not followed, so a link
cannot bring a file from elsewhere in the container in as a paper.
"""

from __future__ import annotations

import contextlib
import errno
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from stat import S_ISREG

from autodo.ports.storage import (
    INBOX_FOLDER,
    Capabilities,
    InboxEntry,
    ObjectMissing,
    PapersEntry,
    check_inbox_path,
    check_papers_path,
    listable,
)

MOUNT = Path("/papers")
HOST_PATH_ENV = "AUTODO_PAPERS_HOST_PATH"
"""The folder's path on the host, which the launcher passes so the UI can name it."""


class PapersDir:
    capabilities = Capabilities(papers=True, inbox=True)

    def __init__(self, root: Path = MOUNT, shown: str | None = None) -> None:
        self.root = root
        self.shown = shown
        self.papers_path = ""

    def mounted(self) -> bool:
        return self.root.is_dir()

    def papers_location(self) -> str:
        return self.shown or os.environ.get(HOST_PATH_ENV) or str(self.root)

    def _target(self, path: str) -> Path:
        return self.root.joinpath(*check_papers_path(path).split("/"))

    def papers_put(self, path: str, data: bytes) -> str:
        target = self._target(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(prefix=".autodo-", dir=target.parent)
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(data)
            Path(temp).replace(target)
        except BaseException:
            with contextlib.suppress(OSError):
                Path(temp).unlink()
            raise
        return self.papers_fingerprint(path) or ""

    def papers_remove(self, path: str) -> None:
        target = self._target(path)
        with contextlib.suppress(FileNotFoundError):
            target.unlink()
        folder = target.parent
        while folder != self.root and folder.is_relative_to(self.root):
            try:
                folder.rmdir()
            except OSError:
                break
            folder = folder.parent

    def papers_fingerprint(self, path: str) -> str | None:
        try:
            found = self._target(path).stat()
        except FileNotFoundError:
            return None
        return f"{found.st_size}:{found.st_mtime_ns}"

    def papers_list(self) -> list[PapersEntry]:
        """Regular files only: a symbolic link is never followed, so nothing outside the folder
        is ever read (ARC-033)."""
        found: list[PapersEntry] = []
        for folder, dirs, names in self.root.walk(follow_symlinks=False):
            if folder == self.root and INBOX_FOLDER in dirs:
                dirs.remove(INBOX_FOLDER)
            for leaf in names:
                if leaf.startswith(".autodo-"):
                    continue
                stat = (folder / leaf).lstat()
                name = (folder / leaf).relative_to(self.root).as_posix()
                if not S_ISREG(stat.st_mode) or not listable(name):
                    continue
                fingerprint = f"{stat.st_size}:{stat.st_mtime_ns}"
                found.append(
                    PapersEntry(name, stat.st_size, fingerprint, f"{stat.st_dev}:{stat.st_ino}")
                )
        return sorted(found, key=lambda e: e.path)

    def papers_get(self, path: str) -> bytes:
        target = self._target(path)
        folder = target.parent
        while folder != self.root:
            if folder.is_symlink():
                raise ObjectMissing(path)
            folder = folder.parent
        try:
            fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW)
        except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
            raise ObjectMissing(path) from None
        except OSError as error:
            if error.errno == errno.ELOOP:
                raise ObjectMissing(path) from None
            raise
        if not S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            raise ObjectMissing(path)
        with os.fdopen(fd, "rb") as found:
            return found.read()

    # ── the inbox folder (INB-003) ──────────────────────────────────────────
    @property
    def inbox(self) -> Path:
        return self.root / INBOX_FOLDER

    def inbox_location(self) -> str:
        return f"{self.papers_location().rstrip('/')}/{INBOX_FOLDER}"

    def inbox_list(self) -> list[InboxEntry]:
        if self.inbox.is_symlink():
            return []
        self.inbox.mkdir(exist_ok=True)
        found: list[InboxEntry] = []
        for folder, _, names in self.inbox.walk(follow_symlinks=False):
            for name in names:
                if name.startswith(".autodo-"):
                    continue
                stat = (folder / name).lstat()
                if not S_ISREG(stat.st_mode):
                    continue
                modified = datetime.fromtimestamp(stat.st_mtime, UTC)
                path = (folder / name).relative_to(self.inbox).as_posix()
                found.append(InboxEntry(path, stat.st_size, modified))
        return sorted(found, key=lambda e: e.path)

    def _inboxed(self, path: str) -> Path:
        return self.inbox.joinpath(*check_inbox_path(path).split("/"))

    def inbox_get(self, path: str) -> bytes:
        target = self._inboxed(path)
        folder = target.parent
        while True:
            if folder.is_symlink():
                raise ObjectMissing(f"{INBOX_FOLDER}/{path}")
            if folder == self.inbox:
                break
            folder = folder.parent
        try:
            fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW)
        except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
            raise ObjectMissing(f"{INBOX_FOLDER}/{path}") from None
        except OSError as error:
            if error.errno == errno.ELOOP:
                raise ObjectMissing(f"{INBOX_FOLDER}/{path}") from None
            raise
        if not S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            raise ObjectMissing(f"{INBOX_FOLDER}/{path}")
        with os.fdopen(fd, "rb") as found:
            return found.read()

    def inbox_move(self, source: str, target: str) -> None:
        old, new = self._inboxed(source), self._inboxed(target)
        new.parent.mkdir(parents=True, exist_ok=True)
        try:
            old.rename(new)
        except FileNotFoundError:
            raise ObjectMissing(f"{INBOX_FOLDER}/{source}") from None
