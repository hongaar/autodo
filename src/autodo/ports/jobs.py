"""Job runs (spec platform/scheduler-jobs)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol

JOBS = (
    "sync",
    "memory-update",
    "mail-sweep",
    "inbox-sweep",
    "deadlines",
    "fx-rates-fetch",
    "release-check",
    "search-reindex",
    "search-embed",
    "paper-copy",
)

RETIRED_JOBS = frozenset({"backup", "backup-check", "drill", "restore-drill"})
"""Jobs autodo no longer runs. Their old runs stay recorded but raise no warning (JOB-004.c)."""


class JobStatus(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass(frozen=True, slots=True)
class JobRun:
    id: int
    job: str
    actor: str
    instance_id: str
    started_by: str | None
    """The user who started the run by hand, or ``None`` for the scheduler."""
    started_at: datetime
    finished_at: datetime | None
    status: JobStatus
    message: str


@dataclass(frozen=True, slots=True)
class JobHistory:
    """The latest finished run of a job, its latest successful run, and a run in progress."""

    latest: JobRun | None
    last_success: JobRun | None
    running: JobRun | None = None
    latest_start: datetime | None = None
    """When the newest run of any status started; intervals count from here (CTR-006)."""


class JobSession(Protocol):
    def start_job_run(
        self, job: str, actor: str, instance_id: str, started_by: str | None, at: datetime
    ) -> int: ...
    def finish_job_run(
        self, run_id: int, status: JobStatus, message: str, at: datetime
    ) -> None: ...
    def abandon_running_runs(self, message: str, at: datetime) -> int: ...
    def job_histories(self) -> dict[str, JobHistory]: ...
    def list_job_runs(self) -> list[JobRun]: ...
