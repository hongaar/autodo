"""Cloud storage on a real instance: connecting, sync, retention (platform/storage-backends).

Google Drive is an in-memory fake of its API; Proton Drive a fake of its CLI. Synthetic only.
"""

from __future__ import annotations

import json
import shutil
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo import cloud as cloud_module
from autodo.adapters.sqlite.store import connect
from autodo.cloud import CloudRefused
from autodo.core import generations, objects, redaction
from autodo.core.generations import Manifest
from autodo.core.objects import ObjectStore
from autodo.core.vault import Header
from autodo.instance import Instance
from autodo.ports.jobs import JobStatus
from tests.fixtures.cloud import FakeProton, drivers
from tests.fixtures.fake_drive import FakeGoogle
from tests.fixtures.instance import INSTANCE_NAME, PASSWORD, Claimed, claim, reopen
from tests.fixtures.scopes import line
from tests.fixtures.site import make_site

MARKER = "synthetic-marker-7f3a"
OBJECT = f"synthetic raw object {MARKER}".encode()


@pytest.fixture
def google() -> FakeGoogle:
    return FakeGoogle()


@pytest.fixture
def cloudy(tmp_path: Path, google: FakeGoogle) -> Iterator[Claimed]:
    proton = FakeProton(tmp_path / "proton")
    result = claim(tmp_path / "state", cloud_drivers=drivers(google, proton))
    yield result
    result.instance.close()


def connect_google(instance: Instance) -> None:
    instance.cloud.start("google_drive", "alex")
    for _ in range(400):
        if instance.cloud.poll():
            return
        time.sleep(0.025)
    raise AssertionError("not connected")


def files(google: FakeGoogle, instance: Instance) -> dict[str, bytes]:
    return google.content(instance.keys.vault_id)


def events(instance: Instance) -> list[str]:
    with instance.store.session() as session:
        return [line(e) for e in session.list_events(0, 200)]


def manifest(instance: Instance, cloud: dict[str, bytes]) -> Manifest:
    gen = generations.newest(cloud, instance.instance_id)
    assert gen is not None
    text = objects.decrypt(instance.keys, gen.manifest, cloud[gen.manifest])
    return Manifest.from_json(text.decode())


# ── connecting (STO-004, STO-006) ───────────────────────────────────────────
@pytest.mark.spec("STO-006.a", "STO-004.a")
def test_connecting_creates_the_folder_and_stores_settings(
    cloudy: Claimed, google: FakeGoogle
) -> None:
    instance = cloudy.instance
    connect_google(instance)
    assert instance.cloud.connected()
    settings = json.loads(instance.paths.instance_file.read_text())
    assert settings["cloud"] == {"driver": "google_drive", "account": "alex@example.com"}
    assert google.folder(instance.keys.vault_id) is not None
    assert files(google, instance)[generations.VAULT_HEADER] == instance.vault.header_bytes()
    assert any(
        e == "cloud.connected account=alex@example.com service=Google Drive"
        for e in events(instance)
    )
    again = reopen(cloudy)
    try:
        again.login("alex", PASSWORD)
        assert again.cloud.connected()
    finally:
        again.close()


@pytest.mark.spec("STO-015.b", "VLT-004.b")
def test_tokens_never_land_in_state_in_plain_text(cloudy: Claimed, google: FakeGoogle) -> None:
    instance = cloudy.instance
    connect_google(instance)
    instance.run_job("sync")
    for token in (google.refresh_token, google.access_token):
        assert redaction.redact(f"error near {token}") == "error near [secret]"
    for path in cloudy.state.rglob("*"):
        if path.is_file():
            data = path.read_bytes()
            assert google.refresh_token.encode() not in data, path
            assert google.access_token.encode() not in data, path


@pytest.mark.spec("STO-006.c")
def test_another_vaults_folder_is_left_alone(
    tmp_path: Path, cloudy: Claimed, google: FakeGoogle
) -> None:
    first = cloudy.instance
    connect_google(first)
    first.run_job("sync")
    before = dict(files(google, first))
    other = claim(tmp_path / "other", cloud_drivers=drivers(google, FakeProton(tmp_path / "p2")))
    try:
        connect_google(other.instance)
        other.instance.run_job("sync")
        assert files(google, first) == before
        assert other.instance.keys.vault_id != first.keys.vault_id
        assert files(google, other.instance)
    finally:
        other.instance.close()


