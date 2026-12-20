"""Traceability checks, report and CLI (specs SPT-003 to SPT-007)."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

from tools.spec_trace.lock import Lock, entry_tests, entry_text, load_lock, write_lock
from tools.spec_trace.results import Outcome, load_results
from tools.spec_trace.specs import Scenario, SpecIndex, SpecParseError, load_index
from tools.spec_trace.tags import TaggedTest, scan_tests

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_ERROR = 2

FAILURE_CATEGORIES = ("uncovered", "orphan", "malformed", "failing", "drifted", "stale")
COUNT_KEYS = (
    "scenarios",
    "covered",
    "uncovered",
    "orphan",
    "malformed",
    "failing",
    "drifted",
    "stale",
    "pending",
)


@dataclass(frozen=True)
class Finding:
    category: str
    id: str
    location: str
    detail: str = ""


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=lambda: [])
    counts: dict[str, int] = field(default_factory=lambda: dict.fromkeys(COUNT_KEYS, 0))
    static: bool = True
    lock_updated: bool = False

    def add(self, finding: Finding) -> None:
        self.findings.append(finding)
        self.counts[finding.category] = self.counts.get(finding.category, 0) + 1

    @property
    def failed(self) -> bool:
        return any(f.category in FAILURE_CATEGORIES for f in self.findings)

    @property
    def exit_code(self) -> int:
        return EXIT_FINDINGS if self.failed else EXIT_OK


def _targets(index: SpecIndex, changes: Sequence[str]) -> dict[str, Scenario]:
    """Living scenarios plus those of ``changes``, less the requirements active changes remove."""
    gone = index.removed_ids()
    targets = {sid: s for sid, s in index.living.items() if s.requirement_id not in gone}
    for change in changes:
        if change not in index.pending:
            raise SpecParseError([f"unknown or inactive change: {change}"])
        targets.update(index.pending[change])
    return targets


def _check_coverage(
    report: Report,
    targets: dict[str, Scenario],
    coverage: dict[str, list[TaggedTest]],
    outcomes: dict[tuple[str, str], Outcome] | None,
) -> None:
    for sid, scenario in sorted(targets.items()):
        covering = coverage.get(sid, [])
        if not covering:
            report.add(Finding("uncovered", sid, scenario.location, "no tagged test"))
            continue
        if outcomes is not None:
            results = [
                (t, outcomes.get(t.junit_key, Outcome.PASSED if t.run_elsewhere else None))
                for t in covering
            ]
            failed = [t.node_id for t, o in results if o is Outcome.FAILED]
            if failed:
                report.add(Finding("failing", sid, scenario.location, ", ".join(failed)))
                continue
            if not any(o is Outcome.PASSED for _, o in results):
                report.add(
                    Finding(
                        "uncovered", sid, scenario.location, "covering tests skipped or not run"
                    )
                )
                continue
        report.counts["covered"] += 1


def _check_tags(
    report: Report,
    coverage: dict[str, list[TaggedTest]],
    living: dict[str, Scenario],
    pending_ids: set[str],
    malformed: list[tuple[str, str]],
) -> None:
    for node_id, value in malformed:
        report.add(Finding("malformed", value, node_id, "not a scenario ID ('ABC-001.a')"))
    for sid, tests in sorted(coverage.items()):
        nodes = ", ".join(t.node_id for t in tests)
        if sid in living:
            continue
        if sid in pending_ids:
            report.add(Finding("pending", sid, nodes, "defined only in an active change"))
        else:
            report.add(Finding("orphan", sid, nodes, "no such scenario"))


def _check_lock(
    report: Report,
    lock: Lock,
    living: dict[str, Scenario],
    coverage: dict[str, list[TaggedTest]],
) -> None:
    for sid, entry in sorted(lock.items()):
        scenario = living.get(sid)
        if scenario is None:
            report.add(Finding("stale", sid, "openspec/trace.lock", "scenario no longer exists"))
            continue
        if scenario.text_hash == entry_text(entry):
            continue
        locked_tests = entry_tests(entry)
        test_changed = any(
            locked_tests.get(t.node_id) != t.source_hash for t in coverage.get(sid, [])
        )
        if not test_changed:
            report.add(
                Finding("drifted", sid, scenario.location, "scenario changed, tests did not")
            )


def build_lock(living: dict[str, Scenario], coverage: dict[str, list[TaggedTest]]) -> Lock:
    lock: Lock = {}
    for sid, scenario in sorted(living.items()):
        tests = {t.node_id: t.source_hash for t in coverage.get(sid, [])}
        lock[sid] = {"text": scenario.text_hash, "tests": dict(sorted(tests.items()))}
    return lock


def run(
    root: Path,
    *,
    changes: Sequence[str] = (),
    results: Sequence[Path] = (),
    static: bool = False,
    update_lock: bool = False,
) -> Report:
    """Run all checks. Raises SpecParseError for unparseable specs (exit code 2)."""
    index = load_index(root)
    scan = scan_tests(root)
    coverage = scan.coverage()
    outcomes = None if static or not results else load_results(*results)

    report = Report(static=outcomes is None)
    targets = _targets(index, changes)
    report.counts["scenarios"] = len(targets)
    _check_coverage(report, targets, coverage, outcomes)
    _check_tags(report, coverage, index.living, index.pending_ids(), scan.malformed)

    if update_lock:
        write_lock(root, build_lock(index.living, coverage))
        report.lock_updated = True
    else:
        _check_lock(report, load_lock(root), index.living, coverage)
    return report


def render_text(report: Report) -> str:
    lines = ["spec_trace: " + ", ".join(f"{key} {report.counts.get(key, 0)}" for key in COUNT_KEYS)]
    if report.static:
        lines.append("static mode: test results were not checked")
    if report.lock_updated:
        lines.append("trace.lock updated")
    for finding in report.findings:
        detail = f" ({finding.detail})" if finding.detail else ""
        lines.append(f"  {finding.category:<9} {finding.id}  {finding.location}{detail}")
    lines.append("FAIL" if report.failed else "OK")
    return "\n".join(lines)


def render_json(report: Report) -> str:
    document = {
        "ok": not report.failed,
        "static": report.static,
        "lock_updated": report.lock_updated,
        "counts": report.counts,
        "findings": [asdict(f) for f in report.findings],
    }
    return json.dumps(document, indent=2, sort_keys=True)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="spec_trace", description="Check spec scenario <-> test traceability and drift."
    )
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    parser.add_argument(
        "--change", action="append", default=[], help="also require coverage of this change"
    )
    parser.add_argument(
        "--results",
        type=Path,
        action="append",
        default=[],
        help="JUnit XML results file (pytest, and the frontend's vitest); may be repeated",
    )
    parser.add_argument("--static", action="store_true", help="skip the test-results check")
    parser.add_argument("--update-lock", action="store_true", help="rewrite openspec/trace.lock")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_OK if exc.code == 0 else EXIT_ERROR

    root: Path = args.root.resolve()
    results: list[Path] = args.results
    for path in results:
        if not path.exists():
            print(f"spec_trace: error: results file not found: {path}", file=sys.stderr)
            return EXIT_ERROR
    try:
        report = run(
            root,
            changes=args.change,
            results=results,
            static=args.static,
            update_lock=args.update_lock,
        )
    except SpecParseError as exc:
        for error in exc.errors:
            print(f"spec_trace: error: {error}", file=sys.stderr)
        return EXIT_ERROR

    print(render_json(report) if args.json else render_text(report))
    return report.exit_code
