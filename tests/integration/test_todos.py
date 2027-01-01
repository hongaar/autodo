"""Todos: the service, the tool, a todo's view and corrections (tasks/todos).

TDO-001.a/b, TDO-002.a/b, TDO-003.a, TDO-004.a, TDO-005.a/b, TDO-018.a/b/c.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import pytest

from autodo.ports.scopes import Outcome
from autodo.ports.todos import TodoState
from autodo.todos import ActionRefused
from tests.fixtures.followups import at, episodes, events
from tests.fixtures.triage import Triaged, triaged

ROOF = "Quote for the new roof"


@dataclass
class TodoSite:
    t: Triaged


@pytest.fixture
def s(tmp_path: Path) -> Iterator[TodoSite]:
    with triaged(tmp_path) as t:
        yield TodoSite(t)


def _on(s: TodoSite, day: str) -> None:
    s.t.rig.claimed.clock.now = at(day)


def _from_mail(s: TodoSite) -> int:
    """A todo that ``mail.extract_actions`` found in the action mail ``Quote for the new roof``."""
    t = s.t
    t.add(tidy=False)
    t.decisions[ROOF] = ("action", 0.9, "asks for a signed quote")
    t.todos[ROOF] = ([("Sign and return the quote", "2027-02-15")], 0.9)
    t.deliver(ROOF, sender="Example Roofing <office@example.com>")
    t.sweep()
    (todo,) = t.instance.todos.following(t.mail(ROOF).item_id)
    return todo.item_id


# ── todos (TDO-001) ─────────────────────────────────────────────────────────
@pytest.mark.spec("TDO-001.a")
def test_a_user_adds_a_todo(s: TodoSite) -> None:
    todos = s.t.instance.todos
    item_id = todos.add("alex", s.t.household, "Renew the parking permit", "2027-03-01")
    found = todos.todo(item_id)
    assert (found.state, found.scope_id, found.source) == (TodoState.OPEN, s.t.household, "user")
    assert found.due is not None and found.due.isoformat() == "2027-03-01"
    (event,) = events(s.t.instance, "todo")
    assert event.actor == "user:alex" and event.facts["title"] == "Renew the parking permit"


@pytest.mark.spec("TDO-001.b")
def test_invalid_todos_are_refused(s: TodoSite) -> None:
    todos = s.t.instance.todos
    with pytest.raises(ActionRefused, match="title"):
        todos.add("alex", s.t.household, "  ", "")
    with pytest.raises(ActionRefused, match="due date"):
        todos.add("alex", s.t.household, "Paint the fence", "next week")
    assert todos.todos() == []


# ── changing todos (TDO-002) ────────────────────────────────────────────────
@pytest.mark.spec("TDO-002.a")
def test_open_todos_in_due_order(s: TodoSite) -> None:
    _on(s, "2027-02-10")
    todos = s.t.instance.todos
    todos.add("alex", s.t.household, "A", "2027-02-20")
    todos.add("alex", s.t.bv, "B", "2027-02-01")
    todos.add("alex", s.t.household, "C")
    done = todos.add("alex", s.t.household, "D", "2027-02-05")
    todos.set_state("alex", done, TodoState.DONE)
    listed = todos.listing()
    assert [(t.title, scope, overdue) for t, scope, overdue in listed.open] == [
        ("B", "Example BV", True),
        ("A", "Household", False),
        ("C", "Household", False),
    ]
    assert [t.title for t, _scope in listed.closed] == ["D"]
    only = todos.listing([s.t.household])
    assert [t.title for t, _scope, _overdue in only.open] == ["A", "C"]


@pytest.mark.spec("TDO-002.b")
def test_marking_done_and_reopening(s: TodoSite) -> None:
    todos = s.t.instance.todos
    item_id = todos.add("alex", s.t.household, "A", "2027-02-20")
    todos.set_state("alex", item_id, TodoState.DONE)
    assert todos.todo(item_id).state is TodoState.DONE
    todos.set_state("alex", item_id, TodoState.OPEN)
    assert todos.todo(item_id).state is TodoState.OPEN
    found = [e.code for e in events(s.t.instance, "todo") if e.actor == "user:alex"]
    assert "todo.done" in found and "todo.open" in found


# ── the tool (TDO-003) ──────────────────────────────────────────────────────
@pytest.mark.spec("TDO-003.a")
def test_create_and_undo(s: TodoSite) -> None:
    t = s.t
    t.add(tidy=False)
    t.deliver("Plumber")
    t.sweep()
    mail_id = t.mail("Plumber").item_id
    assistant = t.instance.assistant
    tool = assistant.tool("todo.create")
    assert (str(tool.effect), str(tool.default_level)) == ("internal", "act_with_undo")
    done = assistant.request(
        "todo.create",
        t.household,
        {"title": "Pay the plumber", "due": "2027-02-15", "follows_up": mail_id},
        "the plumber sent a bill",
    )
    assert done.state == "applied" and done.action_id is not None
    (todo,) = t.instance.todos.following(mail_id)
    assert (todo.title, todo.state, todo.scope_id) == (
        "Pay the plumber",
        TodoState.OPEN,
        t.household,
    )
    assert t.instance.todos.followed_items(todo.item_id) == [mail_id]
    assistant.undo("alex", done.action_id)
    assert t.instance.todos.following(mail_id) == []
    assert "Pay the plumber" not in [t.title for t, _s, _o in t.instance.todos.listing().open]


# ── the due date stays out of the title (TDO-018) ───────────────────────────
def _asked(s: TodoSite, title: str) -> tuple[str, str | None]:
    """The title of a todo the assistant asks for, due 2027-01-11, and the action log's name."""
    assistant = s.t.instance.assistant
    inputs = {"title": title, "due": "2027-01-11"}
    done = assistant.request("todo.create", s.t.household, inputs, "the bank asks for it")
    assert done.state == "applied" and done.result is not None and done.action_id is not None
    todo = s.t.instance.todos.todo(int(done.result["todo_id"]))
    assert str(todo.due) == "2027-01-11"
    return todo.title, assistant.describe(assistant.action(done.action_id)).get("title")


