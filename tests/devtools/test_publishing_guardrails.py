"""Guardrails for a public repository: fork-safe workflows, the history scan and third-party notices
(GRD-009.d, GRD-011, GRD-012)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tools.guardrails.selfcheck import check_history_scan, check_notices, check_workflow_triggers

REPO_ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 40

PRECOMMIT = """\
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.30.1
    hooks:
      - id: gitleaks
"""

SCAN_WORKFLOW = f"""\
on:
  push:
  pull_request:
jobs:
  history-scan:
    runs-on: ubuntu-latest
    env:
      GITLEAKS_VERSION: 8.30.1
    steps:
      - uses: actions/checkout@{SHA}
        with:
          fetch-depth: 0
      - run: ./gitleaks git --redact .
"""


# ── GRD-009.d ───────────────────────────────────────────────────────────────


@pytest.mark.spec("GRD-009.d")
@pytest.mark.parametrize(
    "on",
    [
        "on: pull_request_target",
        "on: [push, pull_request_target]",
        "on:\n  pull_request_target:\n    types: [opened]",
    ],
)
def test_pull_request_target_fails_the_self_check(tmp_path: Path, on: str) -> None:
    (tmp_path / "ci.yml").write_text("on: [push, pull_request]\njobs: {}\n")
    (tmp_path / "label.yml").write_text(f"{on}\njobs: {{}}\n")

    problems = check_workflow_triggers(tmp_path)

    assert problems == [f"{tmp_path / 'label.yml'}: workflow triggers on pull_request_target"]
    assert check_workflow_triggers(REPO_ROOT / ".github" / "workflows") == []


# ── GRD-012 ─────────────────────────────────────────────────────────────────


@pytest.mark.spec("GRD-012.a")
@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (("./gitleaks git --redact .", "echo no scan"), "no job runs 'gitleaks git'"),
        (("        with:\n          fetch-depth: 0\n", ""), "shallow checkout"),
        (("fetch-depth: 0", "fetch-depth: 1"), "shallow checkout"),
        (("GITLEAKS_VERSION: 8.30.1", "GITLEAKS_VERSION: 8.29.0"), "pre-commit pins 8.30.1"),
    ],
)
def test_missing_or_shallow_history_scan_fails(
    tmp_path: Path, change: tuple[str, str], expected: str
) -> None:
    precommit = tmp_path / ".pre-commit-config.yaml"
    precommit.write_text(PRECOMMIT)
    ci = tmp_path / "ci.yml"
    ci.write_text(SCAN_WORKFLOW)
    assert check_history_scan(ci, precommit) == []

    ci.write_text(SCAN_WORKFLOW.replace(*change))
    problems = check_history_scan(ci, precommit)

    assert any(expected in p for p in problems), problems
    assert (
        check_history_scan(
            REPO_ROOT / ".github/workflows/ci.yml", REPO_ROOT / ".pre-commit-config.yaml"
        )
        == []
    )


# ── GRD-011 ─────────────────────────────────────────────────────────────────


def _copy_root(tmp_path: Path) -> Path:
    for rel in (
        "uv.lock",
        "Containerfile",
        "THIRD_PARTY_NOTICES",
        "src/autodo/adapters/web/static/third-party-licences.txt",
    ):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO_ROOT / rel, tmp_path / rel)
    return tmp_path


@pytest.mark.spec("GRD-011.a")
def test_current_notices_pass(tmp_path: Path) -> None:
    assert check_notices(REPO_ROOT) == []
    assert check_notices(_copy_root(tmp_path)) == []


@pytest.mark.spec("GRD-011.b")
def test_new_dependency_without_a_notice_fails(tmp_path: Path) -> None:
    root = _copy_root(tmp_path)
    lock = root / "uv.lock"
    text = lock.read_text(encoding="utf-8")
    project = '[[package]]\nname = "autodo"\n'
    assert project in text
    head, tail = text.split(project, 1)
    tail = tail.replace(
        "dependencies = [\n", 'dependencies = [\n    { name = "example-dep" },\n', 1
    )
    lock.write_text(
        head
        + '[[package]]\nname = "example-dep"\nversion = "1.2.3"\n'
        + 'source = { registry = "https://pypi.org/simple" }\n\n'
        + project
        + tail,
        encoding="utf-8",
    )

    problems = check_notices(root)

    assert problems == ["THIRD_PARTY_NOTICES: no entry for example-dep 1.2.3"]


@pytest.mark.spec("GRD-011.b")
def test_bundled_version_bump_without_a_notice_fails(tmp_path: Path) -> None:
    root = _copy_root(tmp_path)
    containerfile = root / "Containerfile"
    containerfile.write_text(
        containerfile.read_text(encoding="utf-8").replace(
            "ARG PROTON_DRIVE_CLI_VERSION=0.8.0", "ARG PROTON_DRIVE_CLI_VERSION=0.9.0"
        )
    )

    assert any("Proton Drive CLI" in p and "0.9.0" in p for p in check_notices(root))
