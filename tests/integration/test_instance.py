"""Unlocking, encryption at rest, attribution and the local storage folder.

VLT-002, VLT-003.a, USR-006, USR-008, STO-002, STO-004.a.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from autodo import setup
from autodo.adapters.storage.local_dir import LocalDir
from autodo.core import vault
from autodo.instance import LoginFailed
from tests.fixtures.instance import FAST_KDF, PASSWORD, Claimed, claim, new_instance, reopen

MARKER = "SYNTHETIC-MARKER-db-5c1e"


def _all_files(*folders: Path) -> list[Path]:
    return [p for folder in folders for p in folder.rglob("*") if p.is_file()]


@pytest.mark.spec("VLT-002.a")
def test_correct_password_unlocks(claimed: Claimed) -> None:
    instance = reopen(claimed)
    assert not instance.unlocked
    instance.login("alex", PASSWORD)
    assert instance.unlocked
    assert [u.name for u in instance.users()] == ["alex"]


@pytest.mark.spec("VLT-002.b")
def test_wrong_password_or_unknown_user_changes_nothing(claimed: Claimed) -> None:
    instance = reopen(claimed)
    header_before = instance.vault.header_bytes()
    db_before = instance.paths.db.read_bytes()
    for name, password in (("alex", "wrong password!!"), ("nobody", PASSWORD)):
        with pytest.raises(LoginFailed):
            instance.login(name, password)
        assert not instance.unlocked
    assert instance.vault.header_bytes() == header_before
    assert instance.paths.db.read_bytes() == db_before


@pytest.mark.spec("VLT-002.c")
def test_locked_after_a_restart_and_no_key_on_disk(claimed: Claimed) -> None:
    keys = claimed.instance.keys
    instance = reopen(claimed)
    assert not instance.unlocked
    secrets = [keys.data_key, keys.db, keys.objects, keys.names]
    needles = [*secrets, *(s.hex().encode() for s in secrets), keys.restic_password.encode()]
    storage = instance.settings.storage.path
    for path in _all_files(instance.paths.root, storage):
        data = path.read_bytes()
        for needle in needles:
            assert needle not in data, path


@pytest.mark.spec("VLT-003.a")
def test_database_file_is_encrypted(claimed: Claimed) -> None:
    instance = claimed.instance
    instance.record("user:alex", "test", MARKER)
    instance.close()
    db_files = list(instance.paths.db.parent.iterdir())
    assert db_files
    for path in db_files:
        assert MARKER.encode() not in path.read_bytes()
    connection = sqlite3.connect(instance.paths.db)
    with pytest.raises(sqlite3.DatabaseError):
        connection.execute("SELECT * FROM audit_event").fetchall()
    connection.close()


@pytest.mark.spec("USR-006.a")
def test_a_users_write_is_attributed(claimed: Claimed) -> None:
    instance = claimed.instance
    claimed.clock.advance(minutes=5)
    instance.set_web("alex", True, "")
    with instance.store.session() as session:
        (event, *_) = session.list_events(0, 10)
    assert event.actor == "user:alex"
    assert event.instance_id == instance.instance_id
    assert event.instance_name == "alex-laptop"
    assert event.at == claimed.clock()
    offset = event.at.utcoffset()
    assert offset is not None and offset.total_seconds() == 0


@pytest.mark.spec("USR-008.a")
def test_instance_identity_is_kept(claimed: Claimed) -> None:
    instance = claimed.instance
    first_id = instance.instance_id
    instance.rename("alex", "alex-desktop")
    again = reopen(claimed)
    again.login("alex", PASSWORD)
    assert again.instance_id == first_id
    assert again.instance_name() == "alex-desktop"
    with again.store.session() as session:
        events = session.list_events(0, 50)
    assert all(e.instance_name == "alex-desktop" for e in events)
    assert any("renamed the instance from alex-laptop to alex-desktop" in e.summary for e in events)
    again.close()


@pytest.mark.spec("STO-002.a")
def test_default_storage_folder_is_private(claimed: Claimed) -> None:
    instance = claimed.instance
    folder = instance.paths.root / "storage"
    assert instance.settings.storage.driver == "local_dir"
    assert instance.settings.storage.path == folder
    for path in [folder, *folder.rglob("*")]:
        assert path.stat().st_mode & 0o077 == 0, path


@pytest.mark.spec("STO-002.b")
def test_unusable_folders_are_refused(tmp_path: Path) -> None:
    instance = new_instance(tmp_path / "state")
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    read_only = tmp_path / "ro"
    read_only.mkdir()
    read_only.chmod(0o500)
    cases = {"relative/folder": "not an absolute path", str(repo / "data"): "git worktree"}
    import os

    if os.getuid() != 0:
        cases[str(read_only / "data")] = "cannot be written"
    try:
        for text, reason in cases.items():
            with pytest.raises(setup.SetupRejected, match=reason):
                setup.storage_folder(instance, text)
    finally:
        read_only.chmod(0o700)
    assert not (tmp_path / "state" / "instance.json").exists()
    assert not (repo / "data").exists()


@pytest.mark.spec("STO-002.c")
def test_interrupted_puts_leave_no_temporary_files(tmp_path: Path) -> None:
    backend = LocalDir(tmp_path / "s")
    backend.put("a/obj", b"old")
    leftover = tmp_path / "s" / "a" / ".obj.tmp-abc123"
    leftover.write_bytes(b"new but interrupted")
    assert backend.get("a/obj") == b"old"
    reopened = LocalDir(tmp_path / "s")
    assert not leftover.exists()
    assert reopened.get("a/obj") == b"old"


@pytest.mark.spec("STO-004.a")
def test_locked_instance_finds_its_vault_in_a_chosen_folder(tmp_path: Path) -> None:
    folder = tmp_path / "mnt" / "autodo-storage"
    claimed = claim(tmp_path / "state", storage=folder)
    assert (folder / vault.HEADER_NAME).is_file()
    instance = reopen(claimed)
    assert instance.settings.storage.path == folder
    instance.login("alex", PASSWORD)
    assert instance.unlocked
    instance.close()


def test_new_vault_is_written_only_by_commit(tmp_path: Path) -> None:
    instance = new_instance(tmp_path / "state")
    vault.build("alex", PASSWORD, FAST_KDF)
    assert list((tmp_path / "state").iterdir()) == []
    assert not instance.claimed()
