"""Using existing data from cloud storage: restoring, joining and replacing (SHR-001, SHR-011).

The cloud is an in-memory fake of Google Drive; every instance and value is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core import generations, objects
from autodo.core.objects import ObjectStore
from autodo.restore import GENERIC, RestoreFailed, unsaved
from autodo.sharing import Mode
from tests.fixtures.instance import PASSWORD, claim, new_instance
from tests.fixtures.sharing import (
    Pair,
    add_todo,
    connect_google,
    drivers,
    pair,
    source,
    titles,
)

NEW_PASSWORD = "a new synthetic passphrase"  # noqa: S105 - synthetic
DOCUMENT = b"synthetic restored document %PDF-1.4"


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pair]:
    found = pair(tmp_path)
    yield found
    found.close()


def state_files(state: Path) -> set[str]:
    return {str(f.relative_to(state)) for f in state.rglob("*") if f.is_file()}


def fresh(p: Pair, tmp_path: Path, name: str = "fresh") -> object:
    root = tmp_path / name
    return new_instance(root, p.clock, cloud_drivers=drivers(p.google, tmp_path / f"{name}-p"))


def events(instance: object) -> list[tuple[str, str]]:
    with instance.store.session() as session:  # type: ignore[attr-defined]
        return [(e.actor, e.summary) for e in session.list_events(0, 500)]


# ── restoring a lost instance (SHR-001.a) ───────────────────────────────────
@pytest.mark.spec("SHR-001.a")
def test_restoring_a_lost_instance_with_the_recovery_key(p: Pair, tmp_path: Path) -> None:
    alex = p.alex
    add_todo(alex, "synthetic todo to restore")
    sha = ObjectStore(alex.backend, alex.keys).put(DOCUMENT)
    alex.run_job("sync")
    old = generations.newest(p.cloud(), alex.instance_id)
    assert old is not None
    p.sam.close()
    p.clock.advance(minutes=11)  # alex-laptop is lost: its heartbeat goes stale
    instance = fresh(p, tmp_path)
    found = source(instance)  # type: ignore[arg-type]
    unlocked = found.unlock(
        p.vault_id,
        "alex",
        recovery_key=p.alex_claimed.recovery_key,
        new_password=NEW_PASSWORD,
        new_password2=NEW_PASSWORD,
    )
    found.commit_fresh(unlocked, found.stage(unlocked, NEW_PASSWORD), "alex-new-laptop")
    restored = instance  # type: ignore[assignment]
    assert restored.instance_id != alex.instance_id  # type: ignore[attr-defined]
    assert restored.sharing.mode is Mode.CLAIMING  # type: ignore[attr-defined]
    p.clock.advance(seconds=31)
    restored.sharing.tick()  # type: ignore[attr-defined]
    assert restored.holds_lease()  # type: ignore[attr-defined]
    restored.close()  # type: ignore[attr-defined]
    restored.login("alex", NEW_PASSWORD)  # type: ignore[attr-defined]
    assert "synthetic todo to restore" in titles(restored)  # type: ignore[arg-type]
    assert ObjectStore(restored.backend, restored.keys).get(sha) == DOCUMENT  # type: ignore[attr-defined]
    assert (
        "recovery",
        "alex-new-laptop was restored from cloud storage with the recovery key, which set a new "
        "password for alex",
    ) in events(restored)
    restored.run_job("sync")  # type: ignore[attr-defined]
    gen = generations.newest(p.cloud(), restored.instance_id)  # type: ignore[attr-defined]
    assert gen is not None
    blob = p.cloud()[gen.manifest]
    manifest = objects.decrypt(restored.keys, gen.manifest, blob).decode()  # type: ignore[attr-defined]
    assert f'"{alex.instance_id}": {old.seq}' in manifest


# ── what is refused (SHR-001.c to SHR-001.f) ────────────────────────────────
@pytest.mark.spec("SHR-001.c")
def test_a_wrong_password_or_unknown_user_writes_nothing(p: Pair, tmp_path: Path) -> None:
    instance = fresh(p, tmp_path)
    state = instance.paths.root  # type: ignore[attr-defined]
    before = state_files(state)
    cloud = p.cloud()
    found = source(instance)  # type: ignore[arg-type]
    attempts = [
        {"user": "sam", "password": "wrong synthetic password"},
        {"user": "nobody", "password": PASSWORD},
        {
            "user": "alex",
            "recovery_key": "0000-0000-0000-0000-0000-0000-0000-0000-0000-0000-0000-0000-0000",
            "new_password": NEW_PASSWORD,
            "new_password2": NEW_PASSWORD,
        },
    ]
    for attempt in attempts:
        with pytest.raises(RestoreFailed) as refused:
            found.unlock(p.vault_id, **attempt)  # type: ignore[arg-type]
        assert str(refused.value) == GENERIC
    assert state_files(state) == before
    assert p.cloud() == cloud


@pytest.mark.spec("SHR-001.d")
def test_a_damaged_generation_is_refused(p: Pair, tmp_path: Path) -> None:
    alex = p.alex
    ObjectStore(alex.backend, alex.keys).put(b"synthetic object to damage")
    alex.run_job("sync")
    gen = generations.newest(p.cloud(), alex.instance_id)
    assert gen is not None
    blob = p.cloud()[gen.manifest]
    from autodo.core.generations import Manifest

    listed = Manifest.from_json(objects.decrypt(alex.keys, gen.manifest, blob).decode()).objects
    victim = sorted(listed)[-1]
    backend = alex.cloud.backend()
    data = bytearray(backend.get(victim))
    data[-1] ^= 1
    backend.put(victim, bytes(data))
    instance = fresh(p, tmp_path)
    found = source(instance)  # type: ignore[arg-type]
    unlocked = found.unlock(p.vault_id, "sam", PASSWORD)
    with pytest.raises(RestoreFailed, match=f"object {victim}"):
        found.stage(unlocked)
    state = instance.paths  # type: ignore[attr-defined]
    assert not state.db.exists()
    assert not state.default_storage.exists()
    assert not state.instance_file.exists()
    assert not any(state.staging.glob("*")) if state.staging.exists() else True


@pytest.mark.spec("SHR-001.e")
def test_no_vault_in_the_account(tmp_path: Path) -> None:
    from tests.fixtures.fake_drive import FakeGoogle

    google = FakeGoogle()
    instance = new_instance(tmp_path / "s", cloud_drivers=drivers(google, tmp_path / "p"))
    assert source(instance).vaults() == []


@pytest.mark.spec("SHR-001.f")
def test_a_recovery_key_restore_needs_the_lease(p: Pair, tmp_path: Path) -> None:
    instance = fresh(p, tmp_path)
    before = state_files(instance.paths.root)  # type: ignore[attr-defined]
    found = source(instance)  # type: ignore[arg-type]
    with pytest.raises(RestoreFailed, match="alex is making changes on alex-laptop"):
        found.unlock(
            p.vault_id,
            "alex",
            recovery_key=p.alex_claimed.recovery_key,
            new_password=NEW_PASSWORD,
            new_password2=NEW_PASSWORD,
        )
    assert state_files(instance.paths.root) == before  # type: ignore[attr-defined]


# ── replacing this computer's data (SHR-011) ────────────────────────────────
@pytest.fixture
def two_vaults(p: Pair, tmp_path: Path) -> Iterator[tuple[Pair, object]]:
    """``alex-laptop``'s own vault (from the pair) and another vault of ``kim``."""
    other = claim(
        tmp_path / "kim", p.clock, user="kim", cloud_drivers=drivers(p.google, tmp_path / "kp")
    ).instance
    other.sharing.note_user("kim")
    other.rename("kim", "kim-laptop")
    other.scopes.add_scope("kim", "Business", None)
    add_todo(other, "synthetic todo in kim's vault")
    connect_google(other, "kim")
    other.run_job("sync")
    yield p, other
    other.close()


