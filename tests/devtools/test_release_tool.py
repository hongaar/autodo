"""Changelog fragments, the changelog gate, preparing a release, release notes and the derived next
version (spec REL-003, REL-004, REL-005.c, REL-009, REL-010, REL-011)."""

from __future__ import annotations

import subprocess
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import pytest

from autodo.core.release import Version
from tools.release import (
    ReleaseError,
    _runner,  # pyright: ignore[reportPrivateUsage]
    branch_changes,
    check_changelog,
    next_version,
    prepare,
    release_notes,
)
from tools.release.__main__ import main

SPEC = "openspec/specs/platform/web-ui/spec.md"
DAY = date(2027, 1, 10)


def _fragment(root: Path, name: str, kind: str, body: str, *, extra: str = "") -> Path:
    path = root / "changelog.d" / f"{name}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"---\ntype: {kind}\n{extra}---\n{body}\n", encoding="utf-8")
    return path


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout


def _repo(tmp_path: Path) -> Path:
    """A clone of a bare 'origin' with main checked out and one commit."""
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    root = tmp_path / "work"
    _git(tmp_path, "clone", "-q", str(origin), str(root))
    _git(root, "config", "user.email", "dev@example.com")
    _git(root, "config", "user.name", "Dev")
    _git(root, "switch", "-q", "-c", "main")
    (root / "pyproject.toml").write_text('[project]\nname = "autodo"\nversion = "1.0.0"\n')
    (root / "uv.lock").write_text('[[package]]\nname = "autodo"\nversion = "1.0.0"\n')
    (root / SPEC).parent.mkdir(parents=True)
    (root / SPEC).write_text("# spec\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    _git(root, "push", "-q", "-u", "origin", "main")
    return root


# ── REL-003 ─────────────────────────────────────────────────────────────────


@pytest.mark.spec("REL-003.a")
def test_spec_change_without_a_fragment_fails(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _git(root, "switch", "-q", "-c", "feature")
    (root / SPEC).write_text("# spec, changed\n")

    changed = branch_changes(root)
    problems = check_changelog(root, changed)

    assert changed == [SPEC]
    assert len(problems) == 1 and "adds no changelog fragment" in problems[0]


@pytest.mark.spec("REL-003.b")
def test_spec_change_with_a_fragment_passes(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _git(root, "switch", "-q", "-c", "feature")
    (root / SPEC).write_text("# spec, changed\n")
    _fragment(root, "example-change", "new", "You can now do the thing.")

    assert check_changelog(root, branch_changes(root)) == []


@pytest.mark.spec("REL-003.c")
@pytest.mark.parametrize(
    ("kind", "body", "rule"),
    [
        ("feature", "You can now do it.", "is not one of"),
        ("new", "", "empty"),
        ("new", "One. Two. Three. Four.", "4 sentences"),
        ("new", "word " * 90, "characters"),
        ("new", "Covers REL-003 now.", "scenario ID"),
        ("fixed", "Fixes the bug in #12.", "issue"),
        ("better", "Run `autodo upgrade` to get it.", "code"),
    ],
)
def test_malformed_fragments_fail(tmp_path: Path, kind: str, body: str, rule: str) -> None:
    path = _fragment(tmp_path, "bad", kind, body)

    problems = check_changelog(tmp_path, [])

    assert any(str(path) in p and rule in p for p in problems), problems


@pytest.mark.spec("REL-003.c")
def test_fragment_without_front_matter_fails(tmp_path: Path) -> None:
    (tmp_path / "changelog.d").mkdir()
    (tmp_path / "changelog.d" / "bare.md").write_text("You can now do it.\n")
    assert any("front matter" in p for p in check_changelog(tmp_path, []))


@pytest.mark.spec("REL-003.d")
def test_branches_without_spec_changes_need_none(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _git(root, "switch", "-q", "-c", "feature")
    (root / "src.py").write_text("x = 1\n")
    (root / "docs.md").write_text("docs\n")

    assert check_changelog(root, branch_changes(root)) == []


# ── REL-004 ─────────────────────────────────────────────────────────────────

CHANGELOG = """# Changelog

What changed.

## 1.1.0-rc.1 (2027-01-01)

### New
- Earlier candidate entry.

## 1.0.0 (2026-12-10)

### New
- First.
"""


class FakeGh:
    def __init__(self, root: Path) -> None:
        self.real = _runner(root)
        self.calls: list[list[str]] = []

    def __call__(self, argv: Sequence[str]) -> str:
        if argv[0] == "gh":
            self.calls.append(list(argv))
            return "https://github.example/pr/1\n"
        return self.real(argv)


def _with_fragments(root: Path) -> None:
    (root / "CHANGELOG.md").write_text(CHANGELOG)
    _fragment(root, "a-new-thing", "new", "You can now see what changed.")
    _fragment(root, "a-fix", "fixed", "Backups no longer stop at midnight.")
    _fragment(root, "a-spec-fix", "internal", "A scenario was worded more precisely.")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "work")
    _git(root, "push", "-q")


@pytest.mark.spec("REL-004.a")
def test_a_stable_release_folds_the_fragments(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _with_fragments(root)
    gh = FakeGh(root)

    url = prepare(root, "1.1.0", day=DAY, run=gh)

    assert url == "https://github.example/pr/1"
    assert 'version = "1.1.0"' in (root / "pyproject.toml").read_text()
    assert 'version = "1.1.0"' in (root / "uv.lock").read_text()
    changelog = (root / "CHANGELOG.md").read_text()
    assert changelog == (
        "# Changelog\n\nWhat changed.\n\n"
        "## 1.1.0 (2027-01-10)\n\n### New\n- You can now see what changed.\n\n"
        "### Fixed\n- Backups no longer stop at midnight.\n\n"
        "## 1.0.0 (2026-12-10)\n\n### New\n- First.\n"
    )
    assert list((root / "changelog.d").glob("*.md")) == []
    assert _git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() == "release/v1.1.0"
    assert _git(root, "log", "-1", "--format=%s").strip() == "chore(release): v1.1.0"
    assert _git(root, "ls-remote", "origin", "release/v1.1.0").strip()
    (call,) = gh.calls
    assert call[:3] == ["gh", "pr", "create"] and "release/v1.1.0" in call


@pytest.mark.spec("REL-004.b")
def test_a_release_candidate_keeps_the_fragments(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _with_fragments(root)

    prepare(root, "1.1.0-rc.2", day=DAY, run=FakeGh(root))

    changelog = (root / "CHANGELOG.md").read_text()
    assert changelog.index("## 1.1.0-rc.2") < changelog.index("## 1.1.0-rc.1")
    assert len(list((root / "changelog.d").glob("*.md"))) == 3


@pytest.mark.spec("REL-004.c")
@pytest.mark.parametrize(
    "case", ["dirty", "branch", "behind", "older", "same", "promote-and-version"]
)
def test_bad_starting_points_are_refused(tmp_path: Path, case: str) -> None:
    root = _repo(tmp_path)
    _with_fragments(root)
    target = "1.1.0"
    if case == "dirty":
        (root / "scratch.txt").write_text("x")
    elif case == "branch":
        _git(root, "switch", "-q", "-c", "elsewhere")
    elif case == "behind":
        other = tmp_path / "other"
        _git(tmp_path, "clone", "-q", str(tmp_path / "origin.git"), str(other))
        _git(other, "config", "user.email", "dev@example.com")
        _git(other, "config", "user.name", "Dev")
        (other / "more.txt").write_text("more")
        _git(other, "add", "-A")
        _git(other, "commit", "-q", "-m", "more")
        _git(other, "push", "-q")
    elif case == "older":
        target = "0.9.0"
    elif case == "same":
        target = "1.0.0"
    before = _git(root, "status", "--porcelain")
    gh = FakeGh(root)

    with pytest.raises(ReleaseError):
        prepare(root, target, promote=case == "promote-and-version", day=DAY, run=gh)

    assert gh.calls == []
    assert _git(root, "status", "--porcelain") == before
    assert 'version = "1.0.0"' in (root / "pyproject.toml").read_text()
    assert not _git(root, "branch", "--list", "release/*").strip()


@pytest.mark.spec("REL-004.d")
def test_a_stable_release_needs_something_to_tell(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _fragment(root, "a-spec-fix", "internal", "A scenario was worded more precisely.")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "work")
    _git(root, "push", "-q")

    with pytest.raises(ReleaseError, match="nothing to tell"):
        prepare(root, "1.1.0", day=DAY, run=FakeGh(root))


# ── REL-005.c ───────────────────────────────────────────────────────────────


@pytest.mark.spec("REL-005.c")
def test_release_notes_come_from_the_changelog(tmp_path: Path) -> None:
    (tmp_path / "CHANGELOG.md").write_text(
        "# Changelog\n\n## 1.1.0 (2027-01-10)\n\n### New\n- Two.\n\n"
        "## 1.0.0 (2026-12-10)\n\n### New\n- First.\n"
    )
    assert release_notes(tmp_path, Version.parse("1.1.0")) == "### New\n- Two.\n"
    with pytest.raises(ReleaseError):
        release_notes(tmp_path, Version.parse("1.2.0"))


# ── REL-009 ─────────────────────────────────────────────────────────────────

BREAKING = "breaking: true\n"


@pytest.mark.spec("REL-009.a")
def test_only_a_heads_up_can_be_breaking(tmp_path: Path) -> None:
    _fragment(tmp_path, "ok", "heads-up", "Old backups need a fresh start.", extra=BREAKING)
    assert check_changelog(tmp_path, []) == []

    new = _fragment(tmp_path, "new", "new", "You can now do it.", extra=BREAKING)
    odd = _fragment(tmp_path, "odd", "heads-up", "Read this first.", extra="breaking: yes\n")
    problems = check_changelog(tmp_path, [])

    assert any(str(new) in p and "heads-up" in p for p in problems), problems
    assert any(str(odd) in p and "breaking" in p for p in problems), problems
    assert len(problems) == 2


# ── REL-010 ─────────────────────────────────────────────────────────────────


def _state(root: Path, current: str, changelog: str, fragments: dict[str, tuple[str, str]]) -> None:
    (root / "pyproject.toml").write_text(f'[project]\nname = "autodo"\nversion = "{current}"\n')
    (root / "CHANGELOG.md").write_text(changelog)
    for path in (root / "changelog.d").glob("*.md") if (root / "changelog.d").is_dir() else []:
        path.unlink()
    for name, (kind, extra) in fragments.items():
        _fragment(root, name, kind, f"Something about {name}.", extra=extra)


STABLE_123 = "# Changelog\n\n## 1.2.3 (2027-01-01)\n\n### Fixed\n- A fix.\n"
FIXES = {"a-fix": ("fixed", ""), "a-spec-fix": ("internal", "")}
NEW = {**FIXES, "a-thing": ("new", "")}
BREAK = {**NEW, "a-break": ("heads-up", BREAKING)}


def _commit(root: Path) -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "work")
    _git(root, "push", "-q")


@pytest.mark.spec("REL-010.a")
@pytest.mark.parametrize(
    ("fragments", "expected"), [(FIXES, "1.2.4"), (NEW, "1.3.0"), (BREAK, "2.0.0-rc.1")]
)
def test_the_fragments_decide_the_version(
    tmp_path: Path, fragments: dict[str, tuple[str, str]], expected: str
) -> None:
    root = _repo(tmp_path)
    _state(root, "1.2.3", STABLE_123, fragments)
    _commit(root)

    prepare(root, day=DAY, run=FakeGh(root))

    assert f'version = "{expected}"' in (root / "pyproject.toml").read_text()
    assert _git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() == f"release/v{expected}"


@pytest.mark.spec("REL-010.b")
def test_release_candidates_count_up(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _state(root, "2.0.0-rc.1", STABLE_123, BREAK)
    _commit(root)

    prepare(root, day=DAY, run=FakeGh(root))

    assert 'version = "2.0.0-rc.2"' in (root / "pyproject.toml").read_text()
    assert len(list((root / "changelog.d").glob("*.md"))) == len(BREAK)


@pytest.mark.spec("REL-010.c")
@pytest.mark.parametrize(
    ("current", "expected"), [("0.0.0", "1.0.0-rc.1"), ("1.0.0-rc.1", "1.0.0-rc.2")]
)
def test_the_first_stable_release_is_1_0_0(tmp_path: Path, current: str, expected: str) -> None:
    changelog = "# Changelog\n\n## 1.0.0-rc.1 (2027-01-01)\n\n### New\n- Early.\n"
    _state(tmp_path, current, changelog, {"a-thing": ("new", "")})
    assert next_version(tmp_path) == Version.parse(expected)


@pytest.mark.spec("REL-010.d")
def test_previewing_the_next_version(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _repo(tmp_path)
    _state(root, "1.2.3", STABLE_123, {"a-thing": ("new", "")})
    _commit(root)

    def snapshot() -> tuple[str, str, str]:
        return (
            _git(root, "status", "--porcelain"),
            _git(root, "branch", "--list"),
            _git(root, "ls-remote", "origin"),
        )

    before = snapshot()
    assert main(["next"], root=root) == 0
    assert snapshot() == before

    _fragment(root, "a-break", "heads-up", "Old state needs a restore.", extra=BREAKING)
    _commit(root)
    before = snapshot()
    assert main(["next"], root=root) == 0
    assert snapshot() == before

    assert capsys.readouterr().out.split() == ["1.3.0", "2.0.0-rc.1"]


# ── REL-011 ─────────────────────────────────────────────────────────────────

RC_CHANGELOG = (
    "# Changelog\n\n## 2.0.0-rc.2 (2027-01-05)\n\n### Heads-up\n- Second.\n\n"
    "## 2.0.0-rc.1 (2027-01-03)\n\n### Heads-up\n- First.\n\n"
    "## 1.2.3 (2027-01-01)\n\n### Fixed\n- A fix.\n"
)


@pytest.mark.spec("REL-011.a")
def test_a_candidate_is_promoted(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _state(root, "2.0.0-rc.2", RC_CHANGELOG, {"a-break": ("heads-up", BREAKING)})
    _commit(root)

    prepare(root, promote=True, day=DAY, run=FakeGh(root))

    assert 'version = "2.0.0"' in (root / "pyproject.toml").read_text()
    changelog = (root / "CHANGELOG.md").read_text()
    assert "## 2.0.0 (2027-01-10)" in changelog
    assert "rc." not in changelog
    assert "## 1.2.3" in changelog
    assert list((root / "changelog.d").glob("*.md")) == []


@pytest.mark.spec("REL-011.b")
def test_nothing_to_promote(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _state(root, "1.3.0", STABLE_123, NEW)
    _commit(root)
    before = _git(root, "status", "--porcelain")
    gh = FakeGh(root)

    with pytest.raises(ReleaseError, match="not a release candidate"):
        prepare(root, promote=True, day=DAY, run=gh)

    assert gh.calls == []
    assert _git(root, "status", "--porcelain") == before
    assert not _git(root, "branch", "--list", "release/*").strip()
