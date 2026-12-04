"""Backups on the vault with real restic in ``tmp_path`` (platform/backup-restore).

BAK-001 to BAK-009, VLT-004.a, CTR-006.d.
"""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from autodo import backups as backups_module
from autodo.adapters import restic as restic_module
from autodo.adapters.restic import ResticTarget
from autodo.adapters.sqlite.backup_copy import row_counts
from autodo.adapters.sqlite.store import connect
from autodo.backups import (
    HEADER_COPY,
    TAG,
    RestoreFailed,
    TargetRejected,
    _manifest_in,  # pyright: ignore[reportPrivateUsage]
    restore,
    verify_restore,
)
from autodo.core.backup import Manifest
from autodo.core.objects import ObjectStore
from autodo.instance import Instance, LoginFailed, LoginLocked
from autodo.ports.backup import RetentionPolicy
from autodo.ports.jobs import JobStatus
from tests.fixtures.instance import PASSWORD, Claimed, claim, new_instance, reopen

OBJECT = b"synthetic raw object for the backup tests"


@pytest.fixture(autouse=True)
def _require_restic() -> None:
    if shutil.which("restic") is None:
        pytest.fail("`restic` is required for this test; install it with apt (see README)")


@pytest.fixture
def target(tmp_path: Path) -> Path:
    return tmp_path / "backup"


def _ready(claimed: Claimed, target: Path) -> Instance:
    instance = claimed.instance
    ObjectStore(instance.backend, instance.keys).put(OBJECT)
    instance.backups.set_target("alex", str(target))
    return instance


def _repo(instance: Instance, target: Path) -> ResticTarget:
    return instance.backups.restic(target / "restic")


def _runs(instance: Instance, job: str) -> list[Any]:
    with instance.store.session() as session:
        return [r for r in session.list_job_runs() if r.job == job]


# ── BAK-001 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("BAK-001.a", "CFG-004.a")
def test_initialising_the_repository(claimed: Claimed, target: Path) -> None:
    instance = claimed.instance
    message = instance.backups.set_target("alex", str(target))
    assert message.startswith("created an encrypted backup repository")
    config = target / "restic" / "config"
    assert config.is_file()
    before = config.read_bytes()
    again = instance.backups.set_target("alex", str(target))
    assert again.startswith("found the backup repository")
    assert config.read_bytes() == before
    assert instance.backups.target() == target
    with instance.store.session() as session:
        events = [e.summary for e in session.list_events(0, 50)]
    assert events.count(f"alex set the backup target to {target}") == 1


@pytest.mark.spec("BAK-001.b")
@pytest.mark.parametrize("job", ["backup", "backup-check", "drill"])
def test_no_target_set(claimed: Claimed, job: str) -> None:
    outcome = claimed.instance.run_job(job)
    assert outcome.status is JobStatus.FAILED
    assert "no backup target is set" in outcome.message
    assert "settings page" in outcome.message


@pytest.mark.spec("BAK-001.d")
def test_a_repository_of_another_vault(tmp_path: Path, target: Path) -> None:
    first = claim(tmp_path / "one")
    first.instance.backups.set_target("alex", str(target))
    before = sorted(p.relative_to(target) for p in target.rglob("*"))
    second = claim(tmp_path / "two")
    with pytest.raises(TargetRejected, match="holds another instance's backups"):
        second.instance.backups.set_target("alex", str(target))
    assert sorted(p.relative_to(target) for p in target.rglob("*")) == before
    assert second.instance.backups.target() is None


@pytest.mark.spec("CFG-004.b")
def test_unsafe_targets_are_refused(claimed: Claimed, tmp_path: Path) -> None:
    instance = claimed.instance
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    for text, reason in (
        ("relative/backup", "not an absolute path"),
        (str(claimed.state / "backups"), "overlaps /state"),
        (str(instance.settings.storage.path / "b"), "overlaps"),
        (str(repo / "backup"), "git worktree"),
    ):
        with pytest.raises(TargetRejected, match=reason):
            instance.backups.set_target("alex", text)
    assert instance.backups.target() is None


