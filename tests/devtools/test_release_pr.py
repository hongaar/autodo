"""The standing release pull request: what is unreleased, the plan, and keeping the release branches
and their pull requests up to date, and refusing a stale release branch (spec REL-011 to REL-016)."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import pytest

from autodo.core.release import Version
from tools.release import (
    _runner,  # pyright: ignore[reportPrivateUsage]
    check_release_branch,
    plan_release,
    sync_release_prs,
)

DAY = date(2027, 1, 10)
REPO = "example/autodo"
BREAKING = "breaking: true\n"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout


def _fragment(root: Path, name: str, kind: str, extra: str = "") -> None:
    path = root / "changelog.d" / f"{name}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"---\ntype: {kind}\n{extra}---\nSomething about {name}.\n", encoding="utf-8")


def _commit(root: Path, message: str) -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)
    _git(root, "push", "-q", "origin", "HEAD:main")


def _set_version(root: Path, version: str, changelog: str) -> None:
    (root / "pyproject.toml").write_text(f'[project]\nname = "autodo"\nversion = "{version}"\n')
    (root / "CHANGELOG.md").write_text(changelog)


def _repo(tmp_path: Path, version: str, changelog: str, kept: dict[str, str] | None = None) -> Path:
    """A clone of a bare 'origin' with main at ``version``, set by a release commit that keeps
    the ``kept`` fragments (name -> type), as a candidate's release commit does."""
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    root = tmp_path / "work"
    _git(tmp_path, "clone", "-q", str(origin), str(root))
    _git(root, "config", "user.email", "dev@example.com")
    _git(root, "config", "user.name", "Dev")
    _git(root, "switch", "-q", "-c", "main")
    (root / "README.md").write_text("autodo\n")
    _commit(root, "init")
    for name, kind in (kept or {}).items():
        _fragment(root, name, kind)
    _set_version(root, version, changelog)
    _commit(root, f"chore(release): v{version}")
    return root


STABLE_123 = "# Changelog\n\n## 1.2.3 (2027-01-01)\n\n### Fixed\n- A fix.\n"


class FakeGh:
    """Runs git for real; answers the GitHub API from a list of open pull requests."""

    def __init__(self, root: Path, open_prs: dict[str, int] | None = None) -> None:
        self.real = _runner(root)
        self.open = dict(open_prs or {})
        self.calls: list[list[str]] = []
        self.pushed: list[str] = []

    def __call__(self, argv: Sequence[str]) -> str:
        args = list(argv)
        if args[:2] == ["git", "push"]:
            self.pushed.append(args[-1])
        if args[0] != "gh":
            return self.real(args)
        self.calls.append(args)
        endpoint = next(a for a in args[2:] if a.startswith("repos/"))
        if "pulls?" in endpoint:
            branch = endpoint.split(":", 1)[1]
            number = self.open.get(branch)
            return json.dumps([{"number": number}] if number else [])
        if endpoint.endswith("/pulls"):
            head = next(a for a in args if a.startswith("head="))[5:]
            self.open[head] = 100 + len(self.open)
            return "https://github.example/pr/new\n"
        return "https://github.example/pr/1\n"

    def kinds(self) -> list[str]:
        """Each GitHub call as create, update, close or dispatch, with its branch or number."""
        out: list[str] = []
        for call in self.calls:
            endpoint = next(a for a in call[2:] if a.startswith("repos/"))
            if "pulls?" in endpoint:
                continue
            if endpoint.endswith("/dispatches"):
                out.append(f"dispatch {next(a for a in call if a.startswith('ref='))[4:]}")
            elif endpoint.endswith("/pulls"):
                out.append(f"create {next(a for a in call if a.startswith('head='))[5:]}")
            elif "state=closed" in call:
                out.append(f"close {endpoint.rsplit('/', 1)[1]}")
            else:
                out.append(f"update {endpoint.rsplit('/', 1)[1]}")
        return out


def _branch_file(root: Path, branch: str, path: str) -> str:
    _git(root, "fetch", "-q", "origin", branch)
    return _git(root, "show", f"FETCH_HEAD:{path}")


