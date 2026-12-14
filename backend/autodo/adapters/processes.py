"""Child processes that a shutdown can stop (spec CTR-006.c, design 5).

``run`` behaves like :func:`subprocess.run` with ``start_new_session=True``, but remembers the
process so :func:`terminate_all` can send its process group ``SIGTERM`` and, after a grace
period, ``SIGKILL``.
"""

from __future__ import annotations

import contextlib
import os
import signal
import subprocess
import threading
import time
from collections.abc import Sequence
from typing import Any

_lock = threading.Lock()
_running: set[subprocess.Popen[str]] = set()


def run(
    argv: Sequence[str], input: str | None = None, **kwargs: Any
) -> subprocess.CompletedProcess[str]:
    """Run ``argv`` to completion in its own session, capturing text output.

    ``input`` is written to the child's standard input, which is closed afterwards.
    """
    with subprocess.Popen(
        argv,
        stdin=subprocess.PIPE if input is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
        **kwargs,
    ) as proc:
        with _lock:
            _running.add(proc)
        try:
            out, err = proc.communicate(input)
        finally:
            with _lock:
                _running.discard(proc)
    return subprocess.CompletedProcess(list(argv), proc.returncode, out, err)


def _signal(proc: subprocess.Popen[str], sig: signal.Signals) -> None:
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(proc.pid, sig)


def terminate_all(grace: float = 5.0) -> int:
    """Stop every running child: ``SIGTERM``, then ``SIGKILL`` after ``grace`` seconds."""
    with _lock:
        procs = list(_running)
    for proc in procs:
        _signal(proc, signal.SIGTERM)
    deadline = time.monotonic() + grace
    for proc in procs:
        try:
            proc.wait(timeout=max(0.0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            _signal(proc, signal.SIGKILL)
    return len(procs)
