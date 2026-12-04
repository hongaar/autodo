"""Start-up storage checks and the optional mounts (CTR-003, ING-001.d, BAK-001.c)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from autodo.adapters.container.layout import default_gateway, mount_points
from autodo.adapters.container.storage import StorageError, check_storage
from autodo.cli import main
from tests.fixtures.container import GATEWAY, FakeContainer, fake_container, mountinfo_line


def _files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*"))


def _run(container: FakeContainer, monkeypatch: pytest.MonkeyPatch) -> int:
    for name, value in container.env().items():
        monkeypatch.setenv(name, value)
    return main(["run", "--port", "1"])  # port 1 would fail loudly if it ever got that far


@pytest.mark.spec("CTR-003.a")
def test_state_must_be_a_mount(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    container = fake_container(tmp_path, state_mounted=False)
    before = _files(container.state)

    assert _run(container, monkeypatch) != 0

    err = capsys.readouterr().err
    assert "is not a mounted volume" in err
    assert f"-v autodo-state:{container.state}" in err
    assert _files(container.state) == before == []


@pytest.mark.spec("CTR-003.b")
def test_state_must_be_writable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    if os.geteuid() == 0:
        pytest.skip("root can write anywhere")
    container = fake_container(tmp_path)
    container.state.chmod(0o500)
    try:
        assert _run(container, monkeypatch) != 0
    finally:
        container.state.chmod(0o700)
    err = capsys.readouterr().err
    assert "is not writable" in err
    assert f"uid {os.getuid()}" in err
    assert f"owned by uid {os.getuid()}" in err
    assert _files(container.state) == []


@pytest.mark.spec("CTR-003.c")
@pytest.mark.parametrize("where", ["state", "backup", "shared", "parent"])
def test_data_inside_a_worktree_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    where: str,
) -> None:
    container = fake_container(tmp_path)
    shared = container.mounts / "shared"
    backup = container.mounts / "backup"
    if where == "backup":
        (backup / ".git").mkdir(parents=True)
        repo = backup
        container.mount(container.state, backup)
    elif where == "state":
        (container.state / ".git").mkdir()
        repo = container.state
        container.mount(container.state)
    elif where == "shared":
        (shared / ".git").mkdir(parents=True)
        repo = shared
        container.mount(container.state, shared)
    else:
        repo = tmp_path
        (tmp_path / ".git").mkdir()
    before = _files(container.state)

    assert _run(container, monkeypatch) != 0

    err = capsys.readouterr().err
    assert str(repo) in err
    assert "worktree" in err
    assert _files(container.state) == before


@pytest.mark.spec("CTR-003.d")
def test_valid_storage_passes(tmp_path: Path) -> None:
    container = fake_container(tmp_path)
    check_storage(container.layout())  # no optional mounts
    m = container.mounts
    container.mount(container.state, m / "backup", m / "shared")
    check_storage(container.layout())
    assert list(container.state.iterdir()) == []  # the write probe left nothing behind


@pytest.mark.spec("CTR-003.d")
def test_unmounted_optional_folders_are_ignored(tmp_path: Path) -> None:
    container = fake_container(tmp_path)
    (container.mounts / "shared" / ".git").mkdir(parents=True)  # present, but not mounted
    check_storage(container.layout())


def test_mountinfo_and_routes_parsing(tmp_path: Path) -> None:
    info = tmp_path / "mountinfo"
    info.write_text(mountinfo_line(1, Path("/my state")) + "garbage\n", encoding="utf-8")
    assert mount_points(info) == {Path("/my state")}
    assert mount_points(tmp_path / "missing") == frozenset()
    container = fake_container(tmp_path / "c")
    assert default_gateway(container.routes) == GATEWAY
    assert default_gateway(tmp_path / "missing") is None
    with pytest.raises(StorageError):
        check_storage(fake_container(tmp_path / "d", state_mounted=False).layout())
