"""Gate command (capability platform/spec-tooling SPT-008, SPT-009, SPT-010)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from tools.gate import (
    Gate,
    active_changes,
    changed_python_files,
    changes_in_progress,
    default_gates,
    fast_gates,
    push_gates,
    run_gates,
    touched_screens,
)


def _gate(name: str, code: int) -> Gate:
    return (name, [sys.executable, "-c", f"raise SystemExit({code})"])


@pytest.mark.spec("SPT-008.a")
def test_all_gates_pass(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = run_gates([_gate("first", 0), _gate("second", 0)], cwd=tmp_path)

    out = capsys.readouterr().out
    assert code == 0
    assert "PASS  first" in out
    assert "PASS  second" in out
    assert "ALL GATES PASSED" in out


@pytest.mark.spec("SPT-008.b")
def test_failing_gate_is_reported_and_others_still_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    marker = tmp_path / "ran"
    last: Gate = ("last", [sys.executable, "-c", f"open({str(marker)!r}, 'w').close()"])

    code = run_gates([_gate("first", 0), _gate("broken", 3), last], cwd=tmp_path)

    out = capsys.readouterr().out
    assert code != 0
    assert marker.exists(), "gates after a failure must still run"
    assert "FAIL  broken" in out
    assert "FAILED: broken" in out


@pytest.mark.spec("SPT-008.a")
def test_default_gates_cover_every_required_gate(tmp_path: Path) -> None:
    (tmp_path / "openspec" / "changes" / "archive").mkdir(parents=True)
    (tmp_path / "openspec" / "changes" / "add-thing").mkdir()
    (tmp_path / "openspec" / "changes" / "add-thing" / "tasks.md").write_text("- [x] 1.1 Test\n")

    gates = dict(default_gates(tmp_path))

    assert list(gates) == [
        "lint",
        "format",
        "types",
        "import-contract",
        "ui-assets",
        "frontend",
        "contract",
        "tests",
        "trace",
        "spec-validate",
        "changelog",
        "pre-commit",
    ]
    assert active_changes(tmp_path) == ["add-thing"]
    assert gates["trace"][-2:] == ["--change", "add-thing"]


def _noisy(name: str, lines: int, code: int) -> Gate:
    script = f"print('\\n'.join(f'line {{i}}' for i in range({lines}))); raise SystemExit({code})"
    return (name, [sys.executable, "-c", script])


@pytest.mark.spec("SPT-009.a")
def test_passing_output_stays_in_the_log(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = run_gates([_noisy("chatty", 100, 0)], cwd=tmp_path)

    out = capsys.readouterr().out
    assert code == 0
    assert "line 99" not in out
    assert "PASS  chatty" in out
    log = (tmp_path / ".gate" / "chatty.log").read_text()
    assert "line 0" in log and "line 99" in log


@pytest.mark.spec("SPT-009.b")
def test_failing_output_is_shown_in_short(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = run_gates([_noisy("broken", 100, 1)], cwd=tmp_path)

    out = capsys.readouterr().out
    assert code == 1
    assert "line 99" in out and "line 60" in out
    assert "line 59\n" not in out and "line 0\n" not in out
    assert str(Path(".gate") / "broken.log") in out


def _git_repo(root: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "dev@example.com")
    git("config", "user.name", "Dev")
    (root / "kept.py").write_text("x = 1\n")
    (root / "notes.md").write_text("notes\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    git("switch", "-q", "-c", "work")


@pytest.mark.spec("SPT-010.a")
def test_fast_gates_only(tmp_path: Path) -> None:
    _git_repo(tmp_path)
    (tmp_path / "kept.py").write_text("x = 2\n")
    (tmp_path / "new.py").write_text("y = 1\n")
    (tmp_path / "notes.md").write_text("more\n")

    changed = changed_python_files(tmp_path)
    gates = dict(fast_gates(changed))

    assert changed == ["kept.py", "new.py"]
    assert list(gates) == ["lint", "format", "tests"]
    assert gates["lint"][-2:] == ["kept.py", "new.py"]
    assert gates["format"][-2:] == ["kept.py", "new.py"]
    assert gates["tests"][-3:] == ["-x", "-m", "not slow"]
    assert "-n" in gates["tests"]


@pytest.mark.spec("SPT-010.b")
def test_fast_gate_with_nothing_changed(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _git_repo(tmp_path)

    changed = changed_python_files(tmp_path)
    gates = fast_gates(changed)
    code = run_gates([_gate("tests", 0)], cwd=tmp_path, fast=True)

    out = capsys.readouterr().out
    assert changed == []
    assert [name for name, _ in gates] == ["tests"]
    assert code == 0
    assert "lint and format skipped" in out
    assert "not the full gate" in out


@pytest.mark.spec("SPT-011.a")
def test_a_waiting_proposal_does_not_fail_the_gate(tmp_path: Path) -> None:
    changes = tmp_path / "openspec" / "changes"
    for name, tasks in (("waiting", "- [ ] 1.1 Test\n"), ("started", "- [ ] 1.1 A\n- [x] 1.2 B\n")):
        (changes / name).mkdir(parents=True)
        (changes / name / "tasks.md").write_text(tasks)

    trace = dict(default_gates(tmp_path))["trace"]

    assert active_changes(tmp_path) == ["started", "waiting"]
    assert changes_in_progress(tmp_path) == ["started"]
    assert trace[-2:] == ["--change", "started"]
    assert "waiting" not in trace


def test_push_gates_cover_the_touched_screen(tmp_path: Path) -> None:
    changes = tmp_path / "openspec" / "changes"
    for name in ("today-screen", "other-slice", "waiting-proposal"):
        (changes / name).mkdir(parents=True)
    (changes / "today-screen" / "tasks.md").write_text("- [x] 1.1 Test\n")
    (changes / "waiting-proposal" / "tasks.md").write_text("- [ ] 1.1 Test\n")
    (tmp_path / "tests" / "integration").mkdir(parents=True)
    (tmp_path / "tests" / "integration" / "test_today.py").write_text("")
    (tmp_path / "tests" / "integration" / "test_mail.py").write_text("")
    changed = [
        "frontend/src/screens/today/Today.tsx",
        "src/autodo/adapters/web/api/today.py",
        "openspec/changes/today-screen/tasks.md",
        "openspec/changes/waiting-proposal/proposal.md",
        "tools/thing.py",
    ]

    gates = dict(push_gates(tmp_path, changed))

    assert touched_screens(changed) == ["today"]
    assert list(gates) == [
        "lint",
        "format",
        "types",
        "frontend",
        "contract",
        "tests",
        "trace-today-screen",
    ]
    assert gates["lint"][-2:] == ["src/autodo/adapters/web/api/today.py", "tools/thing.py"]
    assert gates["tests"][-1] == "tests/integration/test_today.py"
    assert "tests/integration/test_mail.py" not in gates["tests"]
    assert gates["trace-today-screen"][-2:] == ["--change", "today-screen"]
