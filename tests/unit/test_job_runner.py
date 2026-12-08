"""The job runner on a real database (JOB-001, JOB-002, USR-006.b)."""

from __future__ import annotations

import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import pytest

from autodo.adapters.sqlite.store import SqliteStore
from autodo.core.jobs import JobFailed, JobRunner, LockBusy
from autodo.ports.jobs import JobStatus

NOW = datetime(2026, 12, 1, 3, 0, tzinfo=UTC)
INSTANCE = "0123456789abcdef0123456789abcdef"


@contextmanager
def _free(_job: str) -> Iterator[None]:
    yield


@contextmanager
def _busy(_job: str) -> Iterator[None]:
    raise LockBusy
    yield  # pragma: no cover


def _runner(tmp_path: Path, lock: object = _free) -> tuple[JobRunner, SqliteStore]:
    store = SqliteStore.open(tmp_path / "db" / "autodo.db", secrets.token_bytes(32))
    return JobRunner(store, INSTANCE, lock, lambda: NOW), store  # type: ignore[arg-type]


@pytest.mark.spec("JOB-001.a", "USR-006.b")
def test_success_is_recorded(tmp_path: Path) -> None:
    runner, store = _runner(tmp_path)
    outcome = runner.run("sync", lambda: "published generation 1")
    assert (outcome.status, outcome.message) == (JobStatus.SUCCEEDED, "published generation 1")
    runner.run("inbox-sweep", lambda: "nothing new", started_by="user:alex")
    with store.session() as s:
        synced, swept = s.list_job_runs()
    assert (synced.job, synced.actor, synced.instance_id, synced.started_by) == (
        "sync",
        "job:sync",
        INSTANCE,
        None,
    )
    assert (synced.status, synced.finished_at) == (JobStatus.SUCCEEDED, NOW)
    assert (swept.actor, swept.started_by) == ("job:inbox-sweep", "user:alex")


@pytest.mark.spec("JOB-001.b")
def test_failure_is_recorded(tmp_path: Path) -> None:
    def work() -> str:
        raise JobFailed("Google Drive could not be reached")

    runner, store = _runner(tmp_path)
    outcome = runner.run("sync", work)
    assert outcome.status is JobStatus.FAILED
    with store.session() as s:
        (run,) = s.list_job_runs()
    assert run.message == "Google Drive could not be reached"


def test_unexpected_errors_fail_the_run(tmp_path: Path) -> None:
    def work() -> str:
        raise ZeroDivisionError("division by zero")

    runner, _ = _runner(tmp_path)
    outcome = runner.run("inbox-sweep", work)
    assert outcome.status is JobStatus.FAILED
    assert outcome.message == "internal error: ZeroDivisionError: division by zero"


@pytest.mark.spec("JOB-002.a")
def test_busy_lock_skips_the_run(tmp_path: Path) -> None:
    ran: list[bool] = []
    runner, store = _runner(tmp_path, _busy)
    outcome = runner.run("sync", lambda: str(ran.append(True)), started_by="user:alex")
    assert outcome.status is JobStatus.SKIPPED
    assert ran == []
    with store.session() as s:
        (run,) = s.list_job_runs()
        assert s.job_histories() == {}
    assert run.message == "another run of this job is in progress"
    assert run.started_by == "user:alex"
