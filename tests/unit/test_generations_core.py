"""Generation names, manifests, verification, retention and staleness (storage-backends)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from autodo.core import generations
from autodo.core.generations import (
    GenerationId,
    Manifest,
    Observed,
    cleanup,
    compare,
    complete,
    next_generation,
    warnings,
)
from autodo.ports.jobs import JobHistory, JobRun, JobStatus

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
SHA = "a" * 64
ME = "1" * 32
OTHER = "3" * 32


def _manifest(objects: dict[str, str] | None = None) -> Manifest:
    return Manifest(
        id=GenerationId(ME, 1).stem,
        created_at=NOW,
        app_version="0.0.0",
        instance_id=ME,
        vault_id="2" * 32,
        database_sha256=SHA,
        content_sha256="c" * 64,
        row_counts={"app_user": 2, "audit_event": 40},
        objects=objects or {"objects/ab/abcd": "abcd", "objects/cd/cdef": "cdef"},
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


def test_generation_names_parse_back() -> None:
    gen = GenerationId(ME, 3, GenerationId(ME, 2).token)
    assert gen.database == f"instances/{ME}/generations/0000000003-{ME}.0000000002.db.enc"
    for name in gen.names():
        parsed = generations.parse(name)
        assert parsed is not None and parsed[0] == gen
    assert generations.parse("objects/ab/abcd") is None
    assert generations.parse(f"instances/{ME}/generations/x.db.enc") is None


@pytest.mark.spec("STO-008.c")
def test_only_generations_with_a_manifest_count() -> None:
    one, two = GenerationId(ME, 1), GenerationId(ME, 2, GenerationId(ME, 1).token)
    names = [*one.names(), two.database]  # generation 2 lost its manifest upload
    assert complete(names) == [one]
    assert generations.newest(names, ME) == one
    following = next_generation(names, ME)
    assert following.seq == 3 and following.parent == one.token


def test_matching_copy_has_no_differences() -> None:
    assert compare(_manifest(), _observed()) == []


@pytest.mark.spec("STO-010.b")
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
            "table audit_event: manifest has 40 rows, copy has 39",
        ),
        ({"integrity": "row 3 missing from index"}, "database integrity check failed"),
        ({"database_sha256": "b" * 64}, "does not match the sha256"),
        ({"database_sha256": None}, "database copy is missing"),
    ],
)
def test_each_difference_is_reported(changes: dict[str, object], expected: str) -> None:
    problems = compare(_manifest(), _observed(**changes))
    assert any(expected in p for p in problems), problems


@pytest.mark.spec("STO-009.a")
def test_cleanup_keeps_only_the_new_generation_and_what_it_or_the_store_needs() -> None:
    old1, old2 = GenerationId(ME, 1), GenerationId(ME, 2, GenerationId(ME, 1).token)
    partial = GenerationId(ME, 4, GenerationId(ME, 3).token)
    new = GenerationId(ME, 3, old2.token)
    theirs = GenerationId(OTHER, 7)
    names = [
        *old1.names(),
        *old2.names(),
        *new.names(),
        partial.database,
        *theirs.names(),
        "objects/aa/only-old",
        "objects/bb/listed",
        "objects/cc/still-local",
        "vault.json",
        "inbox/x",
    ]
    manifest = _manifest({"objects/bb/listed": "b"})
    plan = cleanup(names, ME, manifest, new, local_objects=["objects/cc/still-local"])
    assert set(plan.generations) == {*old1.names(), *old2.names(), partial.database}
    assert plan.objects == ("objects/aa/only-old",)


def _run(job: str, status: JobStatus, ago: timedelta, message: str = "") -> JobRun:
    at = NOW - ago
    return JobRun(1, job, f"job:{job}", ME, None, at, at, status, message)


def _fresh() -> dict[str, JobHistory]:
    synced = _run("sync", JobStatus.SUCCEEDED, timedelta(minutes=20))
    swept = _run("inbox-sweep", JobStatus.SUCCEEDED, timedelta(minutes=5))
    return {"sync": JobHistory(synced, synced), "inbox-sweep": JobHistory(swept, swept)}


def test_no_cloud_storage_is_warned_first() -> None:
    (first, *_) = warnings({}, NOW, connected=False)
    assert first.kind == "cloud"
    assert "only on this computer" in first.text


@pytest.mark.spec("STO-012.a")
def test_sync_too_old_or_missing() -> None:
    texts = [w.text for w in warnings({}, NOW, connected=True) if w.kind == "sync"]
    assert texts == ["Nothing has been synced to cloud storage yet."]
    old = _run("sync", JobStatus.SUCCEEDED, timedelta(hours=49))
    histories = {**_fresh(), "sync": JobHistory(old, old)}
    (warning,) = [w for w in warnings(histories, NOW, connected=True) if w.kind == "sync"]
    assert warning.text == (
        "The last successful sync to cloud storage was at 2026-12-08 11:00 UTC, 49 hours ago."
    )


@pytest.mark.spec("JOB-004.c")
@pytest.mark.parametrize("job", ["backup", "drill", "ingest"])
def test_a_removed_jobs_old_failure_is_not_warned(job: str) -> None:
    failed = _run(job, JobStatus.FAILED, timedelta(days=1), "object missing")
    assert warnings({**_fresh(), job: JobHistory(failed, None)}, NOW, connected=True) == []


def test_everything_fresh_means_no_warnings() -> None:
    assert warnings(_fresh(), NOW, connected=True) == []
    edge = _run("sync", JobStatus.SUCCEEDED, timedelta(hours=48))
    assert warnings({**_fresh(), "sync": JobHistory(edge, edge)}, NOW, connected=True) == []


@pytest.mark.spec("JOB-004.a")
def test_failed_jobs_are_named() -> None:
    failed = _run("deadlines", JobStatus.FAILED, timedelta(minutes=5), "inbox unreadable")
    found = warnings({**_fresh(), "deadlines": JobHistory(failed, None)}, NOW, connected=True)
    assert [w.text for w in found] == [
        "Job deadlines failed at 2026-12-10 11:55 UTC: inbox unreadable"
    ]
    assert not any(w.job == "sync" for w in found)


@pytest.mark.spec("JOB-006.a")
def test_one_failing_sync_is_one_warning() -> None:
    message = "the cloud folder can't be reached: " + "synthetic detail " * 15
    sync = _run("sync", JobStatus.FAILED, timedelta(minutes=3), message)
    embed = _run("search-embed", JobStatus.FAILED, timedelta(minutes=5), message)
    other = _run("deadlines", JobStatus.FAILED, timedelta(minutes=5), "inbox unreadable")
    histories = {
        "sync": JobHistory(sync, None),
        "search-embed": JobHistory(embed, None),
        "deadlines": JobHistory(other, None),
    }
    found = warnings(histories, NOW, connected=True)
    assert [(w.kind, w.job, w.also) for w in found] == [
        ("job", "sync", ("search-embed",)),  # no "nothing synced yet" next to it
        ("job", "deadlines", ()),
    ]
    assert found[0].message == message
