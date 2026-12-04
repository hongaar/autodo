"""Manifests, restore comparison and staleness (backup-restore, scheduler-jobs)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from autodo.core.backup import Manifest, Observed, compare, manifest_id, warnings
from autodo.ports.jobs import JobHistory, JobRun, JobStatus

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
SHA = "a" * 64


def _manifest() -> Manifest:
    return Manifest(
        id=manifest_id(NOW),
        created_at=NOW,
        app_version="0.0.0",
        instance_id="1" * 32,
        vault_id="2" * 32,
        state_dir="/state",
        storage_dir="/state/storage",
        database_sha256=SHA,
        row_counts={"app_user": 2, "audit_event": 40},
        objects={"objects/ab/abcd": "abcd", "objects/cd/cdef": "cdef"},
    )


def _observed(**changes: object) -> Observed:
    values: dict[str, object] = {
        "integrity": "ok",
        "database_sha256": SHA,
        "row_counts": {"app_user": 2, "audit_event": 40},
        "objects": {"objects/ab/abcd": "abcd", "objects/cd/cdef": "cdef"},
    }
    values.update(changes)
    return Observed(**values)  # type: ignore[arg-type]


def test_manifest_round_trips_through_json() -> None:
    manifest = _manifest()
    assert Manifest.from_json(manifest.to_json()) == manifest
    assert manifest.id == "20261210T120000Z"


def test_matching_restore_has_no_differences() -> None:
    assert compare(_manifest(), _observed()) == []


@pytest.mark.spec("BAK-005.b")
@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        (
            {"objects": {"objects/ab/abcd": "abcd", "objects/cd/cdef": None}},
            "object objects/cd/cdef is missing or does not decrypt",
        ),
        (
            {"objects": {"objects/ab/abcd": "ffff", "objects/cd/cdef": "cdef"}},
            "object objects/ab/abcd does not match",
        ),
        (
            {"row_counts": {"app_user": 2, "audit_event": 39}},
            "table audit_event: manifest has 40 rows, restore has 39",
        ),
        ({"integrity": "row 3 missing from index"}, "database integrity check failed"),
        ({"database_sha256": "b" * 64}, "does not match the sha256"),
        ({"database_sha256": None}, "database copy is missing"),
    ],
)
def test_each_difference_is_reported(changes: dict[str, object], expected: str) -> None:
    problems = compare(_manifest(), _observed(**changes))
    assert any(expected in p for p in problems), problems


def _run(job: str, status: JobStatus, ago: timedelta, message: str = "") -> JobRun:
    at = NOW - ago
    return JobRun(1, job, f"job:{job}", "1" * 32, None, at, at, status, message)


def _fresh() -> dict[str, JobHistory]:
    backup = _run("backup", JobStatus.SUCCEEDED, timedelta(hours=3))
    drill = _run("drill", JobStatus.SUCCEEDED, timedelta(days=10))
    return {"backup": JobHistory(backup, backup), "drill": JobHistory(drill, drill)}


@pytest.mark.spec("BAK-007.a")
def test_backup_too_old_or_missing() -> None:
    assert [w.text for w in warnings({}, NOW) if w.kind == "backup"] == [
        "No backup has ever succeeded."
    ]
    old = _run("backup", JobStatus.SUCCEEDED, timedelta(hours=49))
    histories = {**_fresh(), "backup": JobHistory(old, old)}
    (warning,) = [w for w in warnings(histories, NOW) if w.kind == "backup"]
    assert warning.text == "The last successful backup was at 2026-12-08 11:00 UTC, 49 hours ago."


@pytest.mark.spec("BAK-007.b")
def test_drill_failed_or_overdue() -> None:
    overdue = _run("drill", JobStatus.SUCCEEDED, timedelta(days=36))
    texts = [w.text for w in warnings({**_fresh(), "drill": JobHistory(overdue, overdue)}, NOW)]
    assert any("No restore drill succeeded in the last 35 days" in t for t in texts)

    ok = _run("drill", JobStatus.SUCCEEDED, timedelta(days=5))
    failed = _run("drill", JobStatus.FAILED, timedelta(days=1), "restic check failed")
    texts = [w.text for w in warnings({**_fresh(), "drill": JobHistory(failed, ok)}, NOW)]
    assert texts == ["Job drill failed at 2026-12-09 12:00 UTC: restic check failed"]


@pytest.mark.spec("BAK-007.c")
def test_everything_fresh_means_no_warnings() -> None:
    assert warnings(_fresh(), NOW) == []
    edge = _run("backup", JobStatus.SUCCEEDED, timedelta(hours=48))
    assert warnings({**_fresh(), "backup": JobHistory(edge, edge)}, NOW) == []


@pytest.mark.spec("JOB-004.a")
def test_failed_jobs_are_named() -> None:
    failed = _run("backup-check", JobStatus.FAILED, timedelta(minutes=5), "repository unreachable")
    texts = [w.text for w in warnings({**_fresh(), "backup-check": JobHistory(failed, None)}, NOW)]
    assert texts == ["Job backup-check failed at 2026-12-10 11:55 UTC: repository unreachable"]
