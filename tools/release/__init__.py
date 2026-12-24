"""Changelog fragments, the changelog gate and release preparation (REL-003, REL-004, REL-005.c,
REL-015).

``uv run python -m tools.release <command>``:

- ``check-changelog``: the ``changelog`` gate. A branch that changes a living spec adds a fragment.
- ``prepare [--promote | <version>]``: fold the fragments into ``CHANGELOG.md``, bump the version
  and open the release pull request. Without a version, the fragments decide it (REL-010);
  ``--promote`` turns the current release candidate into its stable version (REL-011).
- ``next``: print the version ``prepare`` would derive, and change nothing.
- ``plan [--promote]``: say whether there is something to release, and which version (REL-012).
- ``sync-prs``: rebuild ``release/next``, and ``release/promote`` while ``main`` is at a release
  candidate, and keep their pull requests in step; run by ``release-pr.yml`` (REL-012 to REL-014).
- ``check-branch <head> <base> <branch>``: fail unless release branch ``<branch>`` at ``<head>`` is
  the release commit the workflow would build on ``<base>``; run by ``ci.yml`` (REL-016).
- ``notes <version>``: print that version's changelog section (the GitHub Release notes).
- ``release-json <version> <digest>``: print the release's ``release.json`` asset.
- ``version``: print the version in ``pyproject.toml``.
- ``channel <version>``: print its channel (``stable`` or ``next``).
- ``channel-tags <version>``: print the image tags a release gets, one per line.
- ``previous <version>``: print the release to upgrade-test from (empty when there is none).
- ``version-code <version>``: print the Android app's version code for a release (REL-023).
- ``play [--always]``: say whether the checked out release uploads the Android app to Google Play;
  ``--always`` also when the app didn't change; run by ``android-play.yml`` (REL-023).
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tempfile
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from autodo.core.release import UNRELEASED, Version, parse_or_none, section_for, sections

FRAGMENTS = "changelog.d"
CHANGELOG = "CHANGELOG.md"
PYPROJECT = "pyproject.toml"
UV_LOCK = "uv.lock"
SPECS = "openspec/specs/"
README = "README.md"

TYPES = ("new", "better", "fixed", "heads-up", "internal")
HEADINGS = {"new": "New", "better": "Better", "fixed": "Fixed", "heads-up": "Heads-up"}
MAX_CHARS = 400
MAX_SENTENCES = 3

_FRONT = re.compile(r"\A---\n(?P<meta>.*?)\n---\n(?P<body>.*)\Z", re.DOTALL)
_SENTENCE_END = re.compile(r"[.!?](?=\s|$)")
_SCENARIO_ID = re.compile(r"\b[A-Z]{2,4}-\d{3}(?:\.[a-z])?\b")
_ISSUE_REF = re.compile(r"(?<![\w&])#\d+\b")


class ReleaseError(Exception):
    """A refusal, with the reason for the person running the tool."""


# ── fragments (REL-003) ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class Fragment:
    path: Path
    type: str
    body: str
    breaking: bool = False


def parse_fragment(path: Path) -> tuple[Fragment | None, list[str]]:
    """The fragment, or the rules it breaks, each naming the file."""
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    match = _FRONT.match(text)
    if not match:
        return None, [f"{path}: needs front matter with a type (---, type: new, ---)"]
    meta = dict(
        (key.strip(), value.strip())
        for line in match["meta"].splitlines()
        if ":" in line
        for key, value in [line.split(":", 1)]
    )
    kind = meta.get("type", "")
    body = " ".join(match["body"].split())
    problems: list[str] = []
    if kind not in TYPES:
        problems.append(f"{path}: type {kind!r} is not one of {', '.join(TYPES)}")
    breaking = meta.get("breaking")
    if breaking is not None and breaking != "true":
        problems.append(f"{path}: breaking {breaking!r} must be true, or left out")
    if breaking == "true" and kind != "heads-up":
        problems.append(f"{path}: only a heads-up can be breaking: the user must know what to do")
    if not body:
        problems.append(f"{path}: the text is empty")
    sentences = len(_SENTENCE_END.findall(body)) or (1 if body else 0)
    if sentences > MAX_SENTENCES:
        problems.append(f"{path}: {sentences} sentences; write at most {MAX_SENTENCES}")
    if len(body) > MAX_CHARS:
        problems.append(f"{path}: {len(body)} characters; write at most {MAX_CHARS}")
    if _SCENARIO_ID.search(body):
        problems.append(f"{path}: mentions a scenario ID; write for the user, not the spec")
    if _ISSUE_REF.search(body):
        problems.append(f"{path}: mentions an issue; write for the user, not the tracker")
    if "`" in body:
        problems.append(f"{path}: contains code; write plain text")
    return (Fragment(path, kind, body, breaking == "true") if not problems else None), problems


def fragment_paths(root: Path) -> list[Path]:
    folder = root / FRAGMENTS
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.md") if p.name != README)


def read_fragments(root: Path) -> tuple[list[Fragment], list[str]]:
    fragments: list[Fragment] = []
    problems: list[str] = []
    for path in fragment_paths(root):
        fragment, broken = parse_fragment(path)
        problems.extend(broken)
        if fragment:
            fragments.append(fragment)
    return fragments, problems


type Git = Callable[..., list[str]]


def _git_lines(root: Path) -> Git:
    def git(*args: str) -> list[str]:
        done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
        if done.returncode != 0:
            raise ReleaseError(f"git {' '.join(args)} failed: {done.stderr.strip()}")
        return done.stdout.splitlines()

    return git


def branch_changes(root: Path, git: Git | None = None) -> list[str]:
    """Files changed since the merge base with ``main``, uncommitted and untracked ones too."""
    git = git or _git_lines(root)
    base = None
    for ref in ("origin/main", "main"):
        try:
            base = git("merge-base", "HEAD", ref)[0]
            break
        except (ReleaseError, IndexError):
            continue
    if base is None:
        raise ReleaseError("can't find main to compare against (fetch the full history)")
    names = set(git("diff", "--name-only", base))
    names.update(git("ls-files", "--others", "--exclude-standard"))
    return sorted(names)


def check_changelog(root: Path, changed: Sequence[str]) -> list[str]:
    """The ``changelog`` gate: fragments are well formed, and a spec change brings one (REL-003)."""
    _, problems = read_fragments(root)
    touches_specs = any(name.startswith(SPECS) for name in changed)
    has_fragment = any(
        name.startswith(f"{FRAGMENTS}/") and name.endswith(".md") and not name.endswith(README)
        for name in changed
    )
    if touches_specs and not has_fragment:
        problems.append(
            f"this branch changes a living spec under {SPECS} but adds no changelog fragment: "
            f"add {FRAGMENTS}/<change-id>.md (see {FRAGMENTS}/{README})"
        )
    return problems


# ── versions and the changelog file (REL-004, REL-005.c) ────────────────────


def current_version(root: Path) -> Version | None:
    text = (root / PYPROJECT).read_text(encoding="utf-8")
    raw = tomllib.loads(text)["project"]["version"]
    return None if raw == UNRELEASED else Version.parse(raw)


def set_version(root: Path, version: Version) -> None:
    pyproject = root / PYPROJECT
    text = pyproject.read_text(encoding="utf-8")
    new, count = re.subn(r'(?m)^version = "[^"]*"$', f'version = "{version}"', text, count=1)
    if count != 1:
        raise ReleaseError(f"no version line in {PYPROJECT}")
    pyproject.write_text(new, encoding="utf-8")
    lock = root / UV_LOCK
    if lock.is_file():
        text = lock.read_text(encoding="utf-8")
        new = re.sub(
            r'(\[\[package\]\]\nname = "autodo"\nversion = )"[^"]*"', rf'\1"{version}"', text
        )
        lock.write_text(new, encoding="utf-8")


FIRST_STABLE = Version(1, 0, 0)


def last_stable(root: Path) -> Version | None:
    """The newest stable version in ``pyproject.toml`` or the ``CHANGELOG.md`` sections."""
    changelog = root / CHANGELOG
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    found = [s.version for s in sections(text)]
    current = current_version(root)
    if current is not None:
        found.append(current)
    return max((v for v in found if v.is_stable), default=None)


def derive_version(
    current: Version | None, stable: Version | None, fragments: Sequence[Fragment]
) -> Version:
    """The next version (REL-010): SemVer from the fragment types. Minor and patch versions are
    stable; a major version, 1.0.0 included, is a release candidate until it is promoted."""
    if stable is None:
        base = FIRST_STABLE
    elif any(f.breaking for f in fragments):
        base = Version(stable.major + 1, 0, 0)
    elif any(f.type == "new" for f in fragments):
        return Version(stable.major, stable.minor + 1, 0)
    else:
        return Version(stable.major, stable.minor, stable.patch + 1)
    rc_number = 1
    if current is not None and current.rc is not None and current.base == base:
        rc_number = current.rc + 1
    return Version(base.major, base.minor, base.patch, rc_number)


def next_version(root: Path) -> Version:
    """The version ``prepare`` derives for this checkout. Reads only; refuses broken fragments."""
    fragments, problems = read_fragments(root)
    if problems:
        raise ReleaseError("fix the changelog fragments first:\n" + "\n".join(problems))
    return derive_version(current_version(root), last_stable(root), fragments)


def promoted_version(root: Path) -> Version:
    """The stable version of the current release candidate (REL-011)."""
    current = current_version(root)
    if current is None or current.is_stable:
        raise ReleaseError(
            f"{current or UNRELEASED} is not a release candidate: nothing to promote"
        )
    return current.base


def render_section(version: Version, fragments: Sequence[Fragment], day: date) -> str:
    lines = [f"## {version} ({day.isoformat()})"]
    for kind, heading in HEADINGS.items():
        entries = [f for f in fragments if f.type == kind]
        if entries:
            lines += ["", f"### {heading}", *(f"- {f.body}" for f in entries)]
    return "\n".join(lines) + "\n"


def updated_changelog(text: str, version: Version, section: str) -> str:
    """The changelog with ``section`` on top; a stable version replaces its release candidates."""
    found = sections(text)
    first = re.search(r"(?m)^## ", text)
    intro = (text[: first.start()] if first else text).rstrip() + "\n\n"
    kept = [
        s.markdown()
        for s in found
        if not (version.is_stable and s.version.base == version and not s.version.is_stable)
    ]
    return intro + "\n".join([section, *kept]).rstrip() + "\n"


def release_notes(root: Path, version: Version) -> str:
    """The GitHub Release body: exactly this version's section, without its heading (REL-005.c)."""
    section = section_for((root / CHANGELOG).read_text(encoding="utf-8"), version)
    if section is None:
        raise ReleaseError(f"{CHANGELOG} has no section for {version}")
    return section.body.strip() + "\n"


