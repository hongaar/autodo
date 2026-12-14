"""Runtime configuration: data directory resolution and its safety guard (spec GRD-005)."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

DATA_DIR_ENV = "AUTODO_DATA_DIR"
DEFAULT_DATA_DIR_NAME = "autodo-data"


class DataDirInsideRepoError(RuntimeError):
    """Raised when the data directory resolves inside a git worktree (constitution P2)."""

    def __init__(self, data_dir: Path, worktree: Path) -> None:
        self.data_dir = data_dir
        self.worktree = worktree
        super().__init__(
            f"Refusing to run: data directory {data_dir} is inside git worktree {worktree}. "
            f"Set {DATA_DIR_ENV} to a location outside any repository."
        )


def resolve_data_dir(env: Mapping[str, str] | None = None) -> Path:
    """Return the configured data directory, following symlinks.

    Uses ``AUTODO_DATA_DIR`` when set, otherwise ``~/autodo-data``.
    """
    environ = os.environ if env is None else env
    raw = environ.get(DATA_DIR_ENV)
    path = Path(raw).expanduser() if raw else Path.home() / DEFAULT_DATA_DIR_NAME
    return path.resolve()


def find_git_worktree(path: Path) -> Path | None:
    """Return the root of the git worktree containing ``path``, if any.

    A worktree root contains ``.git`` as a directory (main worktree) or a file
    (linked worktree or submodule).
    """
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def checked_data_dir(env: Mapping[str, str] | None = None) -> Path:
    """Resolve the data directory and refuse it if it lies inside a git worktree."""
    data_dir = resolve_data_dir(env)
    worktree = find_git_worktree(data_dir)
    if worktree is not None:
        raise DataDirInsideRepoError(data_dir, worktree)
    return data_dir
