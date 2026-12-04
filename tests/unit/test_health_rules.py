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
        "backup": _history(_run("backup", JobStatus.SUCCEEDED, timedelta(hours=3))),
        "backup-check": _history(_run("backup-check", JobStatus.SUCCEEDED, timedelta(days=2))),
        "drill": _history(_run("drill", JobStatus.SUCCEEDED, timedelta(days=4))),
    }


@pytest.mark.spec("HLT-004.a")
def test_backup_not_configured_or_stale_fails() -> None:
    result = health.backups(False, _fresh(), NOW)
    assert result.status is Status.FAIL
    assert "no backup target is set" in result.summary
    assert "/settings/backups" in result.hint

    stale = {
        **_fresh(),
        "backup": _history(_run("backup", JobStatus.SUCCEEDED, timedelta(hours=50))),
    }
    result = health.backups(True, stale, NOW)
    assert result.status is Status.FAIL
    assert "2026-11-29 07:00 UTC, 50 hours ago" in result.summary

    result = health.backups(True, {"drill": _fresh()["drill"]}, NOW)
    assert result.status is Status.FAIL
    assert "no backup has ever succeeded" in result.summary


@pytest.mark.spec("HLT-004.b")
def test_drill_failed_fails_and_overdue_warns() -> None:
    failed = {
        **_fresh(),
        "drill": _history(
            _run("drill", JobStatus.SUCCEEDED, timedelta(days=3)),
            _run("drill", JobStatus.FAILED, timedelta(days=1), "pack damaged"),
        ),
    }
    result = health.backups(True, failed, NOW)
    assert result.status is Status.FAIL
    assert "drill failed" in result.summary and "pack damaged" in result.summary
    assert "start the drill" in result.hint and "health page" in result.hint

    overdue = {
        **_fresh(),
        "drill": _history(_run("drill", JobStatus.SUCCEEDED, timedelta(days=40))),
    }
    result = health.backups(True, overdue, NOW)
    assert result.status is Status.WARN
    assert "no restore drill succeeded in the last 35 days" in result.summary
    assert "start the drill" in result.hint


@pytest.mark.spec("HLT-004.c")
def test_failed_job_warns_naming_only_that_job() -> None:
    histories = {
        **_fresh(),
        "backup-check": _history(
            _run("backup-check", JobStatus.FAILED, timedelta(minutes=5), "repository unreachable")
        ),
    }
    result = health.jobs(histories)
    assert result.status is Status.WARN
    assert result.summary == "backup-check failed at 2026-12-01 08:55 UTC: repository unreachable"
    assert "backup-check" in result.hint
    for other in ("drill",):
        assert other not in result.summary


@pytest.mark.spec("HLT-004.d")
def test_all_fresh_is_ok() -> None:
    assert health.backups(True, _fresh(), NOW).status is Status.OK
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


def test_report_counts_and_indicator() -> None:
    results = (
        health.CheckResult("a", Status.OK, ""),
        health.CheckResult("b", Status.WARN, ""),
        health.CheckResult("c", Status.FAIL, ""),
    )
    report = HealthReport(results, NOW)
    assert report.failed and report.status is Status.FAIL
    assert report.counts_text == "1 ok, 1 warning, 1 failure"
    assert report.indicator == "1 warning, 1 failure"
    assert HealthReport(results[:1], NOW).indicator == "OK"
