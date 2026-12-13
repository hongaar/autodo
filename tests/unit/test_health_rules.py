"""Health rules as pure functions (HLT-004, HLT-006, HLT-008)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from autodo.core import health
from autodo.core.health import HealthReport, SpaceReading, Status, StorageObservation
from autodo.ports.jobs import JobHistory, JobRun, JobStatus
from autodo.ports.lease import SINGLE_INSTANCE_TEXT

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
GIB = 1024**3


def _run(job: str, status: JobStatus, ago: timedelta, message: str = "") -> JobRun:
    at = NOW - ago
    return JobRun(1, job, f"job:{job}", "1" * 32, None, at, at, status, message)


def _history(*runs: JobRun) -> JobHistory:
    latest = runs[-1] if runs else None
    success = next((r for r in reversed(runs) if r.status is JobStatus.SUCCEEDED), None)
    return JobHistory(latest, success)


def _fresh() -> dict[str, JobHistory]:
    return {
        "sync": _history(_run("sync", JobStatus.SUCCEEDED, timedelta(minutes=20))),
        "mail-sweep": _history(_run("mail-sweep", JobStatus.SUCCEEDED, timedelta(minutes=5))),
    }


@pytest.mark.spec("HLT-004.a")
def test_not_connected_or_stale_fails() -> None:
    result = health.cloud_storage(False, _fresh(), NOW)
    assert result.name == "cloud-storage"
    assert result.status is Status.FAIL
    assert "no cloud storage is connected" in result.summary
    assert "Connections" in result.hint

    stale = {
        **_fresh(),
        "sync": _history(_run("sync", JobStatus.SUCCEEDED, timedelta(hours=50))),
    }
    result = health.cloud_storage(True, stale, NOW)
    assert result.status is Status.FAIL
    assert "2026-11-29 07:00 UTC, 50 hours ago" in result.summary

    result = health.cloud_storage(True, {"mail-sweep": _fresh()["mail-sweep"]}, NOW)
    assert result.status is Status.FAIL
    assert "nothing has been synced yet" in result.summary


@pytest.mark.spec("JOB-004.c")
def test_a_removed_jobs_old_failure_does_not_warn() -> None:
    histories = {
        **_fresh(),
        "drill": _history(
            _run("drill", JobStatus.FAILED, timedelta(days=1), "object objects/aa/x is missing")
        ),
    }
    assert health.jobs(histories).status is Status.OK
    assert health.cloud_storage(True, histories, NOW).status is Status.OK


@pytest.mark.spec("HLT-004.c")
def test_failed_job_warns_naming_only_that_job() -> None:
    histories = {
        **_fresh(),
        "mail-sweep": _history(
            _run("mail-sweep", JobStatus.FAILED, timedelta(minutes=5), "login failed")
        ),
        "inbox-sweep": _history(_run("inbox-sweep", JobStatus.SUCCEEDED, timedelta(minutes=5))),
    }
    result = health.jobs(histories)
    assert result.status is Status.WARN
    assert result.summary == (
        "latest run failed: mail-sweep; see the changes in This installation for what happened"
    )
    assert "login failed" not in result.summary  # the message is in the jobs list (HLT-013)
    assert result.hint == (
        "fix the cause shown in This installation; the job runs again on its own"
    )
    for other in ("inbox-sweep", "sync"):
        assert other not in result.summary


@pytest.mark.spec("HLT-004.d")
def test_all_fresh_is_ok() -> None:
    assert health.cloud_storage(True, _fresh(), NOW).status is Status.OK
    assert health.jobs(_fresh()).status is Status.OK


def _space(path: str, free_gib: float, total_gib: float) -> SpaceReading:
    return SpaceReading(Path(path), int(free_gib * GIB), int(total_gib * GIB))


@pytest.mark.spec("HLT-006.a")
def test_nearly_full_fails() -> None:
    result = health.disk_space([_space("/state", 500, 1000), _space("/backup", 1.5, 500)])
    assert result.status is Status.FAIL
    assert result.summary == "/backup: 1.5 GiB free (0%)"
    assert result.hint


@pytest.mark.spec("HLT-006.b")
@pytest.mark.parametrize(("free", "total"), [(9, 50), (40, 500)])
def test_running_low_warns(free: float, total: float) -> None:
    result = health.disk_space([_space("/state", 500, 1000), _space("/backup", free, total)])
    assert result.status is Status.WARN
    assert result.summary.startswith("/backup: ")
    assert "/state" not in result.summary


@pytest.mark.spec("HLT-006.c")
def test_enough_space_is_ok_and_lists_every_path() -> None:
    result = health.disk_space([_space("/state", 500, 1000), _space("/backup", 100, 500)])
    assert result.status is Status.OK
    assert "/state: 500.0 GiB free (50%)" in result.summary
    assert "/backup: 100.0 GiB free (20%)" in result.summary


@pytest.mark.spec("HLT-008.a")
def test_healthy_storage_names_driver_folder_and_lease() -> None:
    result = health.storage(StorageObservation("local_dir", "/state/storage", SINGLE_INSTANCE_TEXT))
    assert result.status is Status.OK
    assert "local_dir" in result.summary and "/state/storage" in result.summary
    assert "this instance holds the write lease" in result.summary


@pytest.mark.spec("HLT-008.b")
def test_broken_storage_fails_naming_the_cause() -> None:
    result = health.storage(
        StorageObservation("local_dir", "/state/storage", SINGLE_INSTANCE_TEXT, "read-only")
    )
    assert result.status is Status.FAIL
    assert "read-only" in result.summary


def test_report_status() -> None:
    results = (
        health.CheckResult("a", Status.OK, ""),
        health.CheckResult("b", Status.WARN, ""),
        health.CheckResult("c", Status.FAIL, ""),
    )
    report = HealthReport(results, NOW)
    assert report.failed and report.status is Status.FAIL
    assert HealthReport(results[:1], NOW).status is Status.OK


EXPIRED = "the Google sign-in has expired; sign in again (Connections)"


@pytest.mark.spec("HLT-013.a")
def test_checks_point_to_the_failed_sync() -> None:
    histories = {
        "sync": _history(_run("sync", JobStatus.FAILED, timedelta(minutes=5), EXPIRED)),
        "search-embed": _history(
            _run("search-embed", JobStatus.FAILED, timedelta(minutes=4), EXPIRED)
        ),
        "drill": _history(
            _run("drill", JobStatus.FAILED, timedelta(days=1), "a synthetic failure")
        ),
    }
    assert "drill" not in health.jobs(histories).summary
    cloud = health.cloud_storage(True, histories, NOW)
    assert cloud.status is Status.FAIL
    assert cloud.summary == (
        "nothing has been synced yet; the latest backup to cloud storage failed"
    )
    assert cloud.hint == ""
    obs = StorageObservation("local_dir", "/state", "single", EXPIRED, True, same_as_sync=True)
    storage = health.storage(obs)
    assert storage.status is Status.FAIL and storage.hint == ""
    assert EXPIRED not in storage.summary and health.SEE_SYNC in storage.summary
    alone = health.storage(StorageObservation("local_dir", "/state", "single", EXPIRED, True))
    assert alone.hint == "sign in again under Connections in the Back office"


@pytest.mark.spec("HLT-013.b")
def test_failing_checks_that_a_warning_already_shows() -> None:
    from autodo.core.generations import Warning

    cloud = health.CheckResult("cloud-storage", Status.FAIL, "nothing has been synced yet")
    storage = health.CheckResult("storage", Status.FAIL, f"stored in /state (local_dir): {EXPIRED}")
    disk = health.CheckResult("disk-space", Status.FAIL, "/state: 1.0 GiB free (1%)")
    sync = Warning("job", f"Job sync failed at x: {EXPIRED}", "sync", EXPIRED)
    assert health.unlisted([cloud, storage, disk], [sync]) == [disk]
    assert health.unlisted([cloud, storage], []) == [cloud, storage]
    assert health.unlisted([cloud], [Warning("sync", "Nothing has been synced")]) == []


# ── mail connections (HLT-010) ──────────────────────────────────────────────
@pytest.mark.spec("HLT-010.a")
def test_a_healthy_and_a_failing_connection() -> None:
    home = health.Mailbox("home-mail", "reachable", NOW - timedelta(minutes=10))
    work = health.Mailbox("work-mail", "login failed", NOW - timedelta(days=1))
    result = health.mail([home, work], NOW)
    assert result.status is Status.WARN
    assert result.summary == "work-mail: login failed"
    assert "home-mail" not in result.summary and "Connections" in result.hint
    assert health.mail([home], NOW).status is Status.OK


@pytest.mark.spec("HLT-010.b")
def test_a_connection_that_is_behind() -> None:
    swept = NOW - timedelta(hours=3)
    result = health.mail([health.Mailbox("home-mail", "reachable", swept)], NOW)
    assert result.status is Status.WARN
    assert result.summary == (
        f"home-mail is behind, no successful check since {swept:%Y-%m-%d %H:%M} UTC"
    )
