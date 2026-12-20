"""spec_trace behaviour (capability platform/spec-tooling SPT-001 to SPT-007)."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

import pytest

from tools.spec_trace.check import EXIT_ERROR, EXIT_FINDINGS, EXIT_OK, main, run
from tools.spec_trace.lock import LOCK_PATH
from tools.spec_trace.specs import SpecParseError, load_index

SPEC = """\
# example Specification

## Purpose
Example capability used by the spec_trace tests.

## Requirements

### Requirement: ABC-001 Example requirement
The system SHALL do the example thing.

#### Scenario: ABC-001.a First case
- **WHEN** something happens
- **THEN** the system SHALL respond

#### Scenario: ABC-001.b Second case
- **WHEN** something else happens
- **THEN** the system SHALL respond differently
"""

TESTS_BOTH = """\
import pytest


@pytest.mark.spec("ABC-001.a")
def test_first():
    assert True


@pytest.mark.spec("ABC-001.a", "ABC-001.b")
def test_both():
    assert True
"""


class Repo:
    """A throwaway repository layout under tmp_path."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def spec(self, text: str = SPEC, name: str = "example") -> Path:
        path = self.root / "openspec" / "specs" / name / "spec.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def change(self, name: str, text: str, capability: str = "example") -> Path:
        path = self.root / "openspec" / "changes" / name / "specs" / capability / "spec.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def tests(self, text: str, name: str = "test_example.py") -> Path:
        path = self.root / "tests" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def junit(self, cases: dict[str, str], module: str = "tests.test_example") -> Path:
        body = []
        for name, outcome in cases.items():
            inner = {"failed": "<failure message='x'/>", "skipped": "<skipped/>"}.get(outcome, "")
            body.append(f'<testcase classname="{module}" name="{name}">{inner}</testcase>')
        path = self.root / "results.xml"
        path.write_text(
            f"<testsuites><testsuite name='pytest'>{''.join(body)}</testsuite></testsuites>"
        )
        return path


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


def _categories(report_findings: list[tuple[str, str]], category: str) -> set[str]:
    return {sid for cat, sid in report_findings if cat == category}


def _findings(root: Path, **kwargs: object) -> list[tuple[str, str]]:
    report = run(root, **kwargs)  # type: ignore[arg-type]
    return [(f.category, f.id) for f in report.findings]


# ── SPT-001 indexing ─────────────────────────────────────────────────────


@pytest.mark.spec("SPT-001.a")
def test_scenario_with_valid_id_is_indexed(repo: Repo) -> None:
    repo.spec()

    index = load_index(repo.root)

    scenario = index.living["ABC-001.a"]
    assert scenario.path == "openspec/specs/example/spec.md"
    assert scenario.requirement_id == "ABC-001"
    assert len(scenario.text_hash) == 16
    assert index.living["ABC-001.a"].text_hash != index.living["ABC-001.b"].text_hash


@pytest.mark.spec("SPT-001.b")
@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("### Requirement: ABC-001 Example requirement", "### Requirement: Example requirement"),
        ("#### Scenario: ABC-001.b Second case", "#### Scenario: Second case"),
    ],
)
def test_header_without_id_is_rejected(
    repo: Repo, capsys: pytest.CaptureFixture[str], old: str, new: str
) -> None:
    repo.spec(SPEC.replace(old, new))

    code = main(["--root", str(repo.root), "--static"])

    assert code == EXIT_ERROR
    assert "openspec/specs/example/spec.md:" in capsys.readouterr().err


