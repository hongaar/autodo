"""``uv run python -m tools.release <command>``: see ``tools.release``."""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import date
from pathlib import Path

from autodo.core.release import InvalidVersionError, Version
from tools.release import (
    LAUNCHER,
    ReleaseError,
    branch_changes,
    channel_tags,
    check_changelog,
    check_release_branch,
    current_version,
    next_version,
    plan_release,
    play_upload,
    prepare,
    previous_release,
    release_json,
    release_notes,
    sync_release_prs,
    version_code,
)

ROOT = Path(__file__).resolve().parents[2]
USAGE = (
    "usage: python -m tools.release check-changelog | prepare [--promote | <version>] | next"
    " | plan [--promote] | sync-prs | check-branch <head> <base> <branch>"
    " | notes <version>"
    " | release-json <version> <digest> | version | channel <version>"
    " | channel-tags <version> | previous <version>"
    " | version-code <version> | play [--always]"
)


def main(argv: list[str], root: Path = ROOT) -> int:
    command, *rest = argv or [""]
    promote = "--promote" in rest
    plain = [arg for arg in rest if arg != "--promote"]
    try:
        if command == "check-changelog" and not rest:
            problems = check_changelog(root, branch_changes(root))
            for problem in problems:
                print(problem, file=sys.stderr)
            return 1 if problems else 0
        if command == "prepare" and len(plain) <= 1:
            print(prepare(root, plain[0] if plain else None, promote=promote))
            return 0
        if command == "plan" and not plain:
            plan = plan_release(root, promote=promote)
            print(f"release={'true' if plan.version else 'false'}")
            print(f"version={plan.version or ''}")
            print(f"reason={plan.reason}")
            return 0
        if command == "sync-prs" and not rest:
            repo = os.environ.get("GITHUB_REPOSITORY", "")
            if "/" not in repo:
                raise ReleaseError("set GITHUB_REPOSITORY to owner/name")
            for line in sync_release_prs(root, repo):
                print(line)
            return 0
        if command == "check-branch" and len(rest) == 3:
            problems = check_release_branch(root, rest[0], rest[1], rest[2])
            for problem in problems:
                print(problem, file=sys.stderr)
            return 1 if problems else 0
        if command == "next" and not rest:
            print(next_version(root))
            return 0
        if command == "notes" and len(rest) == 1:
            print(release_notes(root, Version.parse(rest[0])), end="")
            return 0
        if command == "release-json" and len(rest) == 2:
            print(
                release_json(Version.parse(rest[0]), rest[1], date.today(), root / LAUNCHER), end=""
            )
            return 0
        if command == "channel" and len(rest) == 1:
            print(Version.parse(rest[0]).channel)
            return 0
        if command == "channel-tags" and len(rest) == 1:
            print("\n".join(channel_tags(Version.parse(rest[0]))))
            return 0
        if command == "previous" and len(rest) == 1:
            tags = subprocess.run(
                ["git", "tag", "--list", "v*"], cwd=root, capture_output=True, text=True, check=True
            ).stdout.split()
            print(previous_release(Version.parse(rest[0]), tags) or "")
            return 0
        if command == "version-code" and len(rest) == 1:
            print(version_code(Version.parse(rest[0])))
            return 0
        if command == "play" and rest in ([], ["--always"]):
            play = play_upload(root, always=bool(rest))
            print(f"upload={'true' if play.upload else 'false'}")
            print(f"version={play.version or ''}")
            print(f"reason={play.reason}")
            return 0
        if command == "version" and not rest:
            print(current_version(root) or "0.0.0")
            return 0
    except (ReleaseError, InvalidVersionError) as exc:
        print(f"release: {exc}", file=sys.stderr)
        return 1
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