@pytest.mark.spec("SHR-011.a")
def test_switching_to_another_vault(two_vaults: tuple[Pair, object]) -> None:
    p, other = two_vaults
    alex = p.alex
    alex.set_web("alex", True, "autodo.example.com")
    old_vault = p.vault_id
    old_cloud = p.google.content(old_vault)
    found = source(alex)
    assert found.vaults(exclude=old_vault) == [other.keys.vault_id]  # type: ignore[attr-defined]
    unlocked = found.unlock(other.keys.vault_id, "kim", PASSWORD)  # type: ignore[attr-defined]
    found.commit_replace(unlocked, found.stage(unlocked))
    alex.login("kim", PASSWORD)
    assert titles(alex) == ["synthetic todo in kim's vault"]
    assert alex.settings.lan and alex.settings.hostnames == ("autodo.example.com",)
    assert alex.sharing.mode is Mode.READER
    assert "kim makes changes on kim-laptop" in alex.sharing.describe()
    assert p.google.content(old_vault) == old_cloud
    other.sharing.tick()  # type: ignore[attr-defined]
    assert any(
        "alex-laptop joined the shared data" in s
        for _, s in events(other)  # pyright: ignore[reportArgumentType]
    )


@pytest.mark.spec("SHR-011.b")
def test_changes_no_cloud_copy_holds_are_named(p: Pair) -> None:
    assert unsaved(p.alex) is None
    add_todo(p.alex, "synthetic change not synced")
    assert unsaved(p.alex) is not None
    assert unsaved(p.sam) is None  # a reader has no changes of its own


@pytest.mark.spec("SHR-011.c")
def test_a_failed_replacement_keeps_the_old_data(two_vaults: tuple[Pair, object]) -> None:
    p, other = two_vaults
    alex = p.alex
    backend = other.cloud.backend()  # type: ignore[attr-defined]
    gen = generations.newest(backend.list(), other.instance_id)  # type: ignore[attr-defined]
    assert gen is not None
    data = bytearray(backend.get(gen.database))
    data[-1] ^= 1
    backend.put(gen.database, bytes(data))
    found = source(alex)
    unlocked = found.unlock(other.keys.vault_id, "kim", PASSWORD)  # type: ignore[attr-defined]
    with pytest.raises(RestoreFailed, match="does not verify"):
        found.stage(unlocked)
    assert alex.keys.vault_id == p.vault_id
    assert alex.cloud.connected()
    assert "synthetic todo in kim's vault" not in titles(alex)
    assert alex.holds_lease()


@pytest.mark.spec("SHR-011.d")
def test_only_another_vault_can_be_picked(p: Pair) -> None:
    assert source(p.alex).vaults(exclude=p.vault_id) == []
