"""The readable copy of the papers in a folder on this computer: ``/papers`` in the container,
mounted by the launcher from the folder a user named (ARC-014, LCH-022).

Writes plain files under the root only, replacing them atomically; never reads one (ARC-015).
"""

from __future__ import annotations

import contextlib
import os
import tempfile
from pathlib import Path

from autodo.ports.storage import Capabilities, check_papers_path

MOUNT = Path("/papers")
HOST_PATH_ENV = "AUTODO_PAPERS_HOST_PATH"
"""The folder's path on the host, which the launcher passes so the UI can name it."""


class PapersDir:
    capabilities = Capabilities(papers=True)

    def __init__(self, root: Path = MOUNT, shown: str | None = None) -> None:
        self.root = root
        self.shown = shown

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
