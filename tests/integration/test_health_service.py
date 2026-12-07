"""The health service on a real instance (HLT-006, HLT-008)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from autodo.core.health import Status
from autodo.core.vault import HEADER_NAME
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
    assert "this instance holds the write lease (single instance)" in result.summary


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
    assert "/settings/cloud" in result.hint


def test_distinct_filesystems_dedupes(tmp_path: Path) -> None:
    assert distinct_filesystems([tmp_path, tmp_path / "a", tmp_path / "b"]) == [tmp_path]