# ── BAK-002, BAK-003 ────────────────────────────────────────────────────────
@pytest.mark.spec("BAK-002.a")
def test_consistent_copy_while_the_instance_writes(
    claimed: Claimed, target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    instance = _ready(claimed, target)
    key = instance.keys.db
    real_copy = backups_module.copy_database
    copies: list[Path] = []

    def copy_during_open_write(live: Path, copy: Path, k: bytes) -> None:
        writer = connect(live, key)
        writer.isolation_level = None
        writer.execute("BEGIN IMMEDIATE")
        writer.execute(
            "INSERT INTO setting (key, value, updated_at, updated_by, instance_id)"
            " VALUES ('uncommitted', 'x', 'now', 'test', 'x')"
        )
        try:
            real_copy(live, copy, k)
            shutil.copy(copy, copy.with_name("inspect.db"))
            copies.append(copy.with_name("inspect.db"))
        finally:
            writer.execute("ROLLBACK")
            writer.close()

    monkeypatch.setattr(backups_module, "copy_database", copy_during_open_write)
    assert instance.run_job("backup").status is JobStatus.SUCCEEDED
    # the staging folder is gone after the backup; inspect the copy restic got
    repo = _repo(instance, target)
    latest = repo.snapshots(TAG)[-1]
    scratch = claimed.state.parent / "inspect"
    repo.restore(latest.id, scratch)
    manifest = _manifest_in(scratch, latest)
    copy = scratch / Path(manifest.state_dir).relative_to("/") / "backup-staging/current/autodo.db"
    counts = row_counts(copy, key)
    connection = connect(copy, key, read_only=True)
    try:
        keys = [r[0] for r in connection.execute("SELECT key FROM setting")]
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        connection.close()
    assert "uncommitted" not in keys
    assert "backup.target" in keys
    assert counts["app_user"] == 1
    import sqlite3

    plain = sqlite3.connect(copy)
    with pytest.raises(sqlite3.DatabaseError):
        plain.execute("SELECT * FROM setting").fetchall()
    plain.close()


@pytest.mark.spec("BAK-002.b")
def test_manifest_contents(claimed: Claimed, target: Path) -> None:
    instance = _ready(claimed, target)
    assert instance.run_job("backup").status is JobStatus.SUCCEEDED
    repo = _repo(instance, target)
    latest = repo.snapshots(TAG)[-1]
    scratch = claimed.state.parent / "inspect"
    repo.restore(latest.id, scratch)
    manifest = _manifest_in(scratch, latest)
    assert manifest.instance_id == instance.instance_id
    assert manifest.vault_id == instance.keys.vault_id
    assert manifest.created_at == claimed.clock()
    assert len(manifest.objects) == 1
    assert list(manifest.objects.values()) == [__import__("hashlib").sha256(OBJECT).hexdigest()]
    assert verify_restore(scratch, manifest, instance.keys) == []
    assert f"manifest:{manifest.id}" in latest.tags
    # nothing staged stays behind in /state
    assert not (claimed.state / "backup-staging" / "current").exists()
    assert not list(claimed.state.rglob("manifest.json"))
    stray = [p for p in claimed.state.rglob("autodo.db*") if p.parent != claimed.state / "db"]
    assert stray == []  # only the live database files remain


@pytest.mark.spec("BAK-003.a")
def test_what_a_snapshot_contains(claimed: Claimed, target: Path) -> None:
    from autodo.adapters.tls import ensure_tls

    ensure_tls(claimed.state / "tls", [], claimed.clock)
    instance = _ready(claimed, target)
    instance.lockout.fail("login:alex")
    assert instance.run_job("backup").status is JobStatus.SUCCEEDED
    repo = _repo(instance, target)
    latest = repo.snapshots(TAG)[-1]
    files = set(repo.list_files(latest.id))
    state = str(claimed.state)
    storage = str(instance.settings.storage.path)
    assert f"{state}/backup-staging/current/autodo.db" in files
    assert f"{state}/backup-staging/current/manifest.json" in files
    assert f"{state}/instance.json" in files
    assert f"{state}/tls/ca.pem" in files
    assert f"{storage}/vault/header.json" in files
    assert any(f.startswith(f"{storage}/objects/") for f in files)
    assert f"{state}/db/autodo.db" not in files
    assert f"{state}/lockout.json" not in files
    assert f"{state}/setup.json" not in files
    assert TAG in latest.tags


@pytest.mark.spec("BAK-003.b", "VLT-004.a", "CTR-006.d")
def test_the_password_is_not_exposed(
    claimed: Claimed, target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[list[str], dict[str, str], str | None]] = []
    real_run = restic_module.processes.run

    def spy(argv: list[str], *args: Any, **kwargs: Any) -> Any:
        calls.append((list(argv), dict(kwargs.get("env") or {}), kwargs.get("input")))
        return real_run(argv, *args, **kwargs)

    monkeypatch.setattr(restic_module.processes, "run", spy)
    monkeypatch.setenv("RESTIC_PASSWORD", "from-the-environment")
    instance = _ready(claimed, target)
    for job in ("backup", "backup-check", "drill"):
        assert instance.run_job(job).status is JobStatus.SUCCEEDED, _runs(instance, job)
    password = instance.keys.restic_password
    restic_calls = [c for c in calls if c[0][0] == "restic"]
    assert len(restic_calls) >= 6
    for argv, env, stdin in restic_calls:
        assert not any(password in part for part in argv)
        assert "--password-command" not in argv
        assert not any(part.startswith("--password") for part in argv)
        assert not any(k.startswith("RESTIC_PASSWORD") for k in env)
        assert not any(password in v for v in env.values())
        assert stdin is not None and stdin.splitlines()[0] == password


# ── BAK-004 ─────────────────────────────────────────────────────────────────
def _expected_kept(times: list[datetime], policy: RetentionPolicy) -> set[datetime]:
    """restic's bucket algorithm, written independently for the test."""
    rules = [
        (policy.daily, lambda t: t.strftime("%Y-%m-%d")),
        (policy.weekly, lambda t: "%d-%02d" % t.isocalendar()[:2]),  # noqa: UP031
        (policy.monthly, lambda t: t.strftime("%Y-%m")),
        (policy.yearly, lambda t: t.strftime("%Y")),
    ]
    remaining = [count for count, _ in rules]
    last: list[str | None] = [None] * len(rules)
    kept: set[datetime] = set()
    for t in sorted(times, reverse=True):
        for i, (_, bucket) in enumerate(rules):
            key = bucket(t)
            if remaining[i] > 0 and key != last[i]:
                kept.add(t)
                last[i] = key
                remaining[i] -= 1
    return kept


@pytest.mark.spec("BAK-004.a")
def test_retention_policy_is_applied(claimed: Claimed, target: Path, tmp_path: Path) -> None:
    instance = _ready(claimed, target)
    repo = _repo(instance, target)
    payload = tmp_path / "payload"
    payload.mkdir()
    (payload / "file.txt").write_text("synthetic")
    yearly = [datetime(year, 6, 1, 12, tzinfo=UTC) for year in range(2014, 2026)]
    daily = [datetime(2026, 11, 30, 12, tzinfo=UTC) - timedelta(days=i) for i in range(6)]
    for when in yearly + daily:
        repo.backup([payload], [], [TAG], time=when)
    repo.forget(RetentionPolicy(), TAG)
    remaining = {s.time.astimezone(UTC) for s in repo.snapshots(TAG)}
    assert remaining == _expected_kept(yearly + daily, RetentionPolicy())
    assert datetime(2014, 6, 1, 12, tzinfo=UTC) not in remaining


# ── BAK-005, BAK-006 ────────────────────────────────────────────────────────
def _restored(claimed: Claimed, target: Path) -> tuple[Path, Manifest, Instance]:
    instance = _ready(claimed, target)
    assert instance.run_job("backup").status is JobStatus.SUCCEEDED
    repo = _repo(instance, target)
    latest = repo.snapshots(TAG)[-1]
    scratch = claimed.state.parent / "restored"
    repo.restore(latest.id, scratch)
    return scratch, _manifest_in(scratch, latest), instance


@pytest.mark.spec("BAK-005.a")
def test_a_complete_restore_verifies(claimed: Claimed, target: Path) -> None:
    scratch, manifest, instance = _restored(claimed, target)
    assert verify_restore(scratch, manifest, instance.keys) == []


@pytest.mark.spec("BAK-005.b")
@pytest.mark.parametrize("damage", ["missing-object", "flipped-byte", "row-count"])
def test_a_damaged_restore_fails(claimed: Claimed, target: Path, damage: str) -> None:
    scratch, manifest, instance = _restored(claimed, target)
    storage = scratch / Path(manifest.storage_dir).relative_to("/")
    (name,) = manifest.objects
    obj = storage / name
    obj.chmod(0o600)
    if damage == "missing-object":
        obj.unlink()
        expected = "is missing or does not decrypt"
    elif damage == "flipped-byte":
        content = bytearray(obj.read_bytes())
        content[20] ^= 0x01
        obj.write_bytes(bytes(content))
        expected = "is missing or does not decrypt"
    else:
        copy = (
            scratch / Path(manifest.state_dir).relative_to("/") / "backup-staging/current/autodo.db"
        )
        connection = connect(copy, instance.keys.db)
        connection.execute("DELETE FROM audit_event WHERE id = (SELECT max(id) FROM audit_event)")
        connection.commit()
        connection.close()
        expected = "table audit_event: manifest has"
    problems = verify_restore(scratch, manifest, instance.keys)
    assert any(expected in p for p in problems), problems


@pytest.mark.spec("BAK-006.a")
def test_a_successful_drill(claimed: Claimed, target: Path) -> None:
    instance = _ready(claimed, target)
    assert instance.run_job("backup").status is JobStatus.SUCCEEDED
    outcome = instance.run_job("drill")
    assert outcome.status is JobStatus.SUCCEEDED, outcome.message
    snapshot = _repo(instance, target).snapshots(TAG)[-1]
    assert f"restored snapshot {snapshot.id[:8]}" in outcome.message
    assert not list((claimed.state / "backup-staging").glob("drill-*"))


@pytest.mark.spec("BAK-006.b")
def test_a_damaged_repository_fails_the_drill(claimed: Claimed, target: Path) -> None:
    instance = _ready(claimed, target)
    assert instance.run_job("backup").status is JobStatus.SUCCEEDED
    packs = sorted((target / "restic" / "data").glob("*/*"), key=lambda p: p.stat().st_size)
    pack = packs[-1]
    pack.chmod(0o600)
    content = bytearray(pack.read_bytes())
    content[len(content) // 2] ^= 0xFF
    pack.write_bytes(bytes(content))
    outcome = instance.run_job("drill")
    assert outcome.status is JobStatus.FAILED
    assert "restic check failed" in outcome.message
    assert not list((claimed.state / "backup-staging").glob("drill-*"))


# ── BAK-008 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("BAK-008.a")
def test_the_header_copy_follows_the_header(claimed: Claimed, target: Path) -> None:
    instance = claimed.instance
    instance.backups.set_target("alex", str(target))
    copy = target / HEADER_COPY
    assert copy.read_bytes() == instance.vault.header_bytes()
    instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    assert copy.read_bytes() == instance.vault.header_bytes()
    assert "sam" in json.loads(copy.read_bytes())["slots"][-1]["user"]
    header, key = instance.vault.replace_recovery_key(instance.keys)
    instance.replace_recovery_key("alex", header)
    assert copy.read_bytes() == instance.vault.header_bytes()
    from autodo.core.vault import Header, decode_recovery_key, unwrap

    copied = Header.from_bytes(copy.read_bytes())
    slot = copied.recovery_slot
    assert slot is not None
    assert unwrap(copied.vault_id, slot, decode_recovery_key(key)) == instance.keys.data_key


# ── BAK-009 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("BAK-009.a")
def test_restoring_on_a_new_machine(tmp_path: Path, target: Path) -> None:
    from autodo.adapters.tls import ensure_tls

    old = claim(tmp_path / "old-state")
    ensure_tls(old.state / "tls", [], old.clock)
    instance = _ready(old, target)
    instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    assert instance.run_job("backup").status is JobStatus.SUCCEEDED
    old_id, old_name = instance.instance_id, instance.instance_name()
    old_ca = (old.state / "tls" / "ca.pem").read_bytes()
    instance.close()
    shutil.rmtree(old.state)  # the old machine is gone

    fresh = new_instance(tmp_path / "new-state", old.clock)
    message = restore(fresh, str(target), old.recovery_key)
    assert message.startswith("restored the backup from")
    assert fresh.claimed()
    assert fresh.instance_id == old_id
    assert fresh.instance_name() == old_name
    assert fresh.settings.storage.path == tmp_path / "new-state" / "storage"
    assert ObjectStore(fresh.backend, fresh.keys).contents()
    with fresh.store.session() as session:
        (event, *_) = session.list_events(0, 5)
    assert (event.actor, event.kind) == ("recovery", "restore")
    assert (fresh.paths.tls / "ca.pem").read_bytes() == old_ca
    again = Instance(fresh.paths.root, old.clock, fresh.options)
    fresh.close()
    again.login("alex", PASSWORD)
    again.login("sam", PASSWORD)
    assert not list(fresh.paths.staging.glob("restore-*"))
    again.close()


@pytest.mark.spec("BAK-009.b")
def test_wrong_key_or_damaged_backup(tmp_path: Path, target: Path) -> None:
    old = claim(tmp_path / "old-state")
    instance = _ready(old, target)
    assert instance.run_job("backup").status is JobStatus.SUCCEEDED
    instance.close()
    fresh = new_instance(tmp_path / "new-state", old.clock)

    def untouched() -> set[str]:
        return {
            p.name for p in fresh.paths.root.rglob("*") if p.is_file() and p.name != "lockout.json"
        }

    before = untouched()
    with pytest.raises(LoginFailed):
        restore(fresh, str(target), "AAAA-" * 12 + "AAAA")
    with pytest.raises(RestoreFailed, match=r"has no vault-header\.json"):
        restore(fresh, str(tmp_path / "elsewhere"), old.recovery_key)
    # damage the newest object pack so the restore cannot verify
    packs = sorted((target / "restic" / "data").glob("*/*"), key=lambda p: p.stat().st_size)
    for pack in packs:
        pack.chmod(0o600)
        content = bytearray(pack.read_bytes())
        content[len(content) // 2] ^= 0xFF
        pack.write_bytes(bytes(content))
    with pytest.raises(RestoreFailed):
        restore(fresh, str(target), old.recovery_key)
    assert untouched() == before
    assert not fresh.claimed()
    for _ in range(4):  # with the first one above, five wrong keys
        with pytest.raises(LoginFailed):
            restore(fresh, str(target), "AAAA-" * 12 + "AAAA")
    with pytest.raises(LoginLocked):  # locked even with the right key (VLT-005.b)
        restore(fresh, str(target), old.recovery_key)


@pytest.mark.spec("BAK-009.c")
def test_storage_folder_must_be_free(tmp_path: Path, target: Path) -> None:
    storage = tmp_path / "mnt" / "shared-storage"
    old = claim(tmp_path / "old-state", storage=storage)
    instance = _ready(old, target)
    assert instance.run_job("backup").status is JobStatus.SUCCEEDED
    instance.close()
    fresh = new_instance(tmp_path / "new-state", old.clock)
    with pytest.raises(RestoreFailed, match="must be mounted and empty"):
        restore(fresh, str(target), old.recovery_key)  # still holds the old files
    shutil.rmtree(storage)
    with pytest.raises(RestoreFailed, match="must be mounted and empty"):
        restore(fresh, str(target), old.recovery_key)  # missing
    assert not fresh.paths.instance_file.exists()
    storage.mkdir()
    restore(fresh, str(target), old.recovery_key)
    assert fresh.claimed()
    assert (storage / "vault" / "header.json").is_file()
    fresh.close()


@pytest.mark.spec("BAK-001.a")
def test_reopened_instance_keeps_its_target(claimed: Claimed, target: Path) -> None:
    claimed.instance.backups.set_target("alex", str(target))
    again = reopen(claimed)
    again.login("alex", PASSWORD)
    assert again.backups.target() == target
    again.close()
