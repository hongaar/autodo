"""The Todo queue sync (ADR 0016, "Picking work"): the merge rules, without GitHub."""

from __future__ import annotations

from pathlib import Path

from tools.todo_queue import END, START, parse_body, plan, render_body

ROOT = Path(__file__).resolve().parents[2]
OPEN = range(1, 100)


def test_parse_and_render_round_trip() -> None:
    body = f"Intro text.\n\n{START}\n1. #5\n2. #3 (note)\n- #5 again\n{END}\n\nOutro."
    assert parse_body(body) == ([5, 3], None)
    rendered = render_body(body, [3, 5])
    assert parse_body(rendered) == ([3, 5], [3, 5])
    assert rendered.startswith("Intro text.") and "Outro." in rendered
    assert render_body(rendered, [3, 5]) == rendered


def test_render_adds_markers_when_missing() -> None:
    assert parse_body(render_body("Just text.", [7])) == ([7], [7])


def test_first_sync_keeps_the_list_order() -> None:
    result = plan([3, 1, 2], [1, 2, 3], None, {1, 2, 3}, OPEN)
    assert result.order == [3, 1, 2]


def test_reordered_board_wins_when_the_list_did_not_change() -> None:
    result = plan([1, 2, 3], [3, 1, 2], [1, 2, 3], {1, 2, 3}, OPEN)
    assert result.order == [3, 1, 2]


def test_reordered_list_wins_when_the_board_did_not_change() -> None:
    result = plan([2, 1, 3], [1, 2, 3], [1, 2, 3], {1, 2, 3}, OPEN)
    assert result.order == [2, 1, 3]


def test_list_wins_when_both_changed() -> None:
    result = plan([2, 1, 3], [3, 1, 2], [1, 2, 3], {1, 2, 3}, OPEN)
    assert result.order == [2, 1, 3]


def test_issue_added_to_the_list_is_set_to_todo() -> None:
    result = plan([1, 9, 2], [1, 2], [1, 2], {1, 2}, OPEN)
    assert result.order == [1, 9, 2]
    assert result.set_todo == [9]


def test_issue_removed_from_the_list_goes_back_to_backlog() -> None:
    result = plan([1, 3], [1, 2, 3], [1, 2, 3], {1, 2, 3}, OPEN)
    assert result.order == [1, 3]
    assert result.set_backlog == [2]


def test_new_todo_on_the_board_joins_at_its_board_position() -> None:
    result = plan([1, 2], [1, 7, 2], [1, 2], {1, 2, 7}, OPEN)
    assert result.order == [1, 7, 2]
    assert result.set_todo == [] and result.set_backlog == []


def test_issue_that_left_todo_drops_off() -> None:
    result = plan([1, 2, 3], [1, 3], [1, 2, 3], {1, 3}, OPEN)
    assert result.order == [1, 3]
    assert result.set_todo == []


def test_closed_issue_drops_off() -> None:
    result = plan([1, 2], [1, 2], [1, 2], {1, 2}, {1})
    assert result.order == [1]


def test_workflow_runs_the_sync_with_the_project_token() -> None:
    workflow = (ROOT / ".github/workflows/todo-queue.yml").read_text(encoding="utf-8")
    assert "secrets.TODO_QUEUE_TOKEN" in workflow
    assert "python3 -m tools.todo_queue" in workflow
