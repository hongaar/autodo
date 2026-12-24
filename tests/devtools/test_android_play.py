"""The Android app to Google Play after a release: when it uploads, and the workflow's shape
(spec REL-023)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from autodo.core.release import Version
from tools.guardrails.selfcheck import check_android_play_workflow
from tools.release import ReleaseError, play_upload, version_code
from tools.release.__main__ import main

PLAY = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "android-play.yml"


def _git(root: Path, *args: str) -> None:
    identity = ("-c", "user.name=Test", "-c", "user.email=test@example.com")
    unsigned = ("-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false")
    subprocess.run(["git", *identity, *unsigned, *args], cwd=root, check=True, capture_output=True)


def _release(root: Path, version: str, *, app: str, tag: bool = True) -> None:
    (root / "pyproject.toml").write_text(f'[project]\nversion = "{version}"\n', encoding="utf-8")
    (root / "android").mkdir(exist_ok=True)
    (root / "android" / "App.kt").write_text(app, encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-m", version)
    if tag:
        _git(root, "tag", f"v{version}")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-b", "main")
    _release(tmp_path, "1.5.0", app="one")
    return tmp_path


@pytest.mark.spec("REL-023.a")
def test_a_release_that_changed_the_app_uploads(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _release(repo, "1.5.1", app="two")
    assert main(["play"], repo) == 0
    assert capsys.readouterr().out.splitlines()[:2] == ["upload=true", "version=1.5.1"]
    assert main(["version-code", "1.5.1"], repo) == 0
    assert capsys.readouterr().out == "1005001\n"


@pytest.mark.spec("REL-023.a")
def test_changes_in_a_release_candidate_count(repo: Path) -> None:
    _release(repo, "2.0.0-rc.1", app="two")
    _release(repo, "2.0.0", app="two")
    assert play_upload(repo).upload


@pytest.mark.spec("REL-023.a")
def test_version_codes_grow_with_the_version() -> None:
    versions = ["1.5.1", "1.5.2", "1.6.0", "1.12.0", "2.0.0"]
    codes = [version_code(Version.parse(v)) for v in versions]
    assert codes == sorted(set(codes))
    with pytest.raises(ReleaseError):
        version_code(Version.parse("1.1000.0"))


@pytest.mark.spec("REL-023.b", "REL-023.e")
def test_an_unchanged_app_uploads_only_by_hand(repo: Path) -> None:
    _release(repo, "1.5.1", app="one")
    unchanged = play_upload(repo)
    assert not unchanged.upload
    assert unchanged.reason == "the app did not change since 1.5.0"
    assert play_upload(repo, always=True).upload


@pytest.mark.spec("REL-023.c")
@pytest.mark.parametrize(("version", "tag"), [("1.5.1", False), ("2.0.0-rc.1", True)])
def test_only_a_stable_release_uploads(repo: Path, version: str, tag: bool) -> None:
    _release(repo, version, app="two", tag=tag)
    assert not play_upload(repo).upload
    assert not play_upload(repo, always=True).upload


def _workflow() -> dict[Any, Any]:
    return yaml.safe_load(PLAY.read_text(encoding="utf-8"))


def _check(tmp_path: Path, workflow: dict[Any, Any]) -> str:
    path = tmp_path / "android-play.yml"
    path.write_text(yaml.safe_dump(workflow, sort_keys=False, width=1000), encoding="utf-8")
    return " ".join(check_android_play_workflow(path))


@pytest.mark.spec("REL-023.d")
def test_the_workflow_passes() -> None:
    assert check_android_play_workflow(PLAY) == []


@pytest.mark.spec("REL-023.d")
def test_other_triggers_fail(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow[True]["pull_request"] = None
    assert "must trigger on" in _check(tmp_path, workflow)
    workflow = _workflow()
    del workflow[True]["workflow_run"]["branches"]
    assert "completed on main" in _check(tmp_path, workflow)


@pytest.mark.spec("REL-023.d")
def test_wider_permissions_fail(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow["permissions"] = "write-all"
    assert "top-level permissions" in _check(tmp_path, workflow)
    workflow = _workflow()
    workflow["jobs"]["build"]["permissions"] = {"id-token": "write"}
    assert "job build may not get 'id-token: write'" in _check(tmp_path, workflow)
    workflow = _workflow()
    workflow["jobs"]["upload"]["permissions"]["contents"] = "write"
    assert "job upload may not get 'contents: write'" in _check(tmp_path, workflow)


@pytest.mark.spec("REL-023.d")
def test_the_upload_job_sees_no_secrets(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow["jobs"]["upload"]["steps"][0]["env"] = {"K": "${{ secrets.ANY }}"}
    assert "may not reference secrets" in _check(tmp_path, workflow)


@pytest.mark.spec("REL-023.d")
def test_another_track_or_an_unpinned_action_fails(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow["jobs"]["upload"]["steps"][-1]["with"]["tracks"] = "internal,production"
    assert "internal track only" in _check(tmp_path, workflow)
    workflow = _workflow()
    workflow["jobs"]["upload"]["steps"][-1]["uses"] = "r0adkll/upload-google-play@v1"
    assert "not pinned" in _check(tmp_path, workflow)