# ── REL-011 ─────────────────────────────────────────────────────────────────


@pytest.mark.spec("REL-011.a")
def test_the_promote_plan_names_the_stable_version(tmp_path: Path) -> None:
    root = _repo(tmp_path, "2.0.0-rc.2", STABLE_123)
    _fragment(root, "a-break", "heads-up", BREAKING)
    _commit(root, "feat: break")
    assert plan_release(root, promote=True).version == Version.parse("2.0.0")


@pytest.mark.spec("REL-011.b")
def test_the_promote_plan_refuses_without_a_candidate(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.3.0", STABLE_123)
    plan = plan_release(root, promote=True)
    assert plan.version is None and "not a release candidate" in plan.reason


# ── REL-012 ─────────────────────────────────────────────────────────────────


@pytest.mark.spec("REL-012.a")
def test_something_to_release(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.2.3", STABLE_123)
    _fragment(root, "a-fix", "fixed")
    _commit(root, "fix: a fix")
    head = _git(root, "rev-parse", "HEAD").strip()
    gh = FakeGh(root)

    assert plan_release(root).version == Version.parse("1.2.4")
    sync_release_prs(root, REPO, day=DAY, run=gh)

    assert gh.pushed == ["HEAD:refs/heads/release/next"]
    assert gh.kinds() == ["create release/next", "dispatch release/next"]
    _git(root, "fetch", "-q", "origin", "release/next")
    log = _git(root, "log", "--format=%s", f"{head}..FETCH_HEAD").splitlines()
    assert log == ["chore(release): v1.2.4"]
    assert _git(root, "rev-parse", "FETCH_HEAD~1").strip() == head
    assert 'version = "1.2.4"' in _branch_file(root, "release/next", "pyproject.toml")
    assert "## 1.2.4 (2027-01-10)" in _branch_file(root, "release/next", "CHANGELOG.md")
    # main itself is untouched
    assert _git(root, "rev-parse", "origin/main").strip() == head


@pytest.mark.spec("REL-012.a")
def test_an_open_release_pull_request_is_updated(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.2.3", STABLE_123)
    _fragment(root, "a-fix", "fixed")
    _commit(root, "fix: a fix")
    gh = FakeGh(root, {"release/next": 7})

    sync_release_prs(root, REPO, day=DAY, run=gh)

    assert gh.kinds() == ["update 7", "dispatch release/next"]


@pytest.mark.spec("REL-012.b")
@pytest.mark.parametrize("kind", ["internal", None])
def test_nothing_to_release(tmp_path: Path, kind: str | None) -> None:
    root = _repo(tmp_path, "1.2.3", STABLE_123)
    if kind:
        _fragment(root, "a-spec-fix", kind)
    (root / "code.py").write_text("x = 1\n")
    _commit(root, "refactor: tidy")

    plan = plan_release(root)
    assert plan.version is None and "nothing user-visible" in plan.reason

    gh = FakeGh(root, {"release/next": 7})
    sync_release_prs(root, REPO, day=DAY, run=gh)
    assert gh.pushed == []
    assert gh.kinds() == ["close 7"]


@pytest.mark.spec("REL-012.c")
def test_a_candidates_fragments_count_once(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.2.3", STABLE_123)
    _fragment(root, "a-break", "heads-up", BREAKING)
    _commit(root, "feat!: break")
    # the release commit for the candidate keeps the fragment (REL-004.b)
    _set_version(root, "2.0.0-rc.1", STABLE_123 + "\n## 2.0.0-rc.1 (2027-01-05)\n")
    _commit(root, "chore(release): v2.0.0-rc.1")

    assert plan_release(root).version is None

    _fragment(root, "a-fix", "fixed")
    _commit(root, "fix: a fix")
    assert plan_release(root).version == Version.parse("2.0.0-rc.2")


# ── REL-013 ─────────────────────────────────────────────────────────────────


@pytest.mark.spec("REL-013.a")
def test_promotion_opens_its_own_pull_request(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.0.0-rc.2", "# Changelog\n\n## 1.0.0-rc.2 (2027-01-05)\n")
    _fragment(root, "a-thing", "new")
    _commit(root, "feat: a thing")
    gh = FakeGh(root)

    sync_release_prs(root, REPO, day=DAY, run=gh)

    assert sorted(gh.pushed) == ["HEAD:refs/heads/release/next", "HEAD:refs/heads/release/promote"]
    assert "create release/promote" in gh.kinds() and "dispatch release/promote" in gh.kinds()
    assert 'version = "1.0.0"' in _branch_file(root, "release/promote", "pyproject.toml")
    assert 'version = "1.0.0-rc.3"' in _branch_file(root, "release/next", "pyproject.toml")


@pytest.mark.spec("REL-013.a")
def test_an_open_promotion_is_rebuilt_on_each_push(tmp_path: Path) -> None:
    root = _repo(
        tmp_path, "1.0.0-rc.2", "# Changelog\n\n## 1.0.0-rc.2 (2027-01-05)\n", {"a-thing": "new"}
    )
    (root / "code.py").write_text("x = 1\n")
    _commit(root, "refactor: tidy")
    gh = FakeGh(root, {"release/promote": 9})

    sync_release_prs(root, REPO, day=DAY, run=gh)

    assert gh.pushed == ["HEAD:refs/heads/release/promote"]
    assert gh.kinds() == ["update 9", "dispatch release/promote"]


@pytest.mark.spec("REL-013.b")
def test_nothing_to_promote(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.3.0", STABLE_123)
    gh = FakeGh(root, {"release/promote": 9})

    lines = sync_release_prs(root, REPO, day=DAY, run=gh)

    assert gh.pushed == []
    assert gh.kinds() == ["close 9"]
    assert any("not a release candidate" in line for line in lines)


# ── REL-014 ─────────────────────────────────────────────────────────────────


@pytest.mark.spec("REL-014.a")
def test_only_release_branches_are_pushed_and_ci_runs_on_each(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.0.0-rc.2", "# Changelog\n\n## 1.0.0-rc.2 (2027-01-05)\n")
    _fragment(root, "a-thing", "new")
    _commit(root, "feat: a thing")
    gh = FakeGh(root)

    sync_release_prs(root, REPO, day=DAY, run=gh)

    branches = {p.removeprefix("HEAD:refs/heads/") for p in gh.pushed}
    assert branches <= {"release/next", "release/promote"}
    dispatched = {k.split()[1] for k in gh.kinds() if k.startswith("dispatch")}
    assert dispatched == branches
    for call in gh.calls:
        endpoint = next(a for a in call[2:] if a.startswith("repos/"))
        if endpoint.endswith("/dispatches"):
            assert endpoint == f"repos/{REPO}/actions/workflows/ci.yml/dispatches"


# ── REL-015 ─────────────────────────────────────────────────────────────────


def _section(changelog: str, version: str) -> str:
    start = changelog.index(f"## {version} ")
    end = changelog.find("\n## ", start)
    return changelog[start : end if end != -1 else None]


@pytest.mark.spec("REL-015.a")
def test_a_release_candidate_tells_only_what_is_new(tmp_path: Path) -> None:
    rc1 = "# Changelog\n\n## 1.0.0-rc.1 (2027-01-05)\n"
    root = _repo(tmp_path, "1.0.0-rc.1", rc1, {"a-folders": "new", "a-launcher": "new"})
    _fragment(root, "a-ledger", "new")
    _commit(root, "feat: a ledger")

    sync_release_prs(root, REPO, day=DAY, run=FakeGh(root))

    section = _section(_branch_file(root, "release/next", "CHANGELOG.md"), "1.0.0-rc.2")
    assert "Something about a-ledger." in section
    assert "a-folders" not in section and "a-launcher" not in section


@pytest.mark.spec("REL-015.b")
def test_a_promotion_tells_everything_its_candidates_released(tmp_path: Path) -> None:
    rc1 = "# Changelog\n\n## 1.0.0-rc.1 (2027-01-05)\n"
    root = _repo(tmp_path, "1.0.0-rc.1", rc1, {"a-folders": "new", "a-launcher": "new"})
    _fragment(root, "a-ledger", "new")
    _commit(root, "feat: a ledger")
    rc2 = rc1.replace("# Changelog\n\n", "# Changelog\n\n## 1.0.0-rc.2 (2027-01-07)\n\n")
    _set_version(root, "1.0.0-rc.2", rc2)
    _commit(root, "chore(release): v1.0.0-rc.2")
    _fragment(root, "a-fix", "fixed")
    _commit(root, "fix: a fix")

    sync_release_prs(root, REPO, day=DAY, run=FakeGh(root))

    changelog = _branch_file(root, "release/promote", "CHANGELOG.md")
    section = _section(changelog, "1.0.0")
    for name in ("a-folders", "a-launcher", "a-ledger", "a-fix"):
        assert changelog.count(f"Something about {name}.") == 1
        assert f"Something about {name}." in section
    assert "## 1.0.0-rc" not in changelog


# ── REL-016 ─────────────────────────────────────────────────────────────────


def _built(root: Path) -> str:
    """Build release/next on main's head, as the workflow does, and return its head commit."""
    sync_release_prs(root, REPO, day=DAY, run=FakeGh(root))
    _git(root, "fetch", "-q", "origin", "release/next")
    return _git(root, "rev-parse", "FETCH_HEAD").strip()


def _head(root: Path) -> str:
    return _git(root, "rev-parse", "HEAD").strip()


@pytest.mark.spec("REL-016.a")
def test_a_freshly_built_release_branch_passes(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.2.3", STABLE_123)
    _fragment(root, "a-fix", "fixed")
    _commit(root, "fix: a fix")
    head = _built(root)

    assert check_release_branch(root, head, _head(root), "release/next") == []


@pytest.mark.spec("REL-016.a")
def test_a_freshly_built_promotion_branch_passes(tmp_path: Path) -> None:
    rc1 = STABLE_123.replace("## 1.2.3", "## 2.0.0-rc.1 (2027-01-05)\n\n## 1.2.3")
    root = _repo(tmp_path, "2.0.0-rc.1", rc1, {"a-break": "heads-up"})
    _fragment(root, "a-break", "heads-up", BREAKING)
    _commit(root, "feat: break")
    sync_release_prs(root, REPO, day=DAY, run=FakeGh(root))
    _git(root, "fetch", "-q", "origin", "release/promote")
    head = _git(root, "rev-parse", "FETCH_HEAD").strip()

    assert check_release_branch(root, head, _head(root), "release/promote") == []


@pytest.mark.spec("REL-016.b")
def test_a_release_branch_updated_by_merging_main_fails(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.2.3", STABLE_123)
    _fragment(root, "a-fix", "fixed")
    _commit(root, "fix: a fix")
    stale = _built(root)
    _fragment(root, "a-thing", "new")
    _commit(root, "feat: a thing")
    base = _head(root)
    _git(root, "switch", "-q", "--detach", stale)
    _git(root, "merge", "-q", "--no-edit", "main")

    problems = check_release_branch(root, _head(root), base, "release/next")

    assert problems and any("rebuild" in p for p in problems)


@pytest.mark.spec("REL-016.b")
def test_a_release_branch_behind_main_fails(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.2.3", STABLE_123)
    _fragment(root, "a-fix", "fixed")
    _commit(root, "fix: a fix")
    stale = _built(root)
    _fragment(root, "a-thing", "new")
    _commit(root, "feat: a thing")

    assert check_release_branch(root, stale, _head(root), "release/next")


@pytest.mark.spec("REL-016.c")
def test_a_release_commit_rebased_onto_a_newer_main_fails(tmp_path: Path) -> None:
    root = _repo(tmp_path, "1.2.3", STABLE_123)
    _fragment(root, "a-fix", "fixed")
    _commit(root, "fix: a fix")
    stale = _built(root)
    _fragment(root, "a-thing", "new")
    _commit(root, "feat: a thing")
    base = _head(root)
    _git(root, "switch", "-q", "--detach", base)
    _git(root, "cherry-pick", stale)

    problems = check_release_branch(root, _head(root), base, "release/next")

    assert problems and any("1.3.0" in p for p in problems)