@pytest.mark.spec("SPT-001.c")
def test_duplicate_scenario_id_is_rejected(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    repo.spec()
    repo.spec(SPEC, name="other")

    code = main(["--root", str(repo.root), "--static"])

    err = capsys.readouterr().err
    assert code == EXIT_ERROR
    assert "duplicate scenario ID ABC-001.a" in err
    assert "openspec/specs/example/spec.md" in err
    assert "openspec/specs/other/spec.md" in err


@pytest.mark.spec("SPT-001.d")
def test_scenario_id_must_belong_to_its_requirement(repo: Repo) -> None:
    repo.spec(SPEC.replace("ABC-001.b Second case", "ABC-002.a Second case"))

    with pytest.raises(SpecParseError) as excinfo:
        load_index(repo.root)

    assert "ABC-002.a is under requirement ABC-001" in str(excinfo.value)
    assert main(["--root", str(repo.root), "--static"]) == EXIT_ERROR


# ── SPT-002 tags ─────────────────────────────────────────────────────────


@pytest.mark.spec("SPT-002.a")
def test_single_and_multiple_tags_are_collected(repo: Repo) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH)

    report = run(repo.root, static=True)

    assert report.counts["covered"] == 2
    assert not report.failed
    from tools.spec_trace.tags import scan_tests

    coverage = scan_tests(repo.root).coverage()
    assert [t.node_id for t in coverage["ABC-001.a"]] == [
        "tests/test_example.py::test_first",
        "tests/test_example.py::test_both",
    ]
    assert [t.node_id for t in coverage["ABC-001.b"]] == ["tests/test_example.py::test_both"]


@pytest.mark.spec("SPT-002.b")
@pytest.mark.parametrize("bad", ["ABC-001", "abc"])
def test_malformed_tag_is_rejected(
    repo: Repo, capsys: pytest.CaptureFixture[str], bad: str
) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH + f'\n\n@pytest.mark.spec("{bad}")\ndef test_bad():\n    pass\n')

    code = main(["--root", str(repo.root), "--static"])

    out = capsys.readouterr().out
    assert code == EXIT_FINDINGS
    assert "malformed" in out
    assert bad in out
    assert "tests/test_example.py::test_bad" in out


@pytest.mark.spec("SPT-002.c")
def test_frontend_tests_count(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH.split('@pytest.mark.spec("ABC-001.a", ')[0])
    test_file = repo.root / "frontend" / "src" / "ui" / "Pill.test.tsx"
    test_file.parent.mkdir(parents=True)
    test_file.write_text(
        'import { spec } from "../test/spec";\n\n'
        'spec(["ABC-001.b"], "a pill can be chosen", async () => {\n'
        '  expect(choose("(")).toBe(true);\n'
        "});\n"
    )
    pytest_results = repo.junit({"test_first": "passed"})
    frontend_results = repo.root / "vitest.xml"

    def vitest(outcome: str) -> Path:
        inner = "<failure message='x'/>" if outcome == "failed" else ""
        frontend_results.write_text(
            "<testsuites><testsuite name='src/ui/Pill.test.tsx'>"
            '<testcase classname="src/ui/Pill.test.tsx" name="a pill can be chosen">'
            f"{inner}</testcase></testsuite></testsuites>"
        )
        return frontend_results

    args = ["--root", str(repo.root), "--results", str(pytest_results), "--results"]
    passing = main([*args, str(vitest("passed"))])
    passing_out = capsys.readouterr().out
    failing = main([*args, str(vitest("failed"))])
    failing_out = capsys.readouterr().out

    assert passing == EXIT_OK, passing_out
    assert failing == EXIT_FINDINGS
    assert "failing   ABC-001.b" in failing_out
    assert "frontend/src/ui/Pill.test.tsx::a pill can be chosen" in failing_out


