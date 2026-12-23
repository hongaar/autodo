"""The in-process scheduler of `autodo run` (spec CTR-006, CTR-007, design 5 and 6).

One daemon thread wakes up regularly, asks :mod:`autodo.core.scheduler` which jobs are due,
and runs them one after another through the job runner, so run records (JOB-001) and the per-job
lock (JOB-002) apply. Nothing is looked at while ``ready()`` is false: the vault is locked, so the
database can't be read, or the instance doesn't hold the write lease (CTR-006.e, design D9).
:meth:`Scheduler.wake` makes it look at once, which the login calls for the catch-up (CTR-006.b).
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta

from autodo.core.scheduler import CATCH_UP_DELAY, INTERVALS, due_jobs

log = logging.getLogger(__name__)

TICK = timedelta(seconds=30)
STALE_AFTER = timedelta(minutes=2)

RunJob = Callable[[str, Callable[[], bool]], object]
"""Runs one job; the second argument tells whether the instance is shutting down."""


class Scheduler:
    def __init__(
        self,
        run_job: RunJob,
        latest_starts: Callable[[], Mapping[str, datetime | None]],
        clock: Callable[[], datetime],
        *,
        tick: timedelta = TICK,
        first_delay: timedelta = CATCH_UP_DELAY,
        stale_after: timedelta = STALE_AFTER,
        terminate: Callable[[], object] = lambda: None,
        ready: Callable[[], bool] = lambda: True,
        intervals: Callable[[], Mapping[str, timedelta]] = lambda: INTERVALS,
        every_tick: Callable[[], object] = lambda: None,
    ) -> None:
        self._every_tick = every_tick
        self._intervals = intervals
        self._run_job = run_job
        self._latest_starts = latest_starts
        self._clock = clock
        self._tick = tick.total_seconds()
        self._first_delay = first_delay.total_seconds()
        self._stale_after = stale_after.total_seconds()
        self._terminate = terminate
        self._ready = ready
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="autodo-scheduler", daemon=True)
        self._beat = time.monotonic()
        self._busy = False
        self._attempted: dict[str, datetime] = {}

    # ── lifecycle ───────────────────────────────────────────────────────────
    def start(self) -> None:
        self._beat = time.monotonic()
        self._thread.start()

    def stopping(self) -> bool:
        return self._stop.is_set()

    def stop(self, timeout: float = 8.0) -> bool:
        """Start no new runs, stop a running one, and wait for the thread. True if it ended."""
        self._stop.set()
        self._wake.set()
        if self._busy:
            self._terminate()
        self._thread.join(timeout)
        return not self._thread.is_alive()

    def alive(self) -> bool:
        """Running, and either busy with a job or woken up recently (CTR-007)."""
        if not self._thread.is_alive() or self._stop.is_set():
            return False
        return self._busy or time.monotonic() - self._beat < self._stale_after

    def wake(self) -> None:
        """Look for due jobs now instead of at the next tick (CTR-006.b)."""
        self._wake.set()

    # ── loop ────────────────────────────────────────────────────────────────
    def _latest(self) -> dict[str, datetime | None]:
        latest: dict[str, datetime | None] = dict(self._latest_starts())
        for job, attempted in self._attempted.items():
            recorded = latest.get(job)
            if recorded is None or attempted > recorded:
                latest[job] = attempted
        return latest

    def run_due(self) -> list[str]:
        """Run every job that is due now, in order; return their names."""
        ran: list[str] = []
        if not self._ready():
            return ran
        self._every_tick()
        for job in due_jobs(self._latest(), self._clock(), self._intervals()):
            if self._stop.is_set() or not self._ready():
                break
            self._attempted[job] = self._clock()
            self._busy = True
            try:
                self._run_job(job, self._stop.is_set)
            except Exception:
                log.exception("scheduled job %s could not be run", job)
            finally:
                self._busy = False
                self._beat = time.monotonic()
            ran.append(job)
        return ran

    def _sleep(self, seconds: float) -> bool:
        """Wait ``seconds`` or until woken; True when the scheduler is stopping."""
        self._wake.wait(seconds)
        self._wake.clear()
        return self._stop.is_set()

    def _loop(self) -> None:
        if self._sleep(self._first_delay):
            return
        while not self._stop.is_set():
            self._beat = time.monotonic()
            try:
                self.run_due()
            except Exception:
                log.exception("the scheduler could not check for due jobs")
            if self._sleep(self._tick):
                return