def channel_tags(version: Version) -> list[str]:
    """A release's image tags: X.Y.Z, X.Y, X and stable; or X.Y.Z-rc.N and next."""
    if not version.is_stable:
        return [str(version), version.channel]
    return [
        str(version),
        f"{version.major}.{version.minor}",
        str(version.major),
        version.channel,
    ]


_FIRST_STABLE = Version(1, 0, 0)


def previous_release(version: Version, tags: Sequence[str]) -> Version | None:
    """The newest release from ``1.0.0`` on before ``version``, from the ``v<version>`` git tags.

    Release candidates before ``1.0.0`` have no upgrade path, so none is ever picked (REL-006).
    """
    released = [parse_or_none(tag.removeprefix("v")) for tag in tags if tag.startswith("v")]
    older = [v for v in released if v is not None and _FIRST_STABLE <= v < version]
    return max(older, default=None)


IMAGE = "ghcr.io/hongaar/autodo"
LAUNCHER = Path("launcher/autodo")
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def release_json(version: Version, digest: str, published: date, launcher: Path) -> str:
    """The ``release.json`` asset of a GitHub Release (REL-005.d), with the launcher's SHA-256."""
    if not _DIGEST.match(digest):
        raise ReleaseError(f"{digest!r} is not an image digest (sha256:<64 hex>)")
    try:
        launcher_sha256 = hashlib.sha256(launcher.read_bytes()).hexdigest()
    except FileNotFoundError as exc:
        raise ReleaseError(f"{launcher}: the launcher is missing") from exc
    body = {
        "version": str(version),
        "channel": version.channel,
        "image": IMAGE,
        "digest": digest,
        "launcher_sha256": launcher_sha256,
        "published": published.isoformat(),
    }
    return json.dumps(body, indent=2) + "\n"