@pytest.mark.spec("SPT-002.d")
def test_android_tests_count(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH.split('@pytest.mark.spec("ABC-001.a", ')[0])
    test_file = repo.root / "android/core/src/test/kotlin/now/autodo/core/PillTest.kt"
    test_file.parent.mkdir(parents=True)
    test_file.write_text(
        "package now.autodo.core\n\n"
        "class PillTest {\n"
        '    @Spec("ABC-001.b")\n'
        "    @Test\n"
        "    fun `a pill can be chosen`() {\n"
        '        assertTrue(choose("("))\n'
        "    }\n"
        "}\n"
    )
    pytest_results = repo.junit({"test_first": "passed"})
    gradle_results = repo.root / "TEST-now.autodo.core.PillTest.xml"
    gradle_results.write_text(
        '<testsuite name="now.autodo.core.PillTest">'
        '<testcase classname="now.autodo.core.PillTest" name="a pill can be chosen">'
        "<failure message='x'/></testcase></testsuite>"
    )

    args = ["--root", str(repo.root), "--results", str(pytest_results)]
    failing = main([*args, "--results", str(gradle_results)])
    failing_out = capsys.readouterr().out
    elsewhere = main(args)
    elsewhere_out = capsys.readouterr().out

    assert failing == EXIT_FINDINGS
    assert "failing   ABC-001.b" in failing_out
    pill = "PillTest.kt::PillTest::a pill can be chosen"
    assert pill in failing_out
    assert elsewhere == EXIT_OK, elsewhere_out


# ── SPT-003 coverage ─────────────────────────────────────────────────────


@pytest.mark.spec("SPT-003.a")
def test_uncovered_scenario_fails(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    repo.spec()
    repo.tests('import pytest\n\n\n@pytest.mark.spec("ABC-001.a")\ndef test_a():\n    pass\n')

    code = main(["--root", str(repo.root), "--static"])

    assert code == EXIT_FINDINGS
    assert "uncovered ABC-001.b" in capsys.readouterr().out


@pytest.mark.spec("SPT-003.b")
def test_fully_covered_specs_pass(repo: Repo) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH)

    assert main(["--root", str(repo.root), "--static"]) == EXIT_OK


# ── SPT-004 orphans and pending changes ──────────────────────────────────

DELTA = """\
# Spec Delta

## ADDED Requirements

### Requirement: ABC-002 New requirement
The system SHALL do a new thing.

#### Scenario: ABC-002.a New case
- **WHEN** a new thing happens
- **THEN** the system SHALL handle it
"""


@pytest.mark.spec("SPT-004.a")
def test_tag_for_unknown_id_fails(repo: Repo) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH + '\n\n@pytest.mark.spec("ZZZ-999.a")\ndef test_orphan():\n    pass\n')

    findings = _findings(repo.root, static=True)

    assert ("orphan", "ZZZ-999.a") in findings
    assert main(["--root", str(repo.root), "--static"]) == EXIT_FINDINGS


@pytest.mark.spec("SPT-004.b")
def test_tag_for_pending_scenario_is_accepted(repo: Repo) -> None:
    repo.spec()
    repo.change("add-thing", DELTA)
    repo.tests(TESTS_BOTH + '\n\n@pytest.mark.spec("ABC-002.a")\ndef test_new():\n    pass\n')

    findings = _findings(repo.root, static=True)

    assert ("pending", "ABC-002.a") in findings
    assert ("orphan", "ABC-002.a") not in findings
    assert main(["--root", str(repo.root), "--static"]) == EXIT_OK


@pytest.mark.spec("SPT-004.c")
def test_change_mode_checks_pending_coverage(repo: Repo) -> None:
    repo.spec()
    repo.change("add-thing", DELTA)
    repo.tests(TESTS_BOTH)

    assert main(["--root", str(repo.root), "--static"]) == EXIT_OK
    findings = _findings(repo.root, static=True, changes=["add-thing"])
    assert ("uncovered", "ABC-002.a") in findings
    code = main(["--root", str(repo.root), "--static", "--change", "add-thing"])
    assert code == EXIT_FINDINGS


REMOVAL = (
    DELTA
    + """
## REMOVED Requirements

### Requirement: ABC-001 Example requirement
**Reason**: Replaced by ABC-002.
**Migration**: None.
"""
)