@pytest.mark.spec("STO-018.b")
def test_disconnecting_keeps_the_cloud_copy(cloudy: Claimed, google: FakeGoogle) -> None:
    instance = cloudy.instance
    connect_google(instance)
    instance.run_job("sync")
    before = dict(files(google, instance))
    instance.cloud.disconnect("alex")
    assert not instance.cloud.connected()
    assert not instance.cloud.credentials_file.exists()
    assert files(google, instance) == before
    assert "sync" not in instance.job_intervals()
    assert any(e == "cloud.disconnected service=Google Drive" for e in events(instance))
    site = make_site(instance, cloudy.clock)
    storage = site.logged_in().get("/api/office/connections").json()["storage"]
    assert (storage["where"], storage["cloud"]) == ("this_computer", None)


def connect_proton(instance: Instance) -> None:
    instance.cloud.start("proton_drive", "alex")
    for _ in range(400):
        if instance.cloud.poll():
            return
        time.sleep(0.025)
    raise AssertionError("Proton Drive did not connect")


@pytest.mark.spec("STO-019.a")
def test_two_services_at_once(cloudy: Claimed) -> None:
    instance = cloudy.instance
    connect_google(instance)
    connect_proton(instance)
    assert [d.driver for d in instance.cloud.services()] == ["google_drive", "proton_drive"]
    assert all(d.account for d in instance.cloud.services())
    assert instance.cloud.label() == "Google Drive"
    with pytest.raises(CloudRefused, match="already connected"):
        instance.cloud.start("google_drive", "alex")


@pytest.mark.spec("STO-019.b")
def test_disconnecting_one_leaves_the_other(tmp_path: Path, cloudy: Claimed) -> None:
    instance = cloudy.instance
    connect_google(instance)
    connect_proton(instance)
    instance.cloud.set_backup("proton_drive", "alex")
    instance.cloud.disconnect("alex", "google_drive")
    assert [d.driver for d in instance.cloud.services()] == ["proton_drive"]
    assert instance.cloud.credentials_path("proton_drive").is_file()
    assert not instance.cloud.credentials_path("google_drive").exists()
    outcome = instance.run_job("sync")
    assert outcome.status is JobStatus.SUCCEEDED, outcome.message
    assert "vault.json" in {
        p.name for p in FakeProton(tmp_path / "proton").folder(instance.keys.vault_id).iterdir()
    }


@pytest.mark.spec("STO-018.d")
def test_choosing_where_the_backup_goes(
    tmp_path: Path, cloudy: Claimed, google: FakeGoogle
) -> None:
    instance = cloudy.instance
    connect_google(instance)
    connect_proton(instance)
    assert instance.run_job("sync").status is JobStatus.SUCCEEDED
    before = dict(files(google, instance))
    instance.cloud.set_backup("proton_drive", "alex")
    ObjectStore(instance.backend, instance.keys).put(OBJECT)
    outcome = instance.run_job("sync")
    assert outcome.status is JobStatus.SUCCEEDED, outcome.message
    stored = {
        p.name for p in FakeProton(tmp_path / "proton").folder(instance.keys.vault_id).iterdir()
    }
    assert any(n.startswith("objects~") for n in stored)
    assert files(google, instance) == before
    assert any(e == "cloud.backup_to service=Proton Drive" for e in events(instance))


@pytest.mark.spec("STO-020.a")
def test_following_the_sign_in_does_not_wait(
    cloudy: Claimed, monkeypatch: pytest.MonkeyPatch
) -> None:
    instance = cloudy.instance
    driver = instance.cloud.drivers["google_drive"]
    opening = driver.open
    release = threading.Event()
    opened = threading.Event()

    def slow_open(*args: object, **kwargs: object) -> object:
        release.wait(30)
        try:
            return opening(*args, **kwargs)  # type: ignore[arg-type]
        finally:
            opened.set()

    monkeypatch.setattr(driver, "open", slow_open)
    instance.cloud.start("google_drive", "alex")
    started = time.monotonic()
    while not instance.cloud.connecting():
        assert not instance.cloud.poll()
        assert time.monotonic() - started < 5
    site = make_site(instance, cloudy.clock)
    answer = site.logged_in().get("/api/office/connections/storage").json()
    assert not opened.is_set(), "the answer waited for the sign-in to finish"
    assert answer["connecting"] is True
    release.set()
    for _ in range(400):
        if instance.cloud.poll():
            break
        time.sleep(0.025)
    answer = site.logged_in().get("/api/office/connections/storage").json()
    assert (answer["connecting"], [d["id"] for d in answer["services"]]) == (
        False,
        ["google_drive"],
    )


