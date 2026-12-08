"""The write lease's pure rules: claims, liveness, descent and forks (platform/shared-data)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from autodo.core import lease
from autodo.core.generations import GenerationId, Manifest, cleanup
from autodo.core.lease import LeaseRecord, State

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
A = "a" * 32
B = "b" * 32


def record(
    instance: str, state: State, claimed: timedelta | None, beat: timedelta = timedelta()
) -> LeaseRecord:
    return LeaseRecord(
        instance_id=instance,
        state=state,
        heartbeat=NOW - beat,
        user="alex",
        machine="alex-laptop",
        claimed_at=None if claimed is None else NOW - claimed,
    )


def test_a_lease_record_round_trips() -> None:
    found = record(A, State.HELD, timedelta(minutes=3))
    found = LeaseRecord(**{**found.__dict__, "handover_requested_at": NOW, "handover_by": "sam"})
    assert LeaseRecord.from_json(found.to_json()) == found
    assert lease.instance_of(lease.lease_file(A)) == A
    assert lease.instance_of(f"instances/{A}/instance.json.enc") is None


@pytest.mark.spec("SHR-002.b")
def test_the_earlier_claim_wins() -> None:
    first = record(A, State.CLAIMING, timedelta(seconds=40))
    second = record(B, State.CLAIMING, timedelta(seconds=35))
    assert lease.wins(first, [second], NOW)
    assert not lease.wins(second, [first], NOW)


@pytest.mark.spec("SHR-002.b")
def test_a_tie_goes_to_the_lower_instance_id() -> None:
    first = record(A, State.CLAIMING, timedelta(seconds=40))
    second = record(B, State.CLAIMING, timedelta(seconds=40))
    assert lease.wins(first, [second], NOW)
    assert not lease.wins(second, [first], NOW)


@pytest.mark.spec("SHR-002.a", "SHR-006.a")
def test_a_live_holder_blocks_a_claim_and_a_stale_one_does_not() -> None:
    mine = record(B, State.CLAIMING, timedelta(seconds=31))
    live_holder = record(A, State.HELD, timedelta(hours=1), beat=timedelta(minutes=1))
    stale_holder = record(A, State.HELD, timedelta(hours=1), beat=timedelta(minutes=11))
    assert not lease.wins(mine, [live_holder], NOW)
    assert lease.wins(mine, [stale_holder], NOW)
    assert lease.settled(mine, NOW)
    assert not lease.settled(record(B, State.CLAIMING, timedelta(seconds=29)), NOW)


def test_the_holder_is_the_live_one() -> None:
    old = record(A, State.HELD, timedelta(hours=2), beat=timedelta(hours=1))
    new = record(B, State.HELD, timedelta(minutes=5))
    assert lease.holder([old, new], NOW) == new
    assert lease.holder([old], NOW) == old
    assert lease.holder([record(A, State.READING, None)], NOW) is None
    assert lease.taken_over(old, [new]) == new
    assert lease.taken_over(new, [old]) is None


@pytest.mark.spec("SHR-005.b")
def test_a_handover_request_lapses_after_an_hour() -> None:
    asked = LeaseRecord(B, State.READING, NOW, "sam", "sam-laptop", None, NOW, "sam")
    assert asked.handover_pending(NOW + timedelta(minutes=59))
    assert not asked.handover_pending(NOW + timedelta(hours=1))


# ── descent and forks (SHR-007, SHR-008) ────────────────────────────────────
@pytest.mark.spec("SHR-007.b")
@given(st.lists(st.sampled_from([A, B]), min_size=1, max_size=12))
def test_descent_survives_retention(publishers: list[str]) -> None:
    """Generations published alternately; only each instance's newest is kept. The vectors in
    the two kept manifests still say which descends from which."""
    newest: dict[str, dict[str, int]] = {}
    seqs = {A: 0, B: 0}
    current: dict[str, int] = {}
    order: list[str] = []
    for publisher in publishers:
        seqs[publisher] += 1
        current = lease.merged(current, {publisher: seqs[publisher]})
        newest[publisher] = dict(current)
        order.append(publisher)
    last = order[-1]
    for instance, vector in newest.items():
        assert lease.descends(newest[last], vector)
        if instance != last:
            assert not lease.descends(vector, newest[last])
    assert lease.heads(newest) == [last]


@pytest.mark.spec("SHR-008.a")
def test_two_branches_from_one_parent_are_a_fork() -> None:
    parent = {A: 4}
    taken_over = lease.merged(parent, {B: 1})
    kept_working = lease.merged(parent, {A: 5})
    assert sorted(lease.heads({"sam": taken_over, "alex": kept_working})) == ["alex", "sam"]
    resolved = lease.merged(taken_over, kept_working, {B: 2})
    assert lease.heads({"sam": resolved, "alex": kept_working}) == ["sam"]


def test_a_version_2_manifest_reads_as_its_own_generation() -> None:
    text = (
        '{"version": 2, "id": "instances/' + A + '/generations/0000000007-root", '
        '"created_at": "2026-12-01T09:00:00+00:00", "app_version": "0", "instance_id": "' + A + '",'
        ' "vault_id": "v", "database_sha256": "", "content_sha256": "", "row_counts": {},'
        ' "objects": {}}'
    )
    assert Manifest.from_json(text).vector == {A: 7}


@pytest.mark.spec("STO-009.b")
def test_cleanup_keeps_objects_other_instances_list() -> None:
    kept_id = GenerationId(A, 3)
    kept = Manifest(kept_id.stem, NOW, "0", A, "v", "", "", {}, {"objects/aa/1": "x"})
    names = [
        "objects/aa/1",
        "objects/bb/2",
        "objects/cc/3",
        *GenerationId(B, 9).names(),
        *GenerationId(A, 2).names(),
        *kept_id.names(),
    ]
    plan = cleanup(names, A, kept, kept_id, [], also_listed=["objects/bb/2"])
    assert plan.objects == ("objects/cc/3",)
    assert set(plan.generations) == set(GenerationId(A, 2).names())
