"""The ``local_dir`` storage driver (spec STO-002, design D5).

Objects are files under one folder. A put writes a temporary file in the same folder and renames
it into place, so a reader sees the old or the new content and never a partial one.
"""

from __future__ import annotations

import os
import secrets
from datetime import UTC, datetime
from pathlib import Path

from autodo.config import find_git_worktree
from autodo.ports.storage import (
    Capabilities,
    ObjectInfo,
    ObjectMissing,
    StorageError,
    check_name,
)

DRIVER = "local_dir"
DIR_MODE = 0o700
FILE_MODE = 0o600
TMP_MARK = ".tmp-"


class FolderRejected(StorageError):
    """A folder that cannot hold a backend. The message names the reason (STO-002.b)."""


def _writable(path: Path) -> bool:
    probe = path / f".autodo-probe-{secrets.token_hex(6)}"
    try:
        fd = os.open(probe, os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)
    except OSError:
        return False
    os.close(fd)
    probe.unlink(missing_ok=True)
    return True


def check_folder(folder: Path) -> Path:
    """Refuse a folder that is relative, inside a git worktree, or not writable (STO-002.b).

    A missing folder is fine when its nearest existing parent is writable; nothing is created.
    """
    if not folder.is_absolute():
        raise FolderRejected(f"{folder} is not an absolute path")
    worktree = find_git_worktree(folder)
    if worktree is not None:
        raise FolderRejected(f"{folder} is inside git worktree {worktree}")
    existing = folder
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent
    if not existing.is_dir() or not _writable(existing):
        raise FolderRejected(f"{folder} cannot be written by uid {os.getuid()}")
    return folder


class LocalDir:
    driver = DRIVER
    capabilities = Capabilities(atomic_rename=True)

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
        root.chmod(DIR_MODE)
        self._sweep()

    def describe(self) -> str:
        return str(self.root)

    def _sweep(self) -> None:
        """Remove temporary files left by an interrupted put (STO-002.c)."""
        for path in self.root.rglob(f".*{TMP_MARK}*"):
            if path.is_file():
                path.unlink(missing_ok=True)

    def _path(self, name: str) -> Path:
        return self.root / check_name(name)

    def get(self, name: str) -> bytes:
        try:
            return self._path(name).read_bytes()
        except (FileNotFoundError, IsADirectoryError):
            raise ObjectMissing(name) from None

    def put(self, name: str, data: bytes) -> None:
        path = self._path(name)
        parent = path.parent
        if not parent.is_dir():
            parent.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
            for folder in (parent, *parent.parents):
                if folder == self.root:
                    break
                folder.chmod(DIR_MODE)
        tmp = parent / f".{path.name}{TMP_MARK}{secrets.token_hex(6)}"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            tmp.replace(path)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise

    def list(self, prefix: str = "") -> list[str]:
        names: list[str] = []
        for path in self.root.rglob("*"):
            if not path.is_file() or path.name.startswith("."):
                continue
            name = path.relative_to(self.root).as_posix()
            if name.startswith(prefix):
                names.append(name)
        return sorted(names)

    def delete(self, name: str) -> None:
        path = self._path(name)
        try:
            path.unlink()
        except FileNotFoundError:
            raise ObjectMissing(name) from None

    def stat(self, name: str) -> ObjectInfo | None:
        path = self._path(name)
        try:
            info = path.stat()
        except FileNotFoundError:
            return None
        if not path.is_file():
            return None
        return ObjectInfo(name, info.st_size, datetime.fromtimestamp(info.st_mtime, UTC))
