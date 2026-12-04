"""The health service on a real instance (HLT-006, HLT-008)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from autodo.core.health import Status
from autodo.core.vault import HEADER_NAME
from autodo.health import HealthService, distinct_filesystems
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
def test_disk_space_measures_state_storage_and_target(claimed: Claimed, tmp_path: Path) -> None:
    import shutil

    if shutil.which("restic") is None:
        pytest.fail("`restic` is required for this test")
    target = tmp_path / "backup"
    claimed.instance.backups.set_target("alex", str(target))
    seen: list[Path] = []

    def statvfs(path: Path) -> os.statvfs_result:
        seen.append(path)
        free = 1 if path == target else 500
        blocks = 1000 * GIB // 4096
        avail = free * GIB // 4096
        return os.statvfs_result((4096, 4096, blocks, avail, avail, 0, 0, 0, 0, 255))

    # pretend each path is its own filesystem, as with separate mounts in the container
    service = HealthService(claimed.instance, statvfs, filesystems=list)
    result = next(r for r in service.run().results if r.name == "disk-space")
    assert seen == [claimed.state, claimed.state / "storage", target]
    assert result.status is Status.FAIL
    assert result.summary == f"{target}: 1.0 GiB free (0%)"
    seen.clear()
    target.rename(tmp_path / "moved")  # paths still measured as configured
    service.run()
    assert target in seen


def test_distinct_filesystems_dedupes(tmp_path: Path) -> None:
    assert distinct_filesystems([tmp_path, tmp_path / "a", tmp_path / "b"]) == [tmp_path]
