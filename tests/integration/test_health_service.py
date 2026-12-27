"""The health service on a real instance (HLT-006, HLT-008)."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

import pytest

from autodo.core.health import Status
from autodo.core.vault import HEADER_NAME, PasskeySlot
from autodo.health import HealthService, distinct_filesystems
from tests.fixtures.cloud import fake_google
from tests.fixtures.instance import Claimed, claim

GIB = 1024**3


@pytest.mark.spec("HLT-008.a")
def test_healthy_backend(claimed: Claimed) -> None:
    result = HealthService(claimed.instance).run().results[0]
    assert result.name == "storage"
    assert result.status is Status.OK
    assert "local_dir" in result.summary
    assert str(claimed.state / "storage") in result.summary
    assert "this instance holds the write lease (single instance)" in result.summary
    assert claimed.instance.backend.list("health/") == []  # the probe cleaned up


@pytest.mark.spec("HLT-008.b")
def test_read_only_backend_fails(claimed: Claimed) -> None:
    if os.getuid() == 0:
        pytest.skip("root can write to a read-only folder")
    folder = claimed.state / "storage"
    assert claimed.instance.backend.list() is not None  # open it first: opening fixes the mode
    folder.chmod(0o500)
    try:
        result = HealthService(claimed.instance).run().results[0]
    finally:
        folder.chmod(0o700)
    assert result.status is Status.FAIL
    assert "cannot be written" in result.summary


@pytest.mark.spec("HLT-008.b")
def test_missing_or_foreign_header_fails(tmp_path: Path) -> None:
    first = claim(tmp_path / "one")
    other = claim(tmp_path / "two")
    backend = first.instance.backend
    backend.put(HEADER_NAME, other.instance.vault.header_bytes())
    result = HealthService(first.instance).run().results[0]
    assert result.status is Status.FAIL
    assert "another vault" in result.summary
    backend.delete(HEADER_NAME)
    result = HealthService(first.instance).run().results[0]
    assert result.status is Status.FAIL
    assert "holds no vault" in result.summary


@pytest.mark.spec("HLT-006.a", "HLT-006.c")
def test_disk_space_measures_state(claimed: Claimed) -> None:
    seen: list[Path] = []

    def statvfs(path: Path) -> os.statvfs_result:
        seen.append(path)
        blocks = 1000 * GIB // 4096
        avail = 1 * GIB // 4096
        return os.statvfs_result((4096, 4096, blocks, avail, avail, 0, 0, 0, 0, 255))

    service = HealthService(claimed.instance, statvfs, filesystems=list)
    result = next(r for r in service.run().results if r.name == "disk-space")
    assert seen == [claimed.state]
    assert result.status is Status.FAIL
    assert result.summary == f"{claimed.state}: 1.0 GiB free (0%)"


@pytest.mark.spec("HLT-008.a")
def test_healthy_backend_with_cloud_storage(claimed: Claimed) -> None:
    instance = claimed.instance
    instance.cloud.start("google_drive", "alex")
    while not instance.cloud.poll():
        pass
    result = HealthService(instance).run().results[0]
    assert result.status is Status.OK, result.summary
    assert "local_dir" in result.summary and "google_drive" in result.summary
    assert result.summary.endswith("this instance holds the write lease")


@pytest.mark.spec("HLT-008.b")
def test_expired_cloud_sign_in_fails_with_a_link(claimed: Claimed) -> None:
    instance = claimed.instance
    instance.cloud.start("google_drive", "alex")
    while not instance.cloud.poll():
        pass
    google = fake_google(instance)
    google.access_token = "ya29.another"  # noqa: S105 - synthetic; the stored one no longer works
    google.refresh_token = "1//revoked"  # noqa: S105 - synthetic
    instance.cloud._backend = None  # pyright: ignore[reportPrivateUsage] - as after a restart
    result = HealthService(instance).run().results[0]
    assert result.status is Status.FAIL
    assert "sign in again" in result.summary
    assert "Connections" in result.hint


def _connected_with_passkeys(claimed: Claimed) -> PasskeySlot:
    """Cloud storage and two passkeys; returns the first."""
    instance = claimed.instance
    instance.cloud.start("google_drive", "alex")
    while not instance.cloud.poll():
        pass
    made = [
        instance.vault.add_passkey(
            instance.keys,
            PasskeySlot(
                id=f"passkey-{label}",
                user="alex",
                credential_id=secrets.token_bytes(16),
                public_key=secrets.token_bytes(77),
                sign_count=0,
                host="autodo.example.com",
                label=label,
                added="2026-12-01T09:00:00+00:00",
                last_used=None,
                prf_salt=secrets.token_bytes(32),
                nonce=b"",
                wrapped=b"",
            ),
            secrets.token_bytes(32),
        )
        for label in ("laptop", "phone")
    ]
    return made[0]


@pytest.mark.spec("HLT-008.c")
def test_a_login_being_noted_is_no_problem(
    claimed: Claimed, monkeypatch: pytest.MonkeyPatch
) -> None:
    slot = _connected_with_passkeys(claimed)
    instance = claimed.instance
    during: list[tuple[Status, str]] = []
    upload = instance.cloud.header_changed

    def slow_upload(header: bytes) -> None:
        """The checks run while the note is still on its way to the cloud folder."""
        result = HealthService(instance).run().results[0]
        during.append((result.status, result.summary))
        upload(header)

    monkeypatch.setattr(instance.cloud, "header_changed", slow_upload)
    instance.vault.update_passkey(slot.id, 1, "2026-12-27T00:03:00+00:00")
    [(status, summary)] = during
    assert status is Status.OK, summary


@pytest.mark.spec("HLT-008.b")
@pytest.mark.parametrize("cloud", ["without the passkey", "unreadable"])
def test_a_cloud_header_that_unlocks_something_else_fails(claimed: Claimed, cloud: str) -> None:
    slot = _connected_with_passkeys(claimed)
    instance = claimed.instance
    header = instance.vault.header().without_passkey(slot.id).to_bytes()
    instance.cloud.backend().put("vault.json", b"{}" if cloud == "unreadable" else header)
    result = HealthService(instance).run().results[0]
    assert result.status is Status.FAIL
    assert "vault.json in Google Drive differs" in result.summary


def test_distinct_filesystems_dedupes(tmp_path: Path) -> None:
    assert distinct_filesystems([tmp_path, tmp_path / "a", tmp_path / "b"]) == [tmp_path]