def test_requirements_an_active_change_removes_need_no_test(repo: Repo) -> None:
    """Like a pending tag, a pending removal holds until the change is archived."""
    repo.spec()
    repo.change("replace-thing", REMOVAL)
    repo.tests('import pytest\n\n\n@pytest.mark.spec("ABC-002.a")\ndef test_new():\n    pass\n')

    findings = _findings(repo.root, static=True, changes=["replace-thing"])
    assert ("uncovered", "ABC-001.a") not in findings
    assert ("uncovered", "ABC-002.a") not in findings
    code = main(["--root", str(repo.root), "--static", "--change", "replace-thing"])
    assert code == EXIT_OK
    assert ("uncovered", "ABC-001.a") not in _findings(repo.root, static=True)


# ── SPT-005 results ──────────────────────────────────────────────────────


@pytest.mark.spec("SPT-005.a")
def test_failing_covering_test_fails_scenario(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH)
    results = repo.junit({"test_first": "failed", "test_both": "passed"})

    code = main(["--root", str(repo.root), "--results", str(results)])

    out = capsys.readouterr().out
    assert code == EXIT_FINDINGS
    assert "failing   ABC-001.a" in out
    assert "tests/test_example.py::test_first" in out
    assert "failing   ABC-001.b" not in out


@pytest.mark.spec("SPT-005.b")
def test_skipped_only_coverage_counts_as_uncovered(repo: Repo) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH)
    results = repo.junit({"test_first[x]": "passed", "test_both": "skipped"})

    findings = _findings(repo.root, results=[results])

    assert ("uncovered", "ABC-001.b") in findings
    assert ("uncovered", "ABC-001.a") not in findings


@pytest.mark.spec("SPT-005.c")
def test_static_mode_skips_pass_check(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH)
    results = repo.junit({"test_first": "failed", "test_both": "failed"})

    code = main(["--root", str(repo.root), "--static", "--results", str(results)])

    out = capsys.readouterr().out
    assert code == EXIT_OK
    assert "static mode: test results were not checked" in out


# ── SPT-006 trace lock ───────────────────────────────────────────────────


def _locked(repo: Repo) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH)
    assert main(["--root", str(repo.root), "--static", "--update-lock"]) == EXIT_OK


CHANGED_SPEC = SPEC.replace("respond differently", "respond in a new way")


@pytest.mark.spec("SPT-006.a")
def test_changed_scenario_with_unchanged_tests_is_drift(repo: Repo) -> None:
    _locked(repo)
    repo.spec(CHANGED_SPEC)

    findings = _findings(repo.root, static=True)

    assert ("drifted", "ABC-001.b") in findings
    assert ("drifted", "ABC-001.a") not in findings
    assert main(["--root", str(repo.root), "--static"]) == EXIT_FINDINGS


@pytest.mark.spec("SPT-006.b")
def test_changed_scenario_with_changed_test_is_not_drift(repo: Repo) -> None:
    _locked(repo)
    repo.spec(CHANGED_SPEC)
    repo.tests(
        TESTS_BOTH.replace(
            "def test_both():\n    assert True", "def test_both():\n    x = 1\n    assert x"
        )
    )

    findings = _findings(repo.root, static=True)

    assert not [f for f in findings if f[0] == "drifted"]


@pytest.mark.spec("SPT-006.c")
def test_new_scenario_is_not_drift(repo: Repo) -> None:
    _locked(repo)
    extra = (
        "\n#### Scenario: ABC-001.c Third case\n"
        "- **WHEN** a third thing\n"
        "- **THEN** it SHALL work\n"
    )
    repo.spec(SPEC + extra)
    repo.tests(TESTS_BOTH + '\n\n@pytest.mark.spec("ABC-001.c")\ndef test_c():\n    pass\n')

    findings = _findings(repo.root, static=True)

    assert findings == []


