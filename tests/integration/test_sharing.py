"""The write lease, the read-only view, handover, takeover and forks (platform/shared-data).

Two instances share one vault through an in-memory fake of Google Drive; one clock moves time for
both, and the tests run the lease loop's steps by hand. Synthetic only.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest

from autodo.core import generations, lease, objects
from autodo.core.generations import Manifest
from autodo.core.lease import State
from autodo.core.objects import ObjectStore
from autodo.instance import ActionRefused
from autodo.ports.jobs import JobStatus
from autodo.ports.storage import StorageError
from autodo.sharing import LeaseRefused, Mode, SharingService
from tests.fixtures.instance import reopen
from tests.fixtures.scopes import line
from tests.fixtures.sharing import Pair, add_todo, newest, pair, titles


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pair]:
    found = pair(tmp_path)
    yield found
    found.close()


def events(instance: object) -> list[str]:
    with instance.store.session() as session:  # type: ignore[attr-defined]
        return [f"{e.actor} {line(e)}" for e in session.list_events(0, 500)]


def settle(p: Pair, *instances: object) -> None:
    p.clock.advance(seconds=31)
    p.tick(*instances)  # type: ignore[arg-type]


def manifest(p: Pair, instance: object) -> Manifest:
    gen = newest(p, instance)  # type: ignore[arg-type]
    blob = p.cloud()[gen.manifest]
    return Manifest.from_json(objects.decrypt(p.alex.keys, gen.manifest, blob).decode())


# ── joining (SHR-001.b) ─────────────────────────────────────────────────────
@pytest.mark.spec("SHR-001.b")
def test_joining_with_your_own_login(p: Pair) -> None:
    header = p.cloud()[generations.VAULT_HEADER]
    assert p.sam.sharing.mode is Mode.READER
    assert p.sam.sharing.holder().machine == "alex-laptop"  # type: ignore[union-attr]
    assert "alex is making changes on alex-laptop" in (p.sam.sharing.banner() or "")
    assert p.sam.instance_name() == "sam-laptop"
    assert p.sam.instance_id != p.alex.instance_id
    assert p.cloud()[generations.VAULT_HEADER] == header
    assert any("computer.joined machine=sam-laptop user=sam" in e for e in events(p.alex))
    p.sam.run_job("sync")
    assert any("computer.joined machine=sam-laptop" in e for e in events(p.sam))


# ── taking the lease (SHR-002) ──────────────────────────────────────────────
@pytest.mark.spec("SHR-002.a")
def test_a_lone_instance_claims_then_holds(p: Pair) -> None:
    alex = p.alex
    alex.sharing.release("alex")
    alex.sharing.claim(None)
    assert alex.sharing.mode is Mode.CLAIMING
    assert p.record(alex).state is State.CLAIMING
    with pytest.raises(ActionRefused, match="read-only"):
        alex.refuse_unless_holder()
    p.clock.advance(seconds=20)
    p.tick(alex)
    assert alex.sharing.mode is Mode.CLAIMING
    settle(p, alex)
    assert alex.sharing.mode is Mode.HOLDER
    assert p.record(alex).state is State.HELD
    alex.refuse_unless_holder()


@pytest.mark.spec("SHR-002.b")
def test_two_claims_at_once(p: Pair) -> None:
    p.alex.sharing.release("alex")
    p.tick(p.sam)
    p.alex.sharing.claim(None)
    p.clock.advance(seconds=5)
    p.sam.sharing.claim(None)
    settle(p, p.sam, p.alex)
    p.clock.advance(seconds=5)
    p.tick(p.sam, p.alex)
    assert p.alex.sharing.mode is Mode.HOLDER
    assert p.sam.sharing.mode is Mode.READER
    assert "on alex-laptop" in p.sam.sharing.describe()


@pytest.mark.spec("SHR-002.c")
def test_the_holder_starts_again(p: Pair) -> None:
    before = p.record(p.alex)
    p.alex.sharing.stop()
    assert p.record(p.alex).state is State.READING
    p.clock.advance(minutes=2)
    alex = reopen(p.alex_claimed, cloud_drivers=p.alex.options.cloud_drivers)
    p.alex = alex
    alex.login("alex", "correct horse battery")
    assert alex.holds_lease()
    after = p.record(alex)
    assert after.state is State.HELD
    assert after.claimed_at == before.claimed_at  # no new claim


# ── heartbeat and release (SHR-003) ─────────────────────────────────────────
@pytest.mark.spec("SHR-003.a")
def test_heartbeat(p: Pair) -> None:
    for _ in range(6):
        p.clock.advance(seconds=30)
        p.tick(p.alex)
    assert p.clock() - p.record(p.alex).heartbeat < timedelta(seconds=90)


@pytest.mark.spec("SHR-016.a", "SHR-016.b")
def test_alone_the_cloud_folder_is_left_in_peace(p: Pair, monkeypatch: pytest.MonkeyPatch) -> None:
    steps: list[object] = []
    tick = SharingService.tick

    def counted(self: SharingService) -> None:
        steps.append(p.clock())
        tick(self)

    monkeypatch.setattr(SharingService, "tick", counted)
    p.clock.advance(minutes=11)  # sam-laptop was shut
    p.alex.sharing.turn()
    steps.clear()
    for _ in range(360):
        p.clock.advance(seconds=10)
        p.alex.sharing.turn()
        assert p.clock() - p.record(p.alex).heartbeat < timedelta(minutes=6)
    assert 11 <= len(steps) <= 13

    p.sam.sharing.tick()
    assert p.sam.sharing.mode is Mode.READER  # it finds a live holder
    for _ in range(36):
        p.clock.advance(seconds=10)
        p.alex.sharing.turn()
    p.sam.sharing.tick()
    for _ in range(18):
        p.clock.advance(seconds=10)
        p.alex.sharing.turn()
        assert p.clock() - p.record(p.alex).heartbeat < timedelta(seconds=90)


@pytest.mark.spec("SHR-016.a")
def test_alone_a_failed_look_is_tried_again_at_once(
    p: Pair, monkeypatch: pytest.MonkeyPatch
) -> None:
    p.clock.advance(minutes=11)
    p.alex.sharing.turn()
    p.clock.advance(minutes=5)
    with monkeypatch.context() as broken:
        broken.setattr(
            type(p.alex.cloud.backend()),
            "list",
            lambda *_: (_ for _ in ()).throw(StorageError("off")),
        )
        p.alex.sharing.turn()
    p.clock.advance(seconds=10)
    p.alex.sharing.turn()
    assert p.record(p.alex).heartbeat == p.clock()


@pytest.mark.spec("SHR-003.b")
def test_releasing_publishes_first(p: Pair) -> None:
    add_todo(p.alex, "synthetic change before release")
    before = newest(p, p.alex)
    p.alex.sharing.release("alex")
    after = newest(p, p.alex)
    assert after.seq > before.seq
    assert p.record(p.alex).state is State.READING
    assert p.alex.sharing.mode is Mode.READER
    assert any(e == "user:alex lease.released" for e in events(p.alex))
    p.sam.run_job("sync")
    assert "synthetic change before release" in titles(p.sam)


# ── the read-only view (SHR-004, STO-008.d) ─────────────────────────────────
@pytest.mark.spec("SHR-004.a")
def test_a_reader_follows_the_holder(p: Pair) -> None:
    add_todo(p.alex, "synthetic todo from alex")
    p.alex.run_job("sync")
    p.clock.advance(minutes=1)
    p.tick(p.sam)
    assert "synthetic todo from alex" in titles(p.sam)
    banner = p.sam.sharing.banner() or ""
    assert "alex" in banner and "alex-laptop" in banner


@pytest.mark.spec("STO-008.d")
def test_a_reader_imports_instead_of_publishing(p: Pair) -> None:
    add_todo(p.alex, "synthetic todo to import")
    p.alex.run_job("sync")
    gen = newest(p, p.alex)
    mine = generations.instance_prefix(p.sam.instance_id)
    before = {n: b for n, b in p.cloud().items() if n.startswith(mine)}
    run = p.sam.run_job("sync")
    assert run.status is JobStatus.SUCCEEDED
    assert run.message == f"imported generation {gen.seq} from alex-laptop"
    after = {n: b for n, b in p.cloud().items() if n.startswith(mine)}
    changed = {n for n in set(before) | set(after) if before.get(n) != after.get(n)}
    assert changed <= {lease.lease_file(p.sam.instance_id)}


@pytest.mark.spec("SHR-004.b")
def test_a_reader_runs_no_other_job(p: Pair) -> None:
    assert set(p.sam.job_intervals()) == {"sync"}
    with pytest.raises(ActionRefused, match="alex makes changes on alex-laptop"):
        p.sam.run_job("mail-sweep")
    history = p.sam.histories().get("mail-sweep")
    assert history is None or history.latest is None


@pytest.mark.spec("STO-003.b")
def test_lease_state_is_described(p: Pair) -> None:
    assert p.alex.lease.describe() == "this instance holds the write lease"
    text = p.sam.lease.describe()
    assert "read-only while alex makes changes on alex-laptop" in text
    assert "last heartbeat" in text


# ── handover (SHR-005) ──────────────────────────────────────────────────────
@pytest.mark.spec("SHR-005.a")
def test_handing_over(p: Pair) -> None:
    add_todo(p.alex, "synthetic todo before handover")
    p.sam.sharing.request_handover("sam")
    p.tick(p.alex)
    request = p.alex.sharing.handover_request()
    assert request is not None and request.machine == "sam-laptop"
    p.alex.sharing.hand_over("alex")
    assert p.alex.sharing.mode is Mode.READER
    p.tick(p.sam)
    assert p.sam.sharing.mode is Mode.CLAIMING
    settle(p, p.sam)
    assert p.sam.sharing.mode is Mode.HOLDER
    assert "synthetic todo before handover" in titles(p.sam)
    p.tick(p.alex)
    assert "sam makes changes on sam-laptop" in p.alex.sharing.describe()
    log = events(p.sam)
    assert any(e == "user:sam lease.requested machine=sam-laptop" for e in log)
    assert any(e == "user:alex lease.handed_over machine=sam-laptop name=sam" for e in log)


@pytest.mark.spec("SHR-005.b")
def test_an_unanswered_request_lapses(p: Pair) -> None:
    p.sam.sharing.request_handover("sam")
    p.tick(p.alex)
    assert p.alex.sharing.handover_request() is not None
    p.clock.advance(minutes=61)
    p.tick(p.alex, p.sam)
    assert p.alex.sharing.handover_request() is None
    assert p.sam.sharing.request_lapsed()


# ── stale takeover (SHR-006) ────────────────────────────────────────────────
@pytest.mark.spec("SHR-006.a")
def test_taking_over_after_the_holder_vanished(p: Pair) -> None:
    p.clock.advance(minutes=11)
    p.tick(p.sam)
    stale = p.sam.sharing.stale_holder()
    assert stale is not None and stale.machine == "alex-laptop"
    p.sam.sharing.take_over("sam")
    settle(p, p.sam)
    assert p.sam.sharing.mode is Mode.HOLDER
    assert any(
        e.startswith("user:sam lease.taken_over machine=alex-laptop name=alex")
        for e in events(p.sam)
    )


@pytest.mark.spec("SHR-006.b")
def test_a_live_lease_cannot_be_taken_over(p: Pair) -> None:
    before = p.record(p.sam)
    with pytest.raises(LeaseRefused, match="still active"):
        p.sam.sharing.take_over("sam")
    assert p.record(p.sam) == before


# ── importing before changing (SHR-007) ─────────────────────────────────────
@pytest.mark.spec("SHR-007.a")
def test_taking_the_lease_brings_the_newest_data(p: Pair) -> None:
    add_todo(p.alex, "synthetic todo the reader has not seen")
    p.alex.sharing.release("alex")
    assert "synthetic todo the reader has not seen" not in titles(p.sam)
    p.sam.sharing.claim(None)
    with pytest.raises(ActionRefused):
        p.sam.refuse_unless_holder()
    settle(p, p.sam)
    assert p.sam.holds_lease()
    assert "synthetic todo the reader has not seen" in titles(p.sam)
    base = p.sam.sharing.base()
    assert base is not None and base.content == manifest(p, p.alex).content_sha256


# ── forks (SHR-008) ─────────────────────────────────────────────────────────
def fork(p: Pair) -> None:
    """sam takes over from a vanished alex and publishes; alex, offline, kept working."""
    p.clock.advance(minutes=11)
    p.tick(p.sam)
    p.sam.sharing.take_over("sam")
    settle(p, p.sam)
    add_todo(p.sam, "synthetic todo on sam's branch")
    p.sam.run_job("sync")
    add_todo(p.alex, "synthetic todo on alex's branch")
    ObjectStore(p.alex.backend, p.alex.keys).put(b"synthetic object only on alex's branch")
    p.tick(p.alex)  # alex comes back online
    p.tick(p.sam)


@pytest.mark.spec("SHR-008.a")
def test_a_stale_holder_that_kept_working(p: Pair) -> None:
    fork(p)
    for instance in (p.alex, p.sam):
        assert instance.sharing.mode is Mode.FORKED
        with pytest.raises(ActionRefused, match="diverging"):
            instance.refuse_unless_holder()
        branches = instance.sharing.branches()
        assert {b.machine for b in branches} == {"alex-laptop", "sam-laptop"}
        assert all(b.row_counts.get("todo") or b.row_counts for b in branches)
        assert "two diverging branches" in (instance.sharing.banner() or "")


@pytest.mark.spec("SHR-008.b")
def test_picking_a_branch(p: Pair) -> None:
    fork(p)
    sams = next(b for b in p.sam.sharing.branches() if b.machine == "sam-laptop")
    p.sam.sharing.resolve("sam", sams.stem)
    assert p.sam.sharing.mode is Mode.HOLDER
    p.tick(p.alex, p.sam)
    assert p.alex.sharing.mode is Mode.READER
    assert p.sam.sharing.mode is Mode.HOLDER
    assert [a.instance_id for a in p.sam.sharing.set_asides] == [p.alex.instance_id]
    assert "synthetic todo on sam's branch" in titles(p.alex)
    assert "synthetic todo on alex's branch" not in titles(p.alex)
    assert any(e.startswith("user:sam fork.resolved machine=sam-laptop") for e in events(p.sam))


@pytest.mark.spec("SHR-008.c")
def test_a_set_aside_branch_is_deleted_only_on_request(p: Pair) -> None:
    fork(p)
    sams = next(b for b in p.sam.sharing.branches() if b.machine == "sam-laptop")
    p.sam.sharing.resolve("sam", sams.stem)
    aside = p.sam.sharing.set_asides[0]
    # an object that only the set-aside branch lists
    keys = p.sam.keys
    only = objects.object_name(keys, "f" * 64)
    backend = p.sam.cloud.backend()
    backend.put(only, objects.encrypt(keys, only, b"synthetic set-aside-only object"))
    name = aside.names[1]
    kept = Manifest.from_json(objects.decrypt(keys, name, backend.get(name)).decode())
    kept.objects[only] = "f" * 64
    backend.put(name, objects.encrypt(keys, name, kept.to_json().encode()))
    p.sam.sharing._manifests = {}  # pyright: ignore[reportPrivateUsage]
    for _ in range(3):
        add_todo(p.sam, "synthetic change")
        assert p.sam.run_job("sync").status is JobStatus.SUCCEEDED
    assert set(aside.names) | {only} <= set(p.cloud())
    p.sam.sharing.delete_set_aside("sam", aside.stem)
    cloud = p.cloud()
    assert not set(aside.names) & set(cloud)
    assert only not in cloud
    assert any(e.startswith("user:sam set_aside.deleted") for e in events(p.sam))


# ── each instance writes only its own files (SHR-009) ───────────────────────
@pytest.mark.spec("SHR-009.a")
def test_writes_stay_in_their_own_place(p: Pair) -> None:
    writes: list[tuple[str, str, str, bool]] = []
    for instance, who in ((p.alex, "alex"), (p.sam, "sam")):
        backend = instance.cloud.backend()
        put, delete = backend.put, backend.delete

        def recording_put(name: str, data: bytes, _put=put, _who=who, _i=instance) -> None:
            writes.append((_who, "put", name, _i.sharing.mode is Mode.HOLDER))
            _put(name, data)

        def recording_delete(name: str, _delete=delete, _who=who, _i=instance) -> None:
            writes.append((_who, "delete", name, _i.sharing.mode is Mode.HOLDER))
            _delete(name)

        backend.put = recording_put  # type: ignore[method-assign]
        backend.delete = recording_delete  # type: ignore[method-assign]
    p.alex.run_job("sync")
    p.alex.add_user("alex", "kim", "correct horse battery", "correct horse battery")
    p.sam.sharing.request_handover("sam")
    p.tick(p.alex)
    p.alex.sharing.hand_over("alex")
    p.tick(p.sam)
    settle(p, p.sam)
    add_todo(p.sam, "synthetic todo by sam")
    p.sam.run_job("sync")
    ids = {"alex": p.alex.instance_id, "sam": p.sam.instance_id}
    assert writes
    for who, _, name, holding in writes:
        own = generations.instance_prefix(ids[who])
        if name == generations.VAULT_HEADER:
            assert holding, (who, name)
        else:
            assert name.startswith((own, objects.PREFIX)), (who, name)
    for instance in (p.alex, p.sam):
        raw = p.cloud()[lease.lease_file(instance.instance_id)]
        for text in (b"alex", b"sam", b"laptop"):
            assert text not in raw


# ── tied connections (SHR-010) ──────────────────────────────────────────────
def add_mailbox(instance: object) -> None:
    scope = str(instance.scopes.scopes()[0].id)  # type: ignore[attr-defined]
    instance.mail.add_connection(  # type: ignore[attr-defined]
        "alex",
        "home-mail",
        "mail.example.com",
        "993",
        "tls",
        "alex",
        "synthetic-pass",
        scope,
        False,
    )


@pytest.mark.spec("SHR-010.b")
def test_a_tied_connection_waits_for_its_own_instance_to_hold_the_lease(p: Pair) -> None:
    add_mailbox(p.alex)
    assert "mail-sweep" in p.alex.job_intervals()
    p.sam.sharing.request_handover("sam")
    p.tick(p.alex)
    p.alex.sharing.hand_over("alex")
    p.tick(p.sam)
    settle(p, p.sam)
    p.tick(p.alex)
    assert p.alex.sharing.mode is Mode.READER
    assert "mail-sweep" not in p.alex.job_intervals()
    assert p.sam.holds_lease()
    assert "mail-sweep" not in p.sam.job_intervals()
    assert [c.name for c in p.sam.mail.connections()] == ["home-mail"]
    p.alex.sharing.request_handover("alex")
    p.tick(p.sam)
    p.sam.sharing.hand_over("sam")
    p.tick(p.alex)
    settle(p, p.alex)
    assert p.alex.holds_lease()
    assert "mail-sweep" in p.alex.job_intervals()


# ── a reader's view of the holder (STO-012.c) and its tied connections (SHR-010) ──
@pytest.mark.spec("STO-012.c")
def test_a_reader_warns_when_the_holder_stopped_publishing(p: Pair) -> None:
    from autodo.core.assistant.today import Cause
    from autodo.today import Everywhere

    p.clock.advance(hours=49)
    p.tick(p.sam)
    assert p.sam.run_job("sync").status is JobStatus.SUCCEEDED
    cards = [c for c in p.sam.today.report(Everywhere()).cards if c.problem]
    assert [(c.cause, c.fix) for c in cards if c.id == "problem:newest"] == [
        (Cause("newest", "alex-laptop"), "connections")
    ]
    assert not [c for c in p.alex.today.report(Everywhere()).cards if c.id == "problem:newest"]


@pytest.mark.spec("SHR-010.a")
def test_removing_another_computers_mailbox(p: Pair) -> None:
    from tests.fixtures.instance import PASSWORD
    from tests.fixtures.site import ORIGIN, make_site

    scope = str(p.alex.scopes.scopes()[0].id)
    p.alex.mail.add_connection(
        "alex", "home-mail", "mail.example.com", "993", "tls", "alex", "synth-pass", scope, False
    )
    p.sam.sharing.request_handover("sam")
    p.tick(p.alex)
    p.alex.sharing.hand_over("alex")
    p.tick(p.sam)
    settle(p, p.sam)
    found = p.sam.mail.connections()[0]
    assert not p.sam.mail.here(found)
    site = make_site(p.sam, p.clock)
    sam = site.client()
    assert site.login(sam, "sam", PASSWORD).status_code == 200
    gone = sam.delete(f"/api/office/connections/mail:{found.id}", headers={"Origin": ORIGIN})
    assert gone.status_code == 200, gone.text
    assert p.sam.mail.connections() == []
    assert any(e == "user:sam mailbox.removed name=home-mail" for e in events(p.sam))


# ── reading the folder's lease state quickly (SHR-015) ──────────────────────
class Counting:
    """The cloud backend, noting every name fetched."""

    def __init__(self, inner: object) -> None:
        self.inner = inner
        self.fetched: list[str] = []

    def __getattr__(self, name: str) -> object:
        return getattr(self.inner, name)

    def get(self, name: str) -> bytes:
        self.fetched.append(name)
        return self.inner.get(name)  # type: ignore[attr-defined,no-any-return]

    def manifests(self) -> list[str]:
        return [n for n in self.fetched if n.endswith(generations.MANIFEST_SUFFIX)]


def restarted(p: Pair, monkeypatch: pytest.MonkeyPatch) -> tuple[SharingService, Counting]:
    """``sam-laptop``'s lease service as after a restart: nothing kept in memory."""
    counting = Counting(p.sam.cloud.backend())
    monkeypatch.setattr(p.sam.cloud, "backend", lambda: counting)
    return SharingService(p.sam), counting


