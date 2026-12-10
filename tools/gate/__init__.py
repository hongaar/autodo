"""Run every project gate and summarise the results (specs SPT-008, SPT-009, SPT-010).

``python -m tools.gate`` runs the full gate. ``--fast`` is the inner loop: lint and format check on
the changed Python files, then the tests not marked ``slow``, stopping at the first failure.
``--push`` checks a slice of the redesign push (docs/redesign/push.md): the changed Python files,
the frontend gate, the contract drift check, the touched screens' tests and the touched changes'
trace. Each gate's full output goes to ``.gate/<gate>.log``; only a failing gate's last lines are
printed (``--verbose`` streams everything).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path

type Gate = tuple[str, list[str]]

GATE_DIR = Path(".gate")
RESULTS = GATE_DIR / "junit.xml"
FRONTEND_RESULTS = GATE_DIR / "vitest.xml"
FRONTEND = [sys.executable, "-m", "tools.gate.frontend"]
SCREEN_PATHS = (
    re.compile(r"^frontend/src/screens/([a-z]+)/"),
    re.compile(r"^src/autodo/adapters/web/api/(?:contracts/)?([a-z]+)\.py$"),
)
TAIL_LINES = 40
PARALLEL = ["-n", "auto"]


def active_changes(root: Path) -> list[str]:
    changes = root / "openspec" / "changes"
    if not changes.is_dir():
        return []
    return sorted(p.name for p in changes.iterdir() if p.is_dir() and p.name != "archive")


def changes_in_progress(root: Path) -> list[str]:
    """Active changes with a ticked task; the others are proposals waiting for approval."""
    changes = root / "openspec" / "changes"
    return [
        name
        for name in active_changes(root)
        if (tasks := changes / name / "tasks.md").is_file()
        and re.search(r"^\s*- \[[xX]\]", tasks.read_text(encoding="utf-8"), re.M)
    ]


def default_gates(root: Path) -> list[Gate]:
    py = sys.executable
    trace = [py, "-m", "tools.spec_trace", "--results", str(RESULTS)]
    trace += ["--results", str(FRONTEND_RESULTS)]
    for change in changes_in_progress(root):
        trace += ["--change", change]
    return [
        ("lint", [py, "-m", "ruff", "check"]),
        ("format", [py, "-m", "ruff", "format", "--check"]),
        ("types", [py, "-m", "pyright"]),
        ("import-contract", ["lint-imports"]),
        ("ui-assets", [py, "-m", "tools.ui_build", "--check"]),
        ("frontend", FRONTEND),
        ("contract", [py, "-m", "tools.contract", "--check"]),
        ("tests", [py, "-m", "pytest", "-q", *PARALLEL, f"--junitxml={RESULTS}"]),
        ("trace", trace),
        ("spec-validate", ["npx", "--no-install", "openspec", "validate", "--all", "--strict"]),
        ("changelog", [py, "-m", "tools.release", "check-changelog"]),
        ("pre-commit", [py, "-m", "pre_commit", "run", "--all-files"]),
    ]


def _git(root: Path, *args: str) -> list[str]:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    return done.stdout.splitlines() if done.returncode == 0 else []


def changed_files(root: Path, against: str = "main") -> list[str]:
    """Files changed since the merge base with ``against``, uncommitted and new ones too."""
    base = next(iter(_git(root, "merge-base", "HEAD", against)), "HEAD")
    names = set(_git(root, "diff", "--name-only", base))
    names.update(_git(root, "ls-files", "--others", "--exclude-standard"))
    return sorted(n for n in names if (root / n).is_file())


def changed_python_files(root: Path, against: str = "main") -> list[str]:
    """Python files changed since the merge base with ``against``, uncommitted and new ones too."""
    return [n for n in changed_files(root, against) if n.endswith(".py")]


def push_base(root: Path) -> str:
    """The branch a redesign slice is compared with: ``redesign`` (local or remote), else main."""
    for ref in ("redesign", "origin/redesign"):
        if _git(root, "rev-parse", "--verify", "--quiet", ref):
            return ref
    return "main"


def touched_screens(changed: Sequence[str]) -> list[str]:
    """The screens whose folder, API module or contract changed."""
    names = {m.group(1) for path in changed for rx in SCREEN_PATHS if (m := rx.match(path))}
    return sorted(names)


def screen_tests(root: Path, screens: Sequence[str]) -> list[str]:
    """The pytest files that belong to the touched screens: ``tests/**/test_*<name>*.py``."""
    found = {
        path.relative_to(root).as_posix()
        for name in screens
        for path in (root / "tests").rglob(f"test_*{name}*.py")
    }
    return sorted(found)


# Explicit paths skip ruff's own excludes unless forced (docs/redesign/prototype is excluded).
RUFF_CHECK = ("ruff", "check", "--force-exclude")
RUFF_FORMAT = ("ruff", "format", "--check", "--force-exclude")


def push_gates(root: Path, changed: Sequence[str]) -> list[Gate]:
    py = sys.executable
    python = [n for n in changed if n.endswith(".py")]
    gates: list[Gate] = []
    if python:
        gates.append(("lint", [py, "-m", *RUFF_CHECK, *python]))
        gates.append(("format", [py, "-m", *RUFF_FORMAT, *python]))
        gates.append(("types", [py, "-m", "pyright", *python]))
    gates.append(("frontend", FRONTEND))
    gates.append(("contract", [py, "-m", "tools.contract", "--check"]))
    tests = ["tests/contract/web_api", "tests/integration/web_api"]
    tests += screen_tests(root, touched_screens(changed))
    gates.append(("tests", [py, "-m", "pytest", "-q", *PARALLEL, "-m", "not slow", *tests]))
    trace = [py, "-m", "tools.spec_trace", "--static"]
    for change in touched_changes(root, changed):
        gates.append((f"trace-{change}", [*trace, "--change", change]))
    return gates


def touched_changes(root: Path, changed: Sequence[str]) -> list[str]:
    """The changes in progress whose folder the slice changed (a waiting proposal has no tests)."""
    return [
        c
        for c in changes_in_progress(root)
        if any(n.startswith(f"openspec/changes/{c}/") for n in changed)
    ]


def fast_gates(changed: Sequence[str]) -> list[Gate]:
    py = sys.executable
    gates: list[Gate] = []
    if changed:
        gates.append(("lint", [py, "-m", *RUFF_CHECK, *changed]))
        gates.append(("format", [py, "-m", *RUFF_FORMAT, *changed]))
    gates.append(("tests", [py, "-m", "pytest", "-q", *PARALLEL, "-x", "-m", "not slow"]))
    return gates


def _run(name: str, argv: list[str], cwd: Path, verbose: bool) -> bool:
    log = cwd / GATE_DIR / f"{name}.log"
    try:
        if verbose:
            return subprocess.run(argv, cwd=cwd, check=False).returncode == 0
        with log.open("w", encoding="utf-8") as out:
            code = subprocess.run(
                argv, cwd=cwd, stdout=out, stderr=subprocess.STDOUT, check=False
            ).returncode
    except FileNotFoundError as exc:
        print(f"gate {name}: {exc}", flush=True)
        return False
    if code != 0:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"── {name} failed, last {min(len(lines), TAIL_LINES)} lines ──", flush=True)
        print("\n".join(lines[-TAIL_LINES:]), flush=True)
        print(f"── full output: {GATE_DIR / f'{name}.log'} ──", flush=True)
    return code == 0


def run_gates(
    gates: Sequence[Gate], *, cwd: Path, verbose: bool = False, fast: bool = False
) -> int:
    """Run all gates (continuing after failures), print a summary, return the exit code."""
    (cwd / GATE_DIR).mkdir(exist_ok=True)
    outcomes: list[tuple[str, bool, float]] = []
    for name, argv in gates:
        if verbose:
            print(f"── gate: {name} ── {' '.join(argv)}", flush=True)
        started = time.monotonic()
        ok = _run(name, argv, cwd, verbose)
        outcomes.append((name, ok, time.monotonic() - started))

    print("\nGate summary" + (" (fast)" if fast else ""))
    for name, ok, seconds in outcomes:
        print(f"  {'PASS' if ok else 'FAIL'}  {name:<22} {seconds:6.1f}s")
    if fast and not any(name == "lint" for name, _, _ in outcomes):
        print("no changed Python files: lint and format skipped")
    failed = [name for name, ok, _ in outcomes if not ok]
    if failed:
        print(f"FAILED: {', '.join(failed)}")
        return 1
    if fast:
        print("FAST GATES PASSED (not the full gate: run `uv run python -m tools.gate` to finish)")
        return 0
    print("ALL GATES PASSED")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.gate", description=__doc__)
    parser.add_argument("--fast", action="store_true", help="changed files and quick tests only")
    parser.add_argument("--push", action="store_true", help="the checks for a redesign slice")
    parser.add_argument("--verbose", "-v", action="store_true", help="stream every gate's output")
    args = parser.parse_args(argv)
    root = Path.cwd()
    if args.push:
        gates = push_gates(root, changed_files(root, push_base(root)))
    elif args.fast:
        gates = fast_gates(changed_python_files(root))
    else:
        gates = default_gates(root)
    return run_gates(gates, cwd=root, verbose=args.verbose, fast=args.fast or args.push)
