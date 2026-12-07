"""The release pull request workflow's shape and permissions, and the release-branch check in CI (spec
REL-014.a, REL-014.b, REL-016.d)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from tools.guardrails.selfcheck import check_release_pr_workflow

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
RELEASE_PR = WORKFLOWS / "release-pr.yml"
CI = WORKFLOWS / "ci.yml"


def _load(path: Path) -> dict[Any, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _write(tmp_path: Path, name: str, workflow: dict[Any, Any]) -> Path:
    path = tmp_path / name
    path.write_text(yaml.safe_dump(workflow, sort_keys=False, width=1000), encoding="utf-8")
    return path


def _check(tmp_path: Path, workflow: dict[Any, Any], ci: dict[Any, Any] | None = None) -> list[str]:
    ci_path = _write(tmp_path, "ci.yml", ci) if ci is not None else CI
    return check_release_pr_workflow(_write(tmp_path, "release-pr.yml", workflow), ci_path)


def _job(workflow: dict[Any, Any]) -> dict[str, Any]:
    return workflow["jobs"]["release-pr"]


@pytest.mark.spec("REL-014.a", "REL-014.b", "REL-016.d")
def test_the_release_pr_workflow_passes() -> None:
    assert check_release_pr_workflow(RELEASE_PR, CI) == []


@pytest.mark.spec("REL-014.a")
@pytest.mark.parametrize("trigger", ["pull_request", "schedule"])
def test_other_triggers_fail(tmp_path: Path, trigger: str) -> None:
    workflow = _load(RELEASE_PR)
    workflow[True][trigger] = {}
    assert any("trigger" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-014.a")
def test_a_manual_run_stays_possible(tmp_path: Path) -> None:
    workflow = _load(RELEASE_PR)
    del workflow[True]["workflow_dispatch"]
    assert any("trigger" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-014.a")
def test_only_sync_prs_pushes(tmp_path: Path) -> None:
    workflow = _load(RELEASE_PR)
    _job(workflow)["steps"].append({"run": "git push origin HEAD:main"})
    assert any("may push" in p for p in _check(tmp_path, workflow))

    workflow = _load(RELEASE_PR)
    _job(workflow)["steps"] = _job(workflow)["steps"][:2]
    assert any("sync-prs" in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-014.a")
def test_ci_must_accept_workflow_dispatch(tmp_path: Path) -> None:
    ci = _load(CI)
    del ci[True]["workflow_dispatch"]
    assert any("workflow_dispatch" in p for p in _check(tmp_path, _load(RELEASE_PR), ci))


@pytest.mark.spec("REL-014.b")
@pytest.mark.parametrize("scope", ["packages", "id-token", "pages", "issues"])
def test_other_write_permissions_fail(tmp_path: Path, scope: str) -> None:
    workflow = _load(RELEASE_PR)
    _job(workflow)["permissions"][scope] = "write"
    assert any(scope in p for p in _check(tmp_path, workflow))


@pytest.mark.spec("REL-014.b")
def test_wider_top_level_permissions_and_secrets_fail(tmp_path: Path) -> None:
    workflow = _load(RELEASE_PR)
    workflow["permissions"] = {"contents": "write"}
    _job(workflow)["steps"].append({"env": {"T": "${{ secrets.TOKEN }}"}, "run": "true"})
    problems = _check(tmp_path, workflow)
    assert any("top-level" in p for p in problems)
    assert any("secrets" in p for p in problems)


def _gate_steps(ci: dict[Any, Any]) -> list[dict[str, Any]]:
    return ci["jobs"]["gate"]["steps"]


@pytest.mark.spec("REL-016.d")
def test_ci_must_check_release_branches(tmp_path: Path) -> None:
    ci = _load(CI)
    ci["jobs"]["gate"]["steps"] = [
        s for s in _gate_steps(ci) if "check-branch" not in str(s.get("run", ""))
    ]
    assert any("check-branch" in p for p in _check(tmp_path, _load(RELEASE_PR), ci))


@pytest.mark.spec("REL-016.d")
@pytest.mark.parametrize(
    "condition",
    ["", "startsWith(github.ref_name, 'release/')", "startsWith(github.head_ref, 'release/')"],
)
def test_the_release_branch_check_covers_pull_requests_and_manual_runs(
    tmp_path: Path, condition: str
) -> None:
    ci = _load(CI)
    step = next(s for s in _gate_steps(ci) if "check-branch" in str(s.get("run", "")))
    step["if"] = condition
    assert any("release/" in p for p in _check(tmp_path, _load(RELEASE_PR), ci))