@pytest.mark.spec("TDO-018.a")
def test_the_due_date_is_dropped_from_the_title(s: TodoSite) -> None:
    en, nl = "Renew the bank connection", "Vernieuw de bankkoppeling"
    assert _asked(s, f"{en} before January 11, 2027") == (en, en)
    assert _asked(s, f"{nl} voor 11-01-2027") == (nl, nl)


@pytest.mark.spec("TDO-018.b")
def test_another_date_stays_in_the_title(s: TodoSite) -> None:
    for title in ("Prepare the meeting on 14 January", "Pay the invoice of 11 January"):
        assert _asked(s, title) == (title, title)


@pytest.mark.spec("TDO-018.c")
def test_a_users_own_title_stays(s: TodoSite) -> None:
    title = "Call the bank before 11 January"
    item_id = s.t.instance.todos.add("alex", s.t.household, title, "2027-01-11")
    assert s.t.instance.todos.todo(item_id).title == title


# ── a todo's view (TDO-004) ─────────────────────────────────────────────────
@pytest.mark.spec("TDO-004.a")
def test_the_mail_is_shown_inline(s: TodoSite) -> None:
    item_id = _from_mail(s)
    mail_id = s.t.mail(ROOF).item_id
    (followed,) = s.t.instance.todos.view(item_id).followed
    assert followed.item.id == mail_id and followed.item.title == ROOF
    assert followed.sender is not None and "office@example.com" in followed.sender
    assert followed.sent == "2026-12-01"


# ── corrections (TDO-005) ───────────────────────────────────────────────────
@pytest.mark.spec("TDO-005.a")
def test_dismissing_an_assistants_todo(s: TodoSite) -> None:
    item_id = _from_mail(s)
    todo = s.t.instance.todos.todo(item_id)
    assert todo.source == "mail.extract_actions" and todo.call_id is not None
    s.t.instance.todos.set_state("alex", item_id, TodoState.DISMISSED)
    assert s.t.instance.todos.todo(item_id).state is TodoState.DISMISSED
    found = [e for e in episodes(s.t.instance, todo.scope_id) if e.item_id == item_id]
    assert [(e.outcome, "Sign and return the quote" in e.what) for e in found] == [
        (Outcome.REJECTED, True)
    ]


@pytest.mark.spec("TDO-005.b")
def test_editing_an_assistants_todo(s: TodoSite) -> None:
    item_id = _from_mail(s)
    todo = s.t.instance.todos.todo(item_id)
    assert todo.due is not None and todo.due.isoformat() == "2027-02-15"
    s.t.instance.todos.edit("alex", item_id, todo.title, "2027-02-28", "")
    found = [e for e in episodes(s.t.instance, todo.scope_id) if e.item_id == item_id]
    assert [e.outcome for e in found] == [Outcome.CORRECTED]
    assert todo.call_id is not None


