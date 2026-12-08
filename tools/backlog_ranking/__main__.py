"""Drop issues that left Backlog from the Backlog ranking: `python3 -m tools.backlog_ranking`.

Runs in `.github/workflows/todo-queue.yml`. Needs only REST and `issues: write`, so it works with
`github.token`; with the TODO_QUEUE_TOKEN secret it also keeps the ranking issue pinned. `--dry-run`
prints the result only.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from typing import Any

from tools.backlog_ranking import parse_body, prune, render_body

PIN = "mutation($i: ID!) { pinIssue(input: {issueId: $i}) { clientMutationId } }"


def gh(*args: str, body: dict[str, Any] | None = None) -> Any:
    argv = ["gh", "api", *args]
    if body is not None:
        argv += ["--input", "-"]
    done = subprocess.run(
        argv,
        input=json.dumps(body) if body is not None else None,
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        raise SystemExit(f"gh api {' '.join(args)} failed: {done.stderr.strip()}")
    return json.loads(done.stdout) if done.stdout.strip() else None


def open_backlog(repo: str) -> set[int]:
    """Open issues (not PRs) whose status is Backlog."""
    found: set[int] = set()
    page = 1
    while True:
        batch: list[dict[str, Any]] = gh(f"repos/{repo}/issues?state=open&per_page=100&page={page}")
        for item in batch:
            status: dict[str, Any] = item.get("status") or {}
            if not item.get("pull_request") and status.get("name") == "Backlog":
                found.add(int(item["number"]))
        if len(batch) < 100:
            return found
        page += 1


def issue_with_label(repo: str, label: str) -> int:
    """The one open issue labelled `label`: it is found by label, not by a fixed number."""
    found: list[dict[str, Any]] = gh(f"repos/{repo}/issues?state=open&labels={label}&per_page=2")
    issues = [item for item in found if not item.get("pull_request")]
    if len(issues) != 1:
        raise SystemExit(f"expected one open issue labelled {label}, found {len(issues)}")
    return int(issues[0]["number"])


def main() -> int:
    parser = argparse.ArgumentParser(prog="python3 -m tools.backlog_ranking")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "hongaar/autodo"))
    parser.add_argument(
        "--ranking-issue",
        type=int,
        default=int(os.environ["RANKING_ISSUE"]) if os.environ.get("RANKING_ISSUE") else None,
        help="the ranking issue; default: the open issue labelled backlog-ranking",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.ranking_issue is None:
        args.ranking_issue = issue_with_label(args.repo, "backlog-ranking")

    issue = gh(f"repos/{args.repo}/issues/{args.ranking_issue}")
    body = issue.get("body") or ""
    ranking = parse_body(body)
    kept = prune(ranking, open_backlog(args.repo))
    print(f"ranking {ranking}")
    print(f"→ dropped {[n for n in ranking if n not in kept]}")
    if args.dry_run:
        return 0

    new_body = render_body(body, kept)
    if new_body != body:
        gh("-X", "PATCH", f"repos/{args.repo}/issues/{args.ranking_issue}", body={"body": new_body})
    try:  # keep the ranking pinned; github.token may not be allowed to, which is fine
        gh("graphql", body={"query": PIN, "variables": {"i": issue["node_id"]}})
    except SystemExit as error:
        print(f"pinning skipped: {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