@pytest.mark.spec("SHR-015.a")
def test_a_restart_fetches_no_manifest_read_before(
    p: Pair, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = newest(p, p.alex)
    add_todo(p.alex, "Synthetic todo for a new generation")
    p.alex.run_job("sync")
    after = newest(p, p.alex)
    assert after != before
    kept = p.sam.paths.root / "cloud" / "manifests.enc"
    assert kept.is_file()
    assert before.manifest.encode() not in kept.read_bytes()  # sealed
    lease_files = sorted(n for n in p.cloud() if lease.instance_of(n) is not None)

    sharing, counting = restarted(p, monkeypatch)
    sharing.tick()  # it also imports the new generation
    assert counting.manifests() == [after.manifest]
    assert set(lease_files) <= set(counting.fetched)
    assert sharing.mode is Mode.READER
    assert sharing.holder().machine == "alex-laptop"  # type: ignore[union-attr]
    assert sharing.tips[p.alex.instance_id][0] == after
    assert before.manifest not in (sharing._manifests or {})  # pyright: ignore[reportPrivateUsage]

    again, counting = restarted(p, monkeypatch)
    again.tick()
    assert sorted(counting.fetched) == lease_files  # only the lease states
    assert again.tips == sharing.tips

    kept.write_bytes(b"\x00" * 64)  # damaged: fetched again, not trusted
    damaged, counting = restarted(p, monkeypatch)
    damaged.tick()
    assert counting.manifests() == [after.manifest]
    assert damaged.tips == sharing.tips

    damaged.forget()
    assert not kept.exists()


@pytest.mark.spec("SHR-015.b")
def test_older_generations_are_not_read(p: Pair, monkeypatch: pytest.MonkeyPatch) -> None:
    current = newest(p, p.alex)
    older = generations.GenerationId(p.alex.instance_id, 0)
    for name in older.names():
        p.google.drop(p.vault_id, name, b"synthetic unreadable copy")
    assert older in generations.complete(p.cloud())
    (p.sam.paths.root / "cloud" / "manifests.enc").unlink()  # nothing kept yet

    sharing, counting = restarted(p, monkeypatch)
    sharing.tick()
    assert counting.manifests() == [current.manifest]
    assert sharing.tips[p.alex.instance_id][0] == current
    assert sharing.mode is Mode.READER
