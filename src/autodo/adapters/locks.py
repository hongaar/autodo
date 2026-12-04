"""Per-job file locks (spec JOB-002)."""

from __future__ import annotations

import fcntl
import os
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from autodo.core.jobs import LockBusy


@contextmanager
def job_lock(directory: Path, job: str) -> Generator[None]:
    """Hold ``<directory>/<job>.lock`` exclusively, or raise :class:`LockBusy` at once."""
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(directory / f"{job}.lock", os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise LockBusy from None
        yield
    finally:
        os.close(fd)