# ── lead time (TDO-006) ─────────────────────────────────────────────────────
@pytest.mark.spec("TDO-006.a")
def test_a_todo_with_a_lead_time(s: TodoSite) -> None:
    todos = s.t.instance.todos
    item_id = todos.add("alex", s.t.household, "File the tax return", "2027-05-01", lead="30")
    assert todos.todo(item_id).lead_days == 30
    comes_up = todos.view(item_id).comes_up
    assert comes_up is not None and comes_up.isoformat() == "2027-04-01"


@pytest.mark.spec("TDO-006.b")
def test_invalid_lead_times_are_refused(s: TodoSite) -> None:
    todos = s.t.instance.todos
    before = len(todos.todos())
    with pytest.raises(ActionRefused, match="lead time"):
        todos.add("alex", s.t.household, "Too early", "2027-05-01", lead=400)
    with pytest.raises(ActionRefused, match="lead time"):
        todos.add("alex", s.t.household, "No date", "", lead=3)
    item_id = todos.add("alex", s.t.household, "Fine", "2027-05-01")
    with pytest.raises(ActionRefused, match="lead time"):
        todos.edit("alex", item_id, "Fine", "2027-05-01", lead="400")
    assert len(todos.todos()) == before + 1
    assert todos.todo(item_id).lead_days == 7


# ── repeating todos (TDO-007, TDO-008) ──────────────────────────────────────
def _rent(s: TodoSite) -> int:
    return s.t.instance.todos.add(
        "alex", s.t.household, "Pay the rent", "2027-01-31", repeat="month", every=1
    )


def _open(s: TodoSite, title: str) -> list[tuple[str, str]]:
    return [
        (t.title, t.due.isoformat() if t.due else "")
        for t in s.t.instance.todos.todos([s.t.household])
        if t.state is TodoState.OPEN and t.title == title
    ]


@pytest.mark.spec("TDO-007.a")
def test_marking_done_creates_the_next_one(s: TodoSite) -> None:
    first = _rent(s)
    s.t.instance.todos.set_state("alex", first, TodoState.DONE)
    assert _open(s, "Pay the rent") == [("Pay the rent", "2027-02-28")]
    (following,) = [t for t in s.t.instance.todos.todos() if t.state is TodoState.OPEN and t.repeat]
    assert following.repeat is not None
    assert (following.repeat.unit.value, following.repeat.every) == ("month", 1)
    assert following.scope_id == s.t.household
    assert any(
        e.facts.get("title") == "Pay the rent" and e.facts.get("due") == "2027-02-28"
        for e in events(s.t.instance, "todo")
    )


@pytest.mark.spec("TDO-007.b")
def test_the_day_of_the_month_is_kept(s: TodoSite) -> None:
    todos = s.t.instance.todos
    todos.set_state("alex", _rent(s), TodoState.DONE)
    (second,) = [t for t in todos.todos() if t.state is TodoState.OPEN]
    todos.set_state("alex", second.item_id, TodoState.DONE)
    assert _open(s, "Pay the rent") == [("Pay the rent", "2027-03-31")]


@pytest.mark.spec("TDO-008.a")
def test_dismissing_ends_the_series(s: TodoSite) -> None:
    todos = s.t.instance.todos
    plants = todos.add(
        "alex", s.t.household, "Water the plants", "2027-02-01", repeat="week", every=1
    )
    todos.set_state("alex", plants, TodoState.DISMISSED)
    assert _open(s, "Water the plants") == []


@pytest.mark.spec("TDO-008.b")
def test_reopening_takes_back_the_next_one(s: TodoSite) -> None:
    todos = s.t.instance.todos
    first = _rent(s)
    todos.set_state("alex", first, TodoState.DONE)
    assert _open(s, "Pay the rent") == [("Pay the rent", "2027-02-28")]
    todos.set_state("alex", first, TodoState.OPEN)
    assert todos.todo(first).state is TodoState.OPEN
    assert _open(s, "Pay the rent") == [("Pay the rent", "2027-01-31")]
    assert [
        t for t in todos.todos() if t.due is not None and t.due.isoformat() == "2027-02-28"
    ] == []


def test_an_edited_next_todo_is_kept(s: TodoSite) -> None:
    """Only an untouched next todo is taken back (TDO-008)."""
    todos = s.t.instance.todos
    first = _rent(s)
    todos.set_state("alex", first, TodoState.DONE)
    (second,) = [t for t in todos.todos() if t.state is TodoState.OPEN]
    clock = s.t.rig.claimed.clock
    clock.now = clock.now + timedelta(minutes=5)
    todos.edit(
        "alex",
        second.item_id,
        "Pay the rent",
        "2027-02-28",
        "Ask about the new rate",
        7,
        "month",
        1,
    )
    todos.set_state("alex", first, TodoState.OPEN)
    assert len(_open(s, "Pay the rent")) == 2
