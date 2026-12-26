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
from autodo.settings import Kept
from tests.fixtures.cloud import fake_google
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
        intervals=instance.job_intervals,
        **kwargs,  # type: ignore[arg-type]
    )


def _connect(instance: Instance) -> None:
    instance.cloud.start("google_drive", "alex")
    while not instance.cloud.poll():
        pass


@pytest.mark.spec("CTR-006.a")
def test_jobs_run_on_schedule(claimed: Claimed) -> None:
    instance, clock = claimed.instance, claimed.clock
    _connect(instance)
    start = clock.now
    scheduler = _scheduler(instance, clock)

    assert scheduler.run_due() == ["sync", "memory-update", "deadlines"]
    clock.advance(minutes=59)
    assert scheduler.run_due() == []
    clock.now = start + timedelta(minutes=60)
    assert scheduler.run_due() == ["sync"]
    clock.now = start + INTERVALS["memory-update"]
    assert scheduler.run_due() == ["sync", "memory-update", "deadlines"]
    assert scheduler.run_due() == []

    runs = _runs(instance)
    assert [r.job for r in runs].count("sync") == 3
    assert "drill" not in {r.job for r in runs}
    for run in runs:
        assert run.actor == f"job:{run.job}"
        assert run.instance_id == instance.instance_id
        assert run.status in (JobStatus.SUCCEEDED, JobStatus.FAILED)


@pytest.mark.spec("CTR-006.a")
def test_intervals(claimed: Claimed) -> None:
    assert {
        "memory-update": timedelta(hours=24),
        "deadlines": timedelta(hours=24),
    } == INTERVALS
    assert "sync" not in claimed.instance.job_intervals()  # only while cloud storage is connected
    _connect(claimed.instance)
    assert claimed.instance.job_intervals()["sync"] == timedelta(minutes=60)


@pytest.mark.spec("STO-027.a")
def test_how_often_the_backup_runs_is_a_setting(claimed: Claimed) -> None:
    instance, clock = claimed.instance, claimed.clock
    _connect(instance)
    store = instance.setting_store
    store.set("alex", "backup.every_minutes", 120)
    for refused in (5, 2000):
        with pytest.raises(Kept):
            store.set("alex", "backup.every_minutes", refused)
    scheduler = _scheduler(instance, clock)
    assert "sync" in scheduler.run_due()
    clock.advance(minutes=119)
    assert scheduler.run_due() == []
    clock.advance(minutes=1)
    assert scheduler.run_due() == ["sync"]
    with instance.store.session() as session:
        [event] = session.list_events(0, 500, kind="setting.changed") or [
            e for e in session.list_events(0, 500) if e.code == "setting.changed"
        ]
    assert event.subject == "backup.every_minutes"


@pytest.mark.spec("CTR-006.b")
def test_catch_up_after_a_stop_starts_after_the_login(claimed: Claimed) -> None:
    clock = claimed.clock
    now = clock.now
    latest: dict[str, datetime | None] = {"sync": now - timedelta(days=3)}
    _connect(claimed.instance)
    instance = reopen(claimed)
    started: list[str] = []
    scheduler = Scheduler(
        lambda job, _interrupted: started.append(job),
        lambda: latest,
        clock,
        tick=timedelta(hours=1),  # only the login may wake it in this test
        first_delay=timedelta(milliseconds=20),
        ready=instance.ready,
        intervals=instance.job_intervals,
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
    assert sorted(started) == ["deadlines", "memory-update", "sync"]
    assert timedelta(minutes=2) > CATCH_UP_DELAY


@pytest.mark.spec("CTR-006.c")
def test_shutdown_interrupts_a_running_job(
    claimed: Claimed, monkeypatch: pytest.MonkeyPatch
) -> None:
    instance, clock = claimed.instance, claimed.clock

    def slow_sync() -> str:
        result = processes.run(["sleep", "30"])
        if result.returncode != 0:
            raise JobFailed(f"sleep exited {result.returncode}")
        return "done"

    _connect(instance)
    monkeypatch.setattr(instance.cloud, "work", lambda job, interrupted: slow_sync)
    busy = threading.Event()
    started: list[str] = []

    def run_job(job: str, interrupted: object) -> object:
        started.append(job)
        busy.set()
        return instance.run_job(job, interrupted)  # type: ignore[arg-type]

    scheduler = Scheduler(
        run_job,
        lambda: {j: clock() for j in JOBS if j != "sync"},
        clock,
        first_delay=timedelta(0),
        terminate=processes.terminate_all,
        ready=instance.ready,
        intervals=instance.job_intervals,
    )
    scheduler.start()
    assert busy.wait(5)
    time.sleep(0.2)  # let `sleep` start

    began = time.monotonic()
    assert scheduler.stop(8)
    assert time.monotonic() - began < 10
    assert started == ["sync"]
    assert [(r.job, r.status, r.message) for r in _runs(instance)] == [
        ("sync", JobStatus.FAILED, INTERRUPTED)
    ]
    assert not scheduler.alive()


@pytest.mark.spec("CTR-006.e", "JOB-001.c")
def test_nothing_runs_while_locked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    claimed = claim(tmp_path / "state")
    _connect(claimed.instance)
    claimed.instance.run_job("sync")  # an earlier run, so `sync` can become overdue
    instance = reopen(claimed)
    google = fake_google(instance)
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
    assert google.requests == []  # no cloud storage call either

    monkeypatch.undo()
    instance.login("alex", PASSWORD)
    assert "sync" in scheduler.run_due()
    assert [r.job for r in _runs(instance)].count("sync") == 2
    instance.close()


def test_alive_reflects_the_thread() -> None:
    clock = Clock()
    scheduler = Scheduler(lambda *_: None, lambda: {}, clock, first_delay=timedelta(hours=1))
    assert not scheduler.alive()
    scheduler.start()
    assert scheduler.alive()
    assert scheduler.stop(2)
    assert not scheduler.alive()
