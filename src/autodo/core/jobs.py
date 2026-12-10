"""Running and recording jobs (spec platform/scheduler-jobs)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from contextlib import AbstractContextManager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from autodo.core.redaction import redact
from autodo.ports.jobs import JobSession, JobStatus

log = logging.getLogger(__name__)
INTERRUPTED = "interrupted by shutdown"
current_run: ContextVar[int | None] = ContextVar("current_run", default=None)
"""The id of the job run doing the work, so actions it applies name it (ACT-010)."""


class JobFailed(Exception):
    """A job could not do its work. The message is user-facing."""


class JobSkipped(Exception):
    """The job had nothing it may do, for example while its connection is off (FX-001.a)."""


class LockBusy(Exception):
    """Another run of the same job holds the lock."""


class JobStore(Protocol):
    def session(self) -> AbstractContextManager[JobSession]: ...


@dataclass(frozen=True)
class JobOutcome:
    status: JobStatus
    message: str


def job_actor(job: str) -> str:
    return f"job:{job}"


class JobRunner:
    """Records every run with its actor, instance and starter (JOB-001, JOB-002, USR-006.b)."""

    def __init__(
        self,
        store: JobStore,
        instance_id: str,
        lock_for: Callable[[str], AbstractContextManager[None]],
        clock: Callable[[], datetime],
    ) -> None:
        self.store = store
        self.instance_id = instance_id
        self.lock_for = lock_for
        self.clock = clock

    def run(self, job: str, work: Callable[[], str], started_by: str | None = None) -> JobOutcome:
        actor = job_actor(job)
        try:
            with self.lock_for(job):
                with self.store.session() as session:
                    run_id = session.start_job_run(
                        job, actor, self.instance_id, started_by, self.clock()
                    )
                token = current_run.set(run_id)
                try:
                    outcome = self._execute(job, work)
                finally:
                    current_run.reset(token)
                with self.store.session() as session:
                    session.finish_job_run(run_id, outcome.status, outcome.message, self.clock())
                return outcome
        except LockBusy:
            outcome = JobOutcome(JobStatus.SKIPPED, "another run of this job is in progress")
            with self.store.session() as session:
                now = self.clock()
                run_id = session.start_job_run(job, actor, self.instance_id, started_by, now)
                session.finish_job_run(run_id, outcome.status, outcome.message, now)
            return outcome

    @staticmethod
    def _execute(job: str, work: Callable[[], str]) -> JobOutcome:
        try:
            return JobOutcome(JobStatus.SUCCEEDED, redact(work()))
        except JobSkipped as exc:
            return JobOutcome(JobStatus.SKIPPED, redact(str(exc)))
        except JobFailed as exc:
            return JobOutcome(JobStatus.FAILED, redact(str(exc)))
        except Exception as exc:
            log.exception("job %s failed unexpectedly", job)
            return JobOutcome(
                JobStatus.FAILED, redact(f"internal error: {type(exc).__name__}: {exc}")
            )
