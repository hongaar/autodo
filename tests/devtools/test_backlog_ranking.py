"""The Backlog ranking (ADR 0016): parsing, rendering and dropping issues that left Backlog."""

from __future__ import annotations

from pathlib import Path

from tools.backlog_ranking import END, START, parse_body, prune, render_body

ROOT = Path(__file__).resolve().parents[2]


def test_parse_and_render_round_trip() -> None:
    body = f"Intro.\n\n{START}\n1. #5\n2. #3 (note)\n- #5 again\n{END}\n\nOutro."
    assert parse_body(body) == [5, 3]
    rendered = render_body(body, [3, 5])
    assert parse_body(rendered) == [3, 5]
    assert rendered.startswith("Intro.") and rendered.endswith("\n\nOutro.")
    assert render_body(rendered, [3, 5]) == rendered


def test_missing_markers() -> None:
    assert parse_body("Just text, #4.") == []
    assert parse_body(render_body("Just text.", [7])) == [7]


def test_prune_drops_issues_that_left_backlog_and_keeps_the_order() -> None:
    assert prune([9, 2, 7, 4], backlog={2, 4, 9, 11}) == [9, 2, 4]


def test_prune_does_not_add_new_backlog_issues() -> None:
    assert prune([], backlog={1, 2}) == []


def test_workflow_runs_the_ranking_job_on_the_ranking_issue() -> None:
    workflow = (ROOT / ".github/workflows/todo-queue.yml").read_text(encoding="utf-8")
    assert "python3 -m tools.backlog_ranking" in workflow
    assert "contains(github.event.issue.labels.*.name, 'backlog-ranking')" in workflow
    assert "issues: write" in workflow