# ── what is kept, and the sync job (STO-007, STO-008) ───────────────────────
@pytest.mark.spec("STO-007.a")
def test_folder_layout(cloudy: Claimed, google: FakeGoogle) -> None:
    instance = cloudy.instance
    store = ObjectStore(instance.backend, instance.keys)
    store.put(OBJECT)
    store.put(b"second synthetic object")
    connect_google(instance)
    google.drop(instance.keys.vault_id, "inbox/dropped", b"left alone")
    assert instance.run_job("sync").status is JobStatus.SUCCEEDED
    names = sorted(files(google, instance))
    me = generations.instance_prefix(instance.instance_id)
    gen = generations.newest(names, instance.instance_id)
    assert gen is not None
    assert names == sorted(
        [
            generations.VAULT_HEADER,
            *instance.backend.list(objects.PREFIX),
            f"{me}instance.json.enc",
            f"{me}lease.json.enc",
            gen.database,
            gen.manifest,
            "inbox/dropped",
        ]
    )
    assert files(google, instance)["inbox/dropped"] == b"left alone"


@pytest.mark.spec("STO-007.b", "VLT-006.c")
def test_everything_but_the_header_is_ciphertext(cloudy: Claimed, google: FakeGoogle) -> None:
    instance = cloudy.instance
    ObjectStore(instance.backend, instance.keys).put(OBJECT)
    instance.scopes.add_scope("alex", f"Area {MARKER}")
    connect_google(instance)
    instance.run_job("sync")
    for name, data in files(google, instance).items():
        assert MARKER.encode() not in data, name
        assert INSTANCE_NAME.encode() not in data, name
        for key in (cloudy.recovery_key, cloudy.recovery_key.replace("-", "")):
            assert key.encode() not in data, name
    header = Header.from_bytes(files(google, instance)[generations.VAULT_HEADER])
    assert header.vault_id == instance.keys.vault_id


@pytest.mark.spec("STO-007.c", "VLT-005.c")
def test_the_header_copy_follows_the_vault(cloudy: Claimed, google: FakeGoogle) -> None:
    instance = cloudy.instance
    connect_google(instance)
    instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    assert files(google, instance)[generations.VAULT_HEADER] == instance.vault.header_bytes()
    header, key = instance.vault.replace_recovery_key(instance.keys)
    instance.replace_recovery_key("alex", header)
    cloud = Header.from_bytes(files(google, instance)[generations.VAULT_HEADER])
    assert cloud == instance.vault.header()
    assert key not in files(google, instance)[generations.VAULT_HEADER].decode()


@pytest.mark.spec("STO-008.a", "JOB-001.a", "USR-006.b")
def test_changes_reach_the_cloud(cloudy: Claimed, google: FakeGoogle) -> None:
    instance = cloudy.instance
    connect_google(instance)
    first = instance.run_job("sync")
    assert first.status is JobStatus.SUCCEEDED
    sha = ObjectStore(instance.backend, instance.keys).put(OBJECT)
    outcome = instance.run_job("sync", started_by="user:alex")
    assert outcome.status is JobStatus.SUCCEEDED
    assert "published generation 2" in outcome.message
    cloud = files(google, instance)
    assert objects.object_name(instance.keys, sha) in cloud
    assert objects.object_name(instance.keys, sha) in manifest(instance, cloud).objects
    latest = instance.histories()["sync"].latest
    assert latest is not None
    assert (latest.actor, latest.instance_id, latest.started_by) == (
        "job:sync",
        instance.instance_id,
        "user:alex",
    )


@pytest.mark.spec("STO-008.b")
def test_nothing_changed_means_no_new_generation(cloudy: Claimed, google: FakeGoogle) -> None:
    instance = cloudy.instance
    connect_google(instance)
    instance.run_job("sync")
    before = sorted(files(google, instance))
    outcome = instance.run_job("sync")
    assert outcome.status is JobStatus.SUCCEEDED
    assert "up to date" in outcome.message
    assert sorted(files(google, instance)) == before