# ── the Android app on Google Play (REL-023) ────────────────────────────────

ANDROID = "android/"


def version_code(version: Version) -> int:
    """The app's version code: it grows with every stable release, as Google Play asks."""
    if version.minor > 999 or version.patch > 999:
        raise ReleaseError(f"{version}: minor and patch must stay below 1000 for the version code")
    return version.major * 1_000_000 + version.minor * 1_000 + version.patch


@dataclass(frozen=True)
class PlayUpload:
    """Whether a release's app goes to Google Play, and why (not)."""

    upload: bool
    version: Version | None
    reason: str


def play_upload(root: Path, *, always: bool = False, git: Git | None = None) -> PlayUpload:
    """REL-023.a/b/c/e: only a stable release that changed the app since the one before it."""
    git = git or _git_lines(root)
    version = current_version(root)
    if version is None or not version.is_stable:
        return PlayUpload(False, version, "not a stable release")
    if f"v{version}" not in git("tag", "--points-at", "HEAD"):
        return PlayUpload(False, version, f"this commit did not release {version}")
    if always:
        return PlayUpload(True, version, "asked for by hand")
    stable = [t for t in git("tag", "--list", "v*") if "-rc." not in t]
    previous = previous_release(version, stable)
    if previous and not git("diff", "--name-only", f"v{previous}", "HEAD", "--", ANDROID):
        return PlayUpload(False, version, f"the app did not change since {previous}")
    return PlayUpload(True, version, f"the app changed since {previous}")