@pytest.mark.spec("SPT-006.d")
def test_lock_written_only_on_request_and_deterministically(repo: Repo) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH)
    lock_file = repo.root / LOCK_PATH

    run(repo.root, static=True)
    assert not lock_file.exists()

    run(repo.root, static=True, update_lock=True)
    first = lock_file.read_bytes()
    run(repo.root, static=True, update_lock=True)
    second = lock_file.read_bytes()

    assert first == second
    data = json.loads(first)
    assert list(data["scenarios"]) == sorted(data["scenarios"])
    assert data["scenarios"]["ABC-001.b"]["tests"] == {
        "tests/test_example.py::test_both": data["scenarios"]["ABC-001.b"]["tests"][
            "tests/test_example.py::test_both"
        ]
    }

    repo.spec(CHANGED_SPEC)
    run(repo.root, static=True)
    assert lock_file.read_bytes() == first


@pytest.mark.spec("SPT-006.e")
def test_stale_lock_entries_fail(repo: Repo) -> None:
    _locked(repo)
    repo.spec(SPEC.split("#### Scenario: ABC-001.b")[0])
    repo.tests(TESTS_BOTH.replace('"ABC-001.a", "ABC-001.b"', '"ABC-001.a"'))

    assert ("stale", "ABC-001.b") in _findings(repo.root, static=True)
    assert main(["--root", str(repo.root), "--static"]) == EXIT_FINDINGS

    run(repo.root, static=True, update_lock=True)
    data = json.loads((repo.root / LOCK_PATH).read_text())
    assert "ABC-001.b" not in data["scenarios"]
    assert main(["--root", str(repo.root), "--static"]) == EXIT_OK


@pytest.mark.spec("SPT-006.f")
def test_whitespace_only_edits_are_not_text_changes(repo: Repo) -> None:
    repo.spec()
    before = load_index(repo.root).living["ABC-001.b"].text_hash
    rewrapped = SPEC.replace(
        "- **WHEN** something else happens", "-   **WHEN**   something\n    else happens"
    )
    repo.spec(textwrap.dedent(rewrapped))

    after = load_index(repo.root).living["ABC-001.b"].text_hash

    assert after == before


# ── SPT-007 report and exit codes ────────────────────────────────────────


@pytest.mark.spec("SPT-007.a")
def test_human_report_shows_counts(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    repo.spec()
    repo.tests(TESTS_BOTH)

    main(["--root", str(repo.root), "--static"])

    first_line = capsys.readouterr().out.splitlines()[0]
    for key in (
        "scenarios 2",
        "covered 2",
        "uncovered 0",
        "orphan 0",
        "failing 0",
        "drifted 0",
        "stale 0",
        "pending 0",
    ):
        assert key in first_line


@pytest.mark.spec("SPT-007.b")
def test_json_report_is_machine_readable(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    repo.spec()
    repo.tests('import pytest\n\n\n@pytest.mark.spec("ABC-001.a")\ndef test_a():\n    pass\n')

    code = main(["--root", str(repo.root), "--static", "--json"])

    document = json.loads(capsys.readouterr().out)
    assert code == EXIT_FINDINGS
    assert document["ok"] is False
    assert document["findings"] == [
        {
            "category": "uncovered",
            "id": "ABC-001.b",
            "location": "openspec/specs/example/spec.md:15",
            "detail": "no tagged test",
        }
    ]


@pytest.mark.spec("SPT-007.c")
def test_exit_codes_distinguish_findings_from_errors(repo: Repo) -> None:
    repo.spec()
    repo.tests('import pytest\n\n\n@pytest.mark.spec("ABC-001.a")\ndef test_a():\n    pass\n')

    assert main(["--root", str(repo.root), "--static"]) == EXIT_FINDINGS
    assert main(["--root", str(repo.root), "--no-such-flag"]) == EXIT_ERROR
    assert main(["--root", str(repo.root), "--results", str(repo.root / "missing.xml")]) == (
        EXIT_ERROR
    )
    repo.spec(SPEC.replace("ABC-001.a First", "First"))
    assert main(["--root", str(repo.root), "--static"]) == EXIT_ERROR