@pytest.mark.spec("STO-008.c", "STO-009.a", "JOB-001.b")
def test_an_interrupted_sync_leaves_the_previous_generation(
    cloudy: Claimed, google: FakeGoogle
) -> None:
    instance = cloudy.instance
    connect_google(instance)
    instance.run_job("sync")
    instance.scopes.add_scope("alex", "Garden")
    instance.run_job("sync")
    cloud = files(google, instance)
    gen2 = generations.newest(cloud, instance.instance_id)
    assert gen2 is not None and gen2.seq == 2
    assert generations.complete(cloud) == [gen2]  # generation 1 is gone
    instance.scopes.add_scope("alex", "Example BV")
    google.fail_upload = lambda name: name.endswith(generations.MANIFEST_SUFFIX)
    failed = instance.run_job("sync")
    assert failed.status is JobStatus.FAILED
    assert "Google Drive answered 500" in failed.message
    cloud = files(google, instance)
    assert generations.complete(cloud) == [gen2]
    google.fail_upload = lambda name: False
    assert instance.run_job("sync").status is JobStatus.SUCCEEDED
    cloud = files(google, instance)
    (newest,) = generations.complete(cloud)
    assert newest.seq == 4 and newest.parent == gen2.token
    assert not [n for n in cloud if (p := generations.parse(n)) and p[0] != newest]


@pytest.mark.spec("STO-009.a")
def test_objects_listed_by_no_kept_generation_are_removed(
    cloudy: Claimed, google: FakeGoogle
) -> None:
    instance = cloudy.instance
    store = ObjectStore(instance.backend, instance.keys)
    sha = store.put(OBJECT)
    connect_google(instance)
    instance.run_job("sync")
    name = objects.object_name(instance.keys, sha)
    assert name in files(google, instance)
    instance.backend.delete(name)  # gone locally, e.g. replaced by a correction
    instance.scopes.default_area()
    instance.run_job("sync")
    assert name not in files(google, instance)


@pytest.mark.spec("STO-010.a")
def test_consistent_copy_while_the_instance_writes(
    cloudy: Claimed, google: FakeGoogle, monkeypatch: pytest.MonkeyPatch
) -> None:
    instance = cloudy.instance
    connect_google(instance)
    key = instance.keys.db
    real_copy = cloud_module.copy_database
    inspected: list[Path] = []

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
            shutil.copy(copy, instance.paths.root.parent / "inspect.db")
            inspected.append(instance.paths.root.parent / "inspect.db")
        finally:
            writer.execute("ROLLBACK")
            writer.close()

    monkeypatch.setattr(cloud_module, "copy_database", copy_during_open_write)
    assert instance.run_job("sync").status is JobStatus.SUCCEEDED
    cloud = files(google, instance)
    gen = generations.newest(cloud, instance.instance_id)
    assert gen is not None
    copy = objects.decrypt(instance.keys, gen.database, cloud[gen.database])
    assert copy == inspected[0].read_bytes()
    connection = connect(inspected[0], key, read_only=True)
    try:
        keys = [r[0] for r in connection.execute("SELECT key FROM setting")]
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        connection.close()
    assert "uncommitted" not in keys
    found = manifest(instance, cloud)
    assert found.row_counts["app_user"] == 1
    leftovers = [p for p in instance.paths.staging.rglob("*") if p.is_file()]
    assert leftovers == []


# ── Proton Drive end to end, through its CLI ────────────────────────────────
@pytest.mark.spec("CTR-006.d")
def test_proton_sync_takes_its_session_from_the_vault(tmp_path: Path, google: FakeGoogle) -> None:
    proton = FakeProton(tmp_path / "proton")
    claimed = claim(tmp_path / "state", cloud_drivers=drivers(google, proton))
    instance = claimed.instance
    try:
        instance.cloud.start("proton_drive", "alex")
        for _ in range(200):
            if instance.cloud.poll():
                break
            time.sleep(0.05)
        ObjectStore(instance.backend, instance.keys).put(OBJECT)
        outcome = instance.run_job("sync")
        assert outcome.status is JobStatus.SUCCEEDED, outcome.message
        stored = {p.name for p in proton.folder(instance.keys.vault_id).iterdir()}
        assert "vault.json" in stored
        assert any(n.startswith("objects~") for n in stored)
        for call in proton.calls():
            env = call["env"]
            assert isinstance(env, dict)
            assert "PASSWORD_STORE_DIR" not in env and "GNUPGHOME" not in env
    finally:
        instance.close()


@pytest.mark.spec("STO-003.a")
def test_the_lease_is_always_held_without_cloud_storage(cloudy: Claimed) -> None:
    from autodo.ports.lease import SINGLE_INSTANCE_TEXT

    instance = cloudy.instance
    assert not instance.cloud.connected()
    assert instance.ready() and instance.holds_lease()
    assert instance.lease.describe() == SINGLE_INSTANCE_TEXT
    assert instance.run_job("deadlines").status.value == "succeeded"