# ── prepare (REL-004) ───────────────────────────────────────────────────────

type Run = Callable[[Sequence[str]], str]


def _runner(root: Path) -> Run:
    def run(argv: Sequence[str]) -> str:
        done = subprocess.run(list(argv), cwd=root, capture_output=True, text=True, check=False)
        if done.returncode != 0:
            raise ReleaseError(f"{' '.join(argv)} failed: {(done.stderr or done.stdout).strip()}")
        return done.stdout

    return run


def _checked_fragments(root: Path, version: Version) -> tuple[list[Fragment], list[Fragment]]:
    """Every fragment and the user-visible ones, after the checks every release passes."""
    current = current_version(root)
    if current is not None and not current < version:
        raise ReleaseError(f"{version} is not newer than the current version {current}")
    fragments, problems = read_fragments(root)
    if problems:
        raise ReleaseError("fix the changelog fragments first:\n" + "\n".join(problems))
    visible = [f for f in fragments if f.type != "internal"]
    if version.is_stable and not visible:
        raise ReleaseError("nothing to tell: no user-visible fragment since the last release")
    return fragments, visible


def _write_release(
    root: Path,
    version: Version,
    fragments: Sequence[Fragment],
    visible: Sequence[Fragment],
    day: date,
) -> None:
    """The release commit's changes: the version, the changelog section, and for a stable version
    the fragments consumed (REL-004)."""
    set_version(root, version)
    changelog = root / CHANGELOG
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else "# Changelog\n"
    changelog.write_text(
        updated_changelog(text, version, render_section(version, visible, day)), encoding="utf-8"
    )
    if version.is_stable:
        for fragment in fragments:
            fragment.path.unlink()


def _stage_release(root: Path, version: Version, day: date, run: Run) -> None:
    fragments, visible = _checked_fragments(root, version)
    if not version.is_stable:
        # A candidate keeps every fragment, but tells only what is new since the last release;
        # a stable section collects them all, the candidates' included (REL-015).
        new = {f.path for f in unreleased_fragments(root, run)}
        visible = [f for f in visible if f.path in new]
    _write_release(root, version, fragments, visible, day)
    run(["git", "add", "-A"])


def _commit_release(root: Path, version: Version, day: date, run: Run) -> None:
    _stage_release(root, version, day, run)
    run(["git", "commit", "-q", "-m", f"chore(release): v{version}"])


def prepare(
    root: Path,
    target: str | None = None,
    *,
    promote: bool = False,
    day: date | None = None,
    run: Run | None = None,
) -> str:
    """Open the release pull request for ``target``, or for the version the fragments decide
    (REL-010), or for the stable version of the current candidate with ``promote`` (REL-011).
    Returns its URL. Changes nothing on refusal."""
    run = run or _runner(root)
    if target is not None and promote:
        raise ReleaseError("give a version or --promote, not both")
    if target is not None:
        version = Version.parse(target)
    else:
        version = promoted_version(root) if promote else next_version(root)
    if run(["git", "status", "--porcelain"]).strip():
        raise ReleaseError("the working tree has uncommitted changes")
    branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"]).strip()
    if branch != "main":
        raise ReleaseError(f"run this on main, not on {branch}")
    run(["git", "fetch", "origin", "main"])
    if (
        run(["git", "rev-parse", "HEAD"]).strip()
        != run(["git", "rev-parse", "origin/main"]).strip()
    ):
        raise ReleaseError("main is not up to date with origin/main: pull first")
    _checked_fragments(root, version)

    release_branch = f"release/v{version}"
    run(["git", "switch", "-c", release_branch])
    _commit_release(root, version, day or date.today(), run)
    run(["git", "push", "-u", "origin", release_branch])
    notes = release_notes(root, version)
    url = run(
        [
            "gh",
            "pr",
            "create",
            "--base",
            "main",
            "--head",
            release_branch,
            "--title",
            f"chore(release): v{version}",
            "--body",
            f"Release v{version} ({version.channel}). Merging this publishes it.\n\n{notes}",
        ]
    )
    return url.strip()


