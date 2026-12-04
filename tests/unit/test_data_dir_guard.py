"""Data directory guard (platform/repo-guardrails GRD-005)."""

from __future__ import annotations

from pathlib import Path

import pytest

from autodo.cli import main
from autodo.config import DATA_DIR_ENV, resolve_data_dir


def _make_worktree(root: Path, *, linked: bool = False) -> Path:
    root.mkdir(parents=True)
    if linked:
        (root / ".git").write_text("gitdir: /elsewhere/.git/worktrees/x\n")
    else:
        (root / ".git").mkdir()
    return root


@pytest.mark.spec("GRD-005.a")
@pytest.mark.parametrize("linked", [False, True], ids=["main-worktree", "linked-worktree"])
def test_data_dir_inside_worktree_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    linked: bool,
) -> None:
    repo = _make_worktree(tmp_path / "repo", linked=linked)
    data_dir = repo / "data"
    monkeypatch.setenv(DATA_DIR_ENV, str(data_dir))

    code = main(["--version"])

    err = capsys.readouterr()
    assert code != 0
    assert str(data_dir) in err.err
    assert str(repo) in err.err
    assert err.out == ""


@pytest.mark.spec("GRD-005.b")
def test_symlink_into_worktree_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _make_worktree(tmp_path / "repo")
    target = repo / "data"
    target.mkdir()
    link = tmp_path / "outside-link"
    link.symlink_to(target)
    monkeypatch.setenv(DATA_DIR_ENV, str(link))

    code = main(["--version"])

    assert code != 0
    assert str(repo) in capsys.readouterr().err


@pytest.mark.spec("GRD-005.c")
def test_data_dir_outside_worktree_is_accepted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path / "autodo-data"))

    code = main(["--version"])

    assert code == 0
    assert "autodo" in capsys.readouterr().out


@pytest.mark.spec("GRD-005.d")
def test_default_data_dir_when_unset(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(DATA_DIR_ENV, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))

    assert resolve_data_dir() == (tmp_path / "autodo-data").resolve()
    assert main(["--version"]) == 0
