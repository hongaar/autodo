"""The release workflow's shape, permissions and release.json, and the image version label
(spec REL-005.a, REL-005.b, REL-005.d, REL-001.c)."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
import yaml

from autodo.core.release import Version
from tools.guardrails.selfcheck import check_release_workflow
from tools.image_contract import check_version_label
from tools.release import IMAGE, ReleaseError, channel_tags, previous_release, release_json

REPO_ROOT = Path(__file__).resolve().parents[2]
RELEASE = REPO_ROOT / ".github" / "workflows" / "release.yml"
DIGEST = "sha256:" + "ab" * 32


def _workflow() -> dict[Any, Any]:
    return yaml.safe_load(RELEASE.read_text(encoding="utf-8"))


def _check(tmp_path: Path, workflow: dict[Any, Any]) -> list[str]:
    path = tmp_path / "release.yml"
    path.write_text(yaml.safe_dump(workflow, sort_keys=False, width=1000), encoding="utf-8")
    return check_release_workflow(path)


def _steps(workflow: dict[Any, Any], job: str) -> list[dict[str, Any]]:
    return workflow["jobs"][job]["steps"]


@pytest.mark.spec("REL-005.a", "REL-005.b", "REL-005.d")
def test_the_release_workflow_passes() -> None:
    assert check_release_workflow(RELEASE) == []


@pytest.mark.spec("REL-005.a")
def test_a_pull_request_trigger_fails(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow[True]["pull_request"] = None
    assert any("trigger" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-005.a")
def test_detect_must_stop_unreleased_and_existing_versions(tmp_path: Path) -> None:
    workflow = _workflow()
    _steps(workflow, "detect")[-1]["run"] = "echo release=true >> $GITHUB_OUTPUT"
    assert any("job detect must stop" in p for p in _check(tmp_path, workflow))
    workflow = _workflow()
    del workflow["jobs"]["gate"]["if"]
    assert any("job gate must run only when detect" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-005.a")
def test_tests_run_before_the_push(tmp_path: Path) -> None:
    workflow = _workflow()
    steps = _steps(workflow, "build")
    upgrade = next(s for s in steps if "scripts/upgrade-test" in str(s.get("run", "")))
    steps.remove(upgrade)
    steps.append(upgrade)
    assert any("upgrade-test before the push" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-005.a")
def test_the_gate_runs_in_the_dev_container(tmp_path: Path) -> None:
    workflow = _workflow()
    _steps(workflow, "gate")[-1]["run"] = "uv run python -m tools.gate"
    assert any("job gate must run 'scripts/dev gate'" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-005.a")
def test_signing_uses_the_pushed_digest(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow["jobs"]["sign"]["env"]["SUBJECT"] = "ghcr.io/hongaar/autodo:latest"
    workflow["jobs"]["sign"]["steps"][-1]["with"]["subject-digest"] = "sha256:latest"
    assert any("digest pushed by build" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-005.a")
def test_the_release_comes_last(tmp_path: Path) -> None:
    workflow = _workflow()
    steps = _steps(workflow, "publish")
    steps.append({"run": "echo after"})
    assert any("last step of job publish" in p for p in _check(tmp_path, workflow))
    workflow = _workflow()
    steps = _steps(workflow, "publish")
    steps[-1], steps[-2] = steps[-2], steps[-1]
    problems = _check(tmp_path, workflow)
    assert any("push the tag before the GitHub Release" in p for p in problems)
    workflow = _workflow()
    workflow["jobs"]["publish"]["needs"] = ["detect", "build"]
    assert any("job publish must come after sign" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-005.b")
@pytest.mark.parametrize(
    ("job", "scope"),
    [
        ("gate", "packages"),
        ("build", "id-token"),
        ("sign", "pages"),
        ("build", "contents"),
    ],
)
def test_write_permissions_outside_their_job_fail(tmp_path: Path, job: str, scope: str) -> None:
    workflow = _workflow()
    workflow["jobs"][job].setdefault("permissions", {"contents": "read"})[scope] = "write"
    assert f"job {job} may not get '{scope}: write'" in " ".join(_check(tmp_path, workflow))


@pytest.mark.spec("REL-005.b")
def test_wider_top_level_permissions_fail(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow["permissions"] = "write-all"
    assert any("top-level permissions" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-005.b")
def test_repository_secrets_fail(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow["jobs"]["publish"]["env"]["GH_TOKEN"] = "${{ secrets.RELEASE_TOKEN }}"  # noqa: S105
    assert any("repository secrets" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-005.b")
def test_the_site_job_may_deploy_pages(tmp_path: Path) -> None:
    workflow = _workflow()
    workflow["jobs"]["site"] = {
        "needs": ["detect", "publish"],
        "permissions": {"contents": "read", "pages": "write", "id-token": "write"},
        "uses": "./.github/workflows/site.yml",
    }
    assert _check(tmp_path, workflow) == []


@pytest.mark.spec("REL-005.a")
def test_the_release_deploys_the_site() -> None:
    """ADR 0013 §4: after publish, the release workflow redeploys the website through site.yml."""
    site = _workflow()["jobs"].get("site")
    assert site is not None, "release.yml has no site job"
    assert site["uses"] == "./.github/workflows/site.yml"
    assert "publish" in site["needs"]
    assert site["permissions"] == {"contents": "read", "pages": "write", "id-token": "write"}


@pytest.mark.spec("REL-005.d")
def test_release_json_describes_the_release(tmp_path: Path) -> None:
    launcher = tmp_path / "autodo"
    launcher.write_bytes(b"#!/bin/sh\n# synthetic launcher\n")
    body = json.loads(release_json(Version.parse("1.1.0"), DIGEST, date(2027, 1, 4), launcher))
    assert body == {
        "version": "1.1.0",
        "channel": "stable",
        "image": IMAGE,
        "digest": DIGEST,
        "launcher_sha256": hashlib.sha256(launcher.read_bytes()).hexdigest(),
        "published": "2027-01-04",
    }
    assert IMAGE == "ghcr.io/hongaar/autodo"
    with pytest.raises(ReleaseError):
        release_json(Version.parse("1.1.0"), "latest", date(2027, 1, 4), launcher)
    with pytest.raises(ReleaseError, match="launcher is missing"):
        release_json(Version.parse("1.1.0"), DIGEST, date(2027, 1, 4), tmp_path / "nope")


@pytest.mark.spec("REL-005.d")
def test_the_cli_records_the_repository_launcher(capsys: pytest.CaptureFixture[str]) -> None:
    from tools.release.__main__ import main

    assert main(["release-json", "1.1.0", DIGEST]) == 0
    body = json.loads(capsys.readouterr().out)
    want = hashlib.sha256((REPO_ROOT / "launcher" / "autodo").read_bytes()).hexdigest()
    assert body["launcher_sha256"] == want


@pytest.mark.spec("REL-005.d")
def test_the_release_uploads_release_json(tmp_path: Path) -> None:
    workflow = _workflow()
    last = _steps(workflow, "publish")[-1]
    last["run"] = last["run"].replace("release.json ", "")
    assert any("upload release.json" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-005.a")
def test_channel_tags_and_the_previous_release() -> None:
    assert channel_tags(Version.parse("1.2.3")) == ["1.2.3", "1.2", "1", "stable"]
    assert channel_tags(Version.parse("1.3.0-rc.2")) == ["1.3.0-rc.2", "next"]
    tags = ["v1.0.0", "v1.1.0-rc.1", "v1.1.0", "not-a-version", "v2.0.0"]
    assert previous_release(Version.parse("1.2.0"), tags) == Version.parse("1.1.0")
    assert previous_release(Version.parse("1.1.0"), tags) == Version.parse("1.1.0-rc.1")
    assert previous_release(Version.parse("1.0.0"), tags) is None


@pytest.mark.spec("REL-006.d")
def test_no_upgrade_test_from_a_release_candidate_before_1_0_0() -> None:
    tags = ["v1.0.0-rc.6", "v1.0.0-rc.7", "v1.0.0", "v1.1.0-rc.1"]
    assert previous_release(Version.parse("1.0.0-rc.8"), tags) is None
    assert previous_release(Version.parse("1.0.0"), tags) is None
    assert previous_release(Version.parse("1.1.0"), tags) == Version.parse("1.1.0-rc.1")
    assert previous_release(Version.parse("1.0.1"), tags) == Version.parse("1.0.0")


@pytest.mark.spec("REL-001.c")
def test_the_image_label_comes_from_the_workflow_version(tmp_path: Path) -> None:
    assert check_version_label((REPO_ROOT / "Containerfile").read_text(encoding="utf-8")) == []
    workflow = _workflow()
    for step in _steps(workflow, "build"):
        if "build-push-action" in str(step.get("uses", "")):
            step["with"].pop("build-args", None)
            break
    assert any("AUTODO_VERSION" in p for p in _check(tmp_path, workflow))
    unlabelled = "FROM scratch AS runtime\nUSER 10001\n"
    assert check_version_label(unlabelled)