# ── the standing release pull request (REL-012 to REL-014) ──────────────────

NEXT_BRANCH = "release/next"
PROMOTE_BRANCH = "release/promote"
CI_WORKFLOW = "ci.yml"


@dataclass(frozen=True)
class Plan:
    """What to release: a version, or ``None`` with the reason there is nothing."""

    version: Version | None
    reason: str


def _last_version_commit(run: Run) -> str | None:
    """The newest commit that changed the version line in ``pyproject.toml``."""
    found = run(["git", "log", "-1", "--format=%H", "-G", "^version = ", "--", PYPROJECT]).strip()
    return found or None


def unreleased_fragments(root: Path, run: Run | None = None) -> list[Fragment]:
    """Fragments added or changed after the last version change (REL-012). Measured from that
    commit rather than a tag: the tag appears only at the end of the release run."""
    run = run or _runner(root)
    base = _last_version_commit(run)
    if base is None:
        paths = fragment_paths(root)
    else:
        names = run(
            ["git", "diff", "--name-only", "--diff-filter=AM", base, "HEAD", "--", FRAGMENTS]
        ).split()
        paths = sorted(root / n for n in names if n.endswith(".md") and not n.endswith(README))
    found: list[Fragment] = []
    for path in paths:
        fragment, _ = parse_fragment(path)
        if fragment is not None:
            found.append(fragment)
    return found


def plan_release(root: Path, *, promote: bool = False, run: Run | None = None) -> Plan:
    """The release the release pull request should hold (REL-012), or the promotion (REL-011)."""
    run = run or _runner(root)
    if promote:
        try:
            return Plan(promoted_version(root), "promote the current release candidate")
        except ReleaseError as exc:
            return Plan(None, str(exc))
    visible = [f for f in unreleased_fragments(root, run) if f.type != "internal"]
    if not visible:
        since = current_version(root) or "the start"
        return Plan(None, f"nothing user-visible to release since {since}")
    names = ", ".join(f.path.stem for f in visible)
    return Plan(next_version(root), f"unreleased: {names}")


def _open_pull(run: Run, repo: str, branch: str) -> int | None:
    owner = repo.split("/", 1)[0]
    found = json.loads(
        run(["gh", "api", f"repos/{repo}/pulls?state=open&head={owner}:{branch}"]) or "[]"
    )
    return int(found[0]["number"]) if found else None


def _pull_body(root: Path, version: Version, branch: str) -> str:
    kind = "promotes the current release candidate to" if branch == PROMOTE_BRANCH else "releases"
    return (
        f"Merging this {kind} **v{version}** ({version.channel}).\n\n"
        f"This pull request is rebuilt on every push to `main`: fix the wording in the fragments "
        f"under `{FRAGMENTS}/` on `main`, not on this branch.\n\n{release_notes(root, version)}"
    )


