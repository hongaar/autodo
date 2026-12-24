"""The Android app to Google Play after a release: when it uploads, and the workflow's shape
(spec REL-023)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from autodo.core.release import Version
from tools.guardrails.selfcheck import check_android_play_workflow
from tools.play_upload import PlayError, upload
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
def test_another_uploader_or_an_unpinned_action_fails(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow["jobs"]["upload"]["steps"][-1]["run"] = "curl https://example.com"
    assert "must run tools.play_upload" in _check(tmp_path, workflow)
    workflow = _workflow()
    workflow["jobs"]["upload"]["steps"][0]["uses"] = "actions/checkout@v7"
    assert "not pinned" in _check(tmp_path, workflow)


class Play:
    """A stand-in for the Play Developer API: it keeps what each committed edit released."""

    def __init__(self, *, draft_app: bool = False, refuse: str | None = None) -> None:
        self.draft_app, self.refuse = draft_app, refuse
        self.edits: dict[str, dict[str, Any]] = {}
        self.committed: list[dict[str, Any]] = []

    def __call__(self, method: str, url: str, body: bytes, content_type: str) -> dict[str, Any]:
        path = url.partition("/edits")[2]
        if self.refuse:
            raise PlayError(self.refuse)
        if (method, path) == ("POST", ""):
            self.edits[f"e{len(self.edits)}"] = {}
            return {"id": f"e{len(self.edits) - 1}"}
        edit, _, rest = path.removeprefix("/").partition("/")
        if rest == "bundles?uploadType=media":
            assert (body, content_type) == (b"bundle", "application/octet-stream")
            assert "/upload/" in url
            return {"versionCode": 1005001}
        if (method, rest) == ("PUT", "tracks/internal"):
            self.edits[edit] = json.loads(body)
            return {}
        assert (method, path) == ("POST", f"/{edit}")
        assert edit.endswith(":commit")
        track = self.edits[edit.removesuffix(":commit")]
        if self.draft_app and track["releases"][0]["status"] != "draft":
            raise PlayError("400: Only releases with status draft may be created on draft app.")
        self.committed.append(track)
        return {}


@pytest.mark.spec("REL-023.a")
def test_the_bundle_goes_to_internal_testing() -> None:
    play = Play()
    assert upload(play, b"bundle", "1.5.1") == "completed"
    release = {"name": "1.5.1", "versionCodes": ["1005001"], "status": "completed"}
    assert play.committed == [{"track": "internal", "releases": [release]}]


@pytest.mark.spec("REL-023.f")
def test_a_draft_app_gets_a_draft_release() -> None:
    play = Play(draft_app=True)
    assert upload(play, b"bundle", "1.5.1") == "draft"
    assert [t["releases"][0]["status"] for t in play.committed] == ["draft"]


@pytest.mark.spec("REL-023.a")
def test_another_refusal_fails() -> None:
    with pytest.raises(PlayError, match="403"):
        upload(Play(refuse="403: no permission"), b"bundle", "1.5.1")
