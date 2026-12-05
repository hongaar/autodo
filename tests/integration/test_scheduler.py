"""The in-process scheduler (CTR-006, JOB-001.c)."""

from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from autodo.adapters import processes
from autodo.adapters.scheduler import Scheduler
from autodo.core.jobs import INTERRUPTED, JobFailed
from autodo.core.scheduler import CATCH_UP_DELAY, INTERVALS
from autodo.instance import Instance
from autodo.ports.jobs import JOBS, JobRun, JobStatus
from tests.fixtures.instance import PASSWORD, Claimed, Clock, claim, reopen


def _runs(instance: Instance) -> list[JobRun]:
    with instance.store.session() as session:
        return session.list_job_runs()


def _scheduler(instance: Instance, clock: Clock, **kwargs: object) -> Scheduler:
    return Scheduler(
        lambda job, interrupted: instance.run_job(job, interrupted),
        instance.latest_starts,
        clock,
        ready=instance.ready,
        **kwargs,  # type: ignore[arg-type]
    )


@pytest.mark.spec("CTR-006.a")
def test_jobs_run_on_schedule(claimed: Claimed) -> None:
    instance, clock = claimed.instance, claimed.clock
    start = clock.now
    scheduler = _scheduler(instance, clock)

    assert scheduler.run_due() == list(INTERVALS)  # nothing has ever run; no mailbox here
    clock.advance(hours=23, minutes=59)
    assert scheduler.run_due() == []
    clock.now = start + INTERVALS["backup"]
    assert scheduler.run_due() == ["backup", "memory-update", "deadlines"]
    clock.now = start + INTERVALS["backup-check"]
    assert scheduler.run_due() == ["backup", "backup-check", "memory-update", "deadlines"]
    assert scheduler.run_due() == []

    runs = _runs(instance)
    assert [r.job for r in runs].count("backup") == 3
    assert [r.job for r in runs].count("backup-check") == 2
    for run in runs:
        assert run.actor == f"job:{run.job}"
        assert run.instance_id == instance.instance_id
        assert run.status in (JobStatus.SUCCEEDED, JobStatus.FAILED)


@pytest.mark.spec("CTR-006.a")
def test_intervals() -> None:
    assert {
        "backup": timedelta(hours=24),
        "backup-check": timedelta(days=7),
        "drill": timedelta(days=30),
        "memory-update": timedelta(hours=24),
        "deadlines": timedelta(hours=24),
    } == INTERVALS


@pytest.mark.spec("CTR-006.b")
def test_catch_up_after_a_stop_starts_after_the_login(claimed: Claimed) -> None:
    clock = claimed.clock
    now = clock.now
    latest: dict[str, datetime | None] = {
        "backup": now - timedelta(days=3),
        "drill": now - timedelta(days=10),
    }
    instance = reopen(claimed)
    started: list[str] = []
    scheduler = Scheduler(
        lambda job, _interrupted: started.append(job),
        lambda: latest,
        clock,
        tick=timedelta(hours=1),  # only the login may wake it in this test
        first_delay=timedelta(milliseconds=20),
        ready=instance.ready,
    )
    instance.on_unlock(scheduler.wake)
    scheduler.start()
    try:
        time.sleep(0.2)
        assert started == []  # locked: nothing is looked at
        began = time.monotonic()
        instance.login("alex", PASSWORD)
        deadline = time.monotonic() + 5
        while len(started) < 3 and time.monotonic() < deadline:
            time.sleep(0.01)
        assert time.monotonic() - began < 120
        time.sleep(0.2)
    finally:
        assert scheduler.stop(2)
        instance.close()
    assert sorted(started) == ["backup", "backup-check", "deadlines", "memory-update"]
    assert timedelta(minutes=2) > CATCH_UP_DELAY


@pytest.mark.spec("CTR-006.c")
def test_shutdown_interrupts_a_running_job(
    claimed: Claimed, monkeypatch: pytest.MonkeyPatch
) -> None:
    instance, clock = claimed.instance, claimed.clock

    def slow_backup() -> str:
        result = processes.run(["sleep", "30"])
        if result.returncode != 0:
            raise JobFailed(f"sleep exited {result.returncode}")
        return "done"

    monkeypatch.setattr(instance.backups, "work", lambda job: slow_backup)
    busy = threading.Event()
    started: list[str] = []

    def run_job(job: str, interrupted: object) -> object:
        started.append(job)
        busy.set()
        return instance.run_job(job, interrupted)  # type: ignore[arg-type]

    scheduler = Scheduler(
        run_job,
        lambda: {j: clock() for j in JOBS if j != "backup"},
        clock,
        first_delay=timedelta(0),
        terminate=processes.terminate_all,
        ready=instance.ready,
    )
    scheduler.start()
    assert busy.wait(5)
    time.sleep(0.2)  # let `sleep` start

    began = time.monotonic()
    assert scheduler.stop(8)
    assert time.monotonic() - began < 10
    assert started == ["backup"]
    assert [(r.job, r.status, r.message) for r in _runs(instance)] == [
        ("backup", JobStatus.FAILED, INTERRUPTED)
    ]
    assert not scheduler.alive()


@pytest.mark.spec("CTR-006.e", "JOB-001.c")
def test_nothing_runs_while_locked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    claimed = claim(tmp_path / "state")
    claimed.instance.run_job("backup")  # an earlier run, so `backup` can become overdue
    instance = reopen(claimed)
    clock = claimed.clock

    def no_processes(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("no program may run while the vault is locked")

    monkeypatch.setattr(processes, "run", no_processes)
    storage = instance.settings.storage.path
    snapshot = {
        p: p.read_bytes()
        for p in [*claimed.state.rglob("*"), *storage.rglob("*")]
        if p.is_file() and "lockout" not in p.name
    }
    scheduler = _scheduler(instance, clock)
    clock.advance(hours=26)
    assert scheduler.run_due() == []
    current = {
        p: p.read_bytes()
        for p in [*claimed.state.rglob("*"), *storage.rglob("*")]
        if p.is_file() and "lockout" not in p.name
    }
    assert current == snapshot

    monkeypatch.undo()
    instance.login("alex", PASSWORD)
    assert "backup" in scheduler.run_due()
    assert [r.job for r in _runs(instance)].count("backup") == 2
    instance.close()


def test_alive_reflects_the_thread() -> None:
    clock = Clock()
    scheduler = Scheduler(lambda *_: None, lambda: {}, clock, first_delay=timedelta(hours=1))
    assert not scheduler.alive()
    scheduler.start()
    assert scheduler.alive()
    assert scheduler.stop(2)
    assert not scheduler.alive()