def sync_release_prs(
    root: Path,
    repo: str,
    *,
    day: date | None = None,
    run: Run | None = None,
) -> list[str]:
    """Rebuild ``release/next`` with what is unreleased (REL-012), and ``release/promote`` while
    ``HEAD`` is at a release candidate (REL-013), each as ``HEAD`` plus one release commit; open,
    update or close their pull requests; start CI on each branch pushed (REL-014). Returns what it
    did, one line each."""
    run = run or _runner(root)
    if run(["git", "status", "--porcelain"]).strip():
        raise ReleaseError("the working tree has uncommitted changes")
    start = run(["git", "rev-parse", "HEAD"]).strip()
    pulls = {branch: _open_pull(run, repo, branch) for branch in (NEXT_BRANCH, PROMOTE_BRANCH)}
    targets = [(NEXT_BRANCH, False), (PROMOTE_BRANCH, True)]
    done: list[str] = []
    for branch, promoting in targets:
        run(["git", "switch", "-q", "--detach", start])
        plan = plan_release(root, promote=promoting, run=run)
        number = pulls[branch]
        if plan.version is None:
            done.append(f"{branch}: {plan.reason}")
            if number is not None:
                close = ["-X", "PATCH", f"repos/{repo}/pulls/{number}", "-f", "state=closed"]
                run(["gh", "api", *close, "--jq", ".html_url"])
                done.append(f"{branch}: closed pull request {number}")
            continue
        version = plan.version
        _commit_release(root, version, day or date.today(), run)
        run(["git", "push", "--force", "origin", f"HEAD:refs/heads/{branch}"])
        title = f"chore(release): v{version}"
        body = _pull_body(root, version, branch)
        fields = ["-f", f"title={title}", "-f", f"body={body}"]
        if number is None:
            target = [f"repos/{repo}/pulls", "-f", f"head={branch}", "-f", "base=main"]
        else:
            target = ["-X", "PATCH", f"repos/{repo}/pulls/{number}"]
        url = run(["gh", "api", *target, *fields, "--jq", ".html_url"])
        dispatch = f"repos/{repo}/actions/workflows/{CI_WORKFLOW}/dispatches"
        run(["gh", "api", "-X", "POST", dispatch, "-f", f"ref={branch}"])
        done.append(f"{branch}: v{version} ({plan.reason}) {url.strip()}")
    run(["git", "switch", "-q", "--detach", start])
    return done


# ── a stale release branch fails CI (REL-016) ───────────────────────────────

_RELEASE_SUBJECT = re.compile(r"\Achore\(release\): v(?P<version>\S+)\Z")
_SECTION_DAY = re.compile(r"^## (?P<version>\S+) \((?P<day>\d{4}-\d{2}-\d{2})\)", re.MULTILINE)
REBUILD = "rebuild it: run the release-pr workflow"


def check_release_branch(
    root: Path, head: str, base: str, branch: str, run: Run | None = None
) -> list[str]:
    """Problems with release branch ``branch`` at ``head``, against base branch head ``base``: it
    must be one release commit on ``base`` whose tree is the one the release-PR workflow would
    build there (REL-016). GitHub's "Update branch" makes a stale branch up to date without
    rebuilding its release commit; this refuses that branch."""
    run = run or _runner(root)
    where = f"{branch} at {head[:12]}"
    parents = run(["git", "rev-list", "--parents", "-n", "1", head]).split()[1:]
    base_sha = run(["git", "rev-parse", f"{base}^{{commit}}"]).strip()
    if parents != [base_sha]:
        return [f"{where} is not one release commit on the base branch's head: {REBUILD}"]
    subject = run(["git", "log", "-1", "--format=%s", head]).strip()
    match = _RELEASE_SUBJECT.match(subject)
    claimed = parse_or_none(match["version"]) if match else None
    if claimed is None:
        return [f"{where}: '{subject}' is not a release commit 'chore(release): v<version>'"]
    days = {
        m["version"]: m["day"]
        for m in _SECTION_DAY.finditer(run(["git", "show", f"{head}:{CHANGELOG}"]))
    }
    if str(claimed) not in days:
        return [f"{where}: {CHANGELOG} has no dated section for {claimed}: {REBUILD}"]
    day = date.fromisoformat(days[str(claimed)])

    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "tree"
        run(["git", "worktree", "add", "-q", "--detach", str(tree), base_sha])
        try:
            at = _runner(tree)
            if branch == NEXT_BRANCH:
                plan = plan_release(tree, run=at)
            elif branch == PROMOTE_BRANCH:
                plan = plan_release(tree, promote=True, run=at)
            else:
                plan = Plan(claimed, "the version in the release commit")
            if plan.version is None:
                return [f"{where}: the base branch has nothing to release ({plan.reason})"]
            if plan.version != claimed:
                makes = plan.version
                return [f"{where} releases v{claimed}, but the base makes v{makes}: {REBUILD}"]
            try:
                _stage_release(tree, plan.version, day, at)
            except ReleaseError as exc:
                return [f"{where}: {exc}"]
            expected = at(["git", "write-tree"]).strip()
        finally:
            run(["git", "worktree", "remove", "--force", str(tree)])
    if expected != run(["git", "rev-parse", f"{head}^{{tree}}"]).strip():
        return [f"{where} differs from the release commit the workflow would build: {REBUILD}"]
    return []
