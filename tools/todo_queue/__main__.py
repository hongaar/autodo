"""Sync the Todo queue issue with the board's Todo column: `python3 -m tools.todo_queue`.

Runs in `.github/workflows/todo-queue.yml` with GH_TOKEN set to the TODO_QUEUE_TOKEN secret (a
classic personal access token with the `public_repo` and `project` scopes; see ADR 0016). `--dry-
run` prints the plan only.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from typing import Any

from tools.todo_queue import parse_body, plan, render_body

ITEMS_QUERY = """
query($login: String!, $number: Int!, $cursor: String) {
  user(login: $login) {
    projectV2(number: $number) {
      id
      items(first: 100, after: $cursor, orderBy: {field: POSITION, direction: ASC}) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
          content { ... on Issue { id number repository { nameWithOwner } } }
        }
      }
    }
  }
}
"""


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


def graphql(query: str, **variables: Any) -> Any:
    result = gh("graphql", body={"query": query, "variables": variables})
    if result.get("errors"):
        raise SystemExit(f"GraphQL error: {result['errors']}")
    return result["data"]


def board_items(login: str, number: int, repo: str) -> tuple[str, list[tuple[int, str, str, str]]]:
    """Return the project id and, in board order, (number, node id, item id, status) per issue."""
    items: list[tuple[int, str, str, str]] = []
    cursor = None
    while True:
        project = graphql(ITEMS_QUERY, login=login, number=number, cursor=cursor)["user"][
            "projectV2"
        ]
        nodes: list[dict[str, Any]] = project["items"]["nodes"]
        for node in nodes:
            content: dict[str, Any] = node.get("content") or {}
            repository: dict[str, Any] = content.get("repository") or {}
            if repository.get("nameWithOwner") == repo:
                value: dict[str, Any] = node.get("fieldValueByName") or {}
                status = str(value.get("name", ""))
                items.append((int(content["number"]), str(content["id"]), str(node["id"]), status))
        page = project["items"]["pageInfo"]
        if not page["hasNextPage"]:
            return project["id"], items
        cursor = page["endCursor"]


def issue_with_label(repo: str, label: str) -> int:
    """The one open issue labelled `label`: it is found by label, not by a fixed number."""
    found: list[dict[str, Any]] = gh(f"repos/{repo}/issues?state=open&labels={label}&per_page=2")
    issues = [item for item in found if not item.get("pull_request")]
    if len(issues) != 1:
        raise SystemExit(f"expected one open issue labelled {label}, found {len(issues)}")
    return int(issues[0]["number"])


def main() -> int:
    parser = argparse.ArgumentParser(prog="python3 -m tools.todo_queue")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "hongaar/autodo"))
    parser.add_argument(
        "--queue-issue",
        type=int,
        default=int(os.environ["QUEUE_ISSUE"]) if os.environ.get("QUEUE_ISSUE") else None,
        help="the queue issue; default: the open issue labelled todo-queue",
    )
    parser.add_argument("--project-owner", default=os.environ.get("PROJECT_OWNER", "hongaar"))
    parser.add_argument(
        "--project-number", type=int, default=int(os.environ.get("PROJECT_NUMBER", "12"))
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    repo = args.repo
    if args.queue_issue is None:
        args.queue_issue = issue_with_label(repo, "todo-queue")

    issue = gh(f"repos/{repo}/issues/{args.queue_issue}")
    queue, last = parse_body(issue.get("body") or "")
    project_id, items = board_items(args.project_owner, args.project_number, repo)
    by_number = {n: (node_id, item_id) for n, node_id, item_id, _ in items}
    board = [n for n, _, _, status in items if status == "Todo" and n != args.queue_issue]

    # Issue status and state from REST, for every issue either side mentions.
    todo: set[int] = set()
    open_issues: set[int] = set()
    for n in sorted(set(queue) | set(board) | set(last or [])):
        data: dict[str, Any] = gh(f"repos/{repo}/issues/{n}")
        if data.get("pull_request"):
            continue
        if data["state"] == "open":
            open_issues.add(n)
        status: dict[str, Any] = data.get("status") or {}
        if status.get("name") == "Todo":
            todo.add(n)

    result = plan(queue, board, last, todo, open_issues)
    print(f"queue {queue} · board {board} · last {last}")
    print(f"→ order {result.order} · Todo {result.set_todo} · Backlog {result.set_backlog}")
    if args.dry_run:
        return 0

    for n in result.set_todo:
        gh("-X", "PATCH", f"repos/{repo}/issues/{n}", "-f", "status=Todo")
    for n in result.set_backlog:
        gh("-X", "PATCH", f"repos/{repo}/issues/{n}", "-f", "status=Backlog")

    # Board: add missing issues, then put the Todo column in queue order if it isn't already.
    for n in result.order:
        if n not in by_number:
            node_id = gh(f"repos/{repo}/issues/{n}")["node_id"]
            added = graphql(
                "mutation($p: ID!, $c: ID!) {"
                " addProjectV2ItemById(input: {projectId: $p, contentId: $c})"
                " { item { id } } }",
                p=project_id,
                c=node_id,
            )
            by_number[n] = (node_id, added["addProjectV2ItemById"]["item"]["id"])
    if [n for n in board if n in result.order] != result.order:
        previous = None
        for n in result.order:
            graphql(
                "mutation($p: ID!, $i: ID!, $a: ID) { updateProjectV2ItemPosition("
                "input: {projectId: $p, itemId: $i, afterId: $a}) { clientMutationId } }",
                p=project_id,
                i=by_number[n][1],
                a=previous,
            )
            previous = by_number[n][1]

    new_body = render_body(issue.get("body") or "", result.order)
    if new_body != issue.get("body"):
        gh("-X", "PATCH", f"repos/{repo}/issues/{args.queue_issue}", body={"body": new_body})
    try:  # keep the queue issue pinned; an already pinned issue may report an error, which is fine
        graphql(
            "mutation($i: ID!) { pinIssue(input: {issueId: $i}) { clientMutationId } }",
            i=issue["node_id"],
        )
    except SystemExit as error:
        print(f"pinning skipped: {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
