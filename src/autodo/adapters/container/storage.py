"""Start-up storage checks for `autodo run` (spec CTR-003, design 2). They fail closed."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from autodo.adapters.container.layout import ContainerLayout
from autodo.config import find_git_worktree

RUN_COMMAND = "docker run -d --name autodo -p 127.0.0.1:8443:8443 -v autodo-state:/state …"


class StorageError(Exception):
    """The container's storage is unusable. The message names the path, the reason and the fix."""


def _owner(path: Path) -> str:
    try:
        return str(path.stat().st_uid)
    except OSError:
        return "unknown"


def _writable(path: Path) -> bool:
    probe = path / f".autodo-write-probe-{secrets.token_hex(8)}"
    try:
        fd = os.open(probe, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except OSError:
        return False
    os.close(fd)
    probe.unlink(missing_ok=True)
    return True


def check_storage(layout: ContainerLayout) -> None:
    """Raise :class:`StorageError` unless the mounts satisfy CTR-003. Writes nothing lasting."""
    state = layout.state
    if not layout.is_mount(state):
        raise StorageError(
            f"{state} is not a mounted volume, so its data would be lost with the container. "
            f"Mount a named volume there, for example `-v autodo-state:{state}` "
            f"({RUN_COMMAND}; see docs/runbooks/container.md)."
        )
    for path in (state, layout.backup, layout.shared):
        if path != state and not layout.is_mount(path):
            continue
        worktree = find_git_worktree(path.resolve())
        if worktree is not None:
            raise StorageError(
                f"{path} is inside git worktree {worktree}; autodo data must never live in a "
                f"repository (constitution P2). Mount a folder outside any repository instead."
            )
    if not state.is_dir() or not _writable(state):
        raise StorageError(
            f"{state} is not writable by uid {os.getuid()} (it is owned by uid {_owner(state)}). "
            f"Use a named volume, or make the mounted folder writable by uid {os.getuid()}."
        )
