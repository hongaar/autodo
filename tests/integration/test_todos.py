"""Todos: the service, the tool, the pages and corrections (tasks/todos).

TDO-001.a/b, TDO-002.a/b, TDO-003.a, TDO-004.a, TDO-005.a/b, BRF-004.b.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.ports.scopes import Outcome
from autodo.ports.todos import TodoState
from autodo.todos import ActionRefused
from tests.fixtures.followups import at, episodes, events, feedback
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]

ROOF = "Quote for the new roof"


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


@dataclass
class TodoSite:
    t: Triaged
    site: Site
    client: TestClient


@pytest.fixture
def s(tmp_path: Path) -> Iterator[TodoSite]:
    with triaged(tmp_path) as t:
        site = _site(t.instance, t.rig.claimed.clock)
        yield TodoSite(t, site, site.logged_in())


def _on(s: TodoSite, day: str) -> None:
    """Move the clock to ``day`` and log in again, since the old session has expired."""
    s.site.clock.now = at(day)
    s.client = s.site.logged_in()


def _text(page: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


def _open_titles(page: str) -> list[str]:
    found = re.search(r'data-todos="open".*?</ul>', page, re.S)
    return re.findall(r"data-todo-title>([^<]*)<", found.group(0)) if found else []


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
    assert event.actor == "user:alex" and "Renew the parking permit" in event.summary


@pytest.mark.spec("TDO-001.b")
def test_invalid_todos_are_refused(s: TodoSite) -> None:
    todos = s.t.instance.todos
    with pytest.raises(ActionRefused, match="title"):
        todos.add("alex", s.t.household, "  ", "")
    with pytest.raises(ActionRefused, match="due date"):
        todos.add("alex", s.t.household, "Paint the fence", "next week")
    page = post(s.client, "/todos", scope_id=str(s.t.household), title="X", due="next week")
    assert page.status_code == 400 and "due date" in _text(page.text)
    assert todos.todos() == []


# ── the todos page (TDO-002) ────────────────────────────────────────────────
@pytest.mark.spec("TDO-002.a")
def test_open_todos_in_due_order(s: TodoSite) -> None:
    _on(s, "2027-02-10")
    todos = s.t.instance.todos
    todos.add("alex", s.t.household, "A", "2027-02-20")
    todos.add("alex", s.t.bv, "B", "2027-02-01")
    todos.add("alex", s.t.household, "C")
    done = todos.add("alex", s.t.household, "D", "2027-02-05")
    todos.set_state("alex", done, TodoState.DONE)
    page = s.client.get("/todos").text
    assert _open_titles(page) == ["B", "A", "C"]
    assert re.search(r'data-overdue="true">\s*<div class="row-main">\s*<a[^>]*>B<', page)
    assert re.findall(r'data-overdue="true"', page) == ['data-overdue="true"']
    closed = re.search(r'data-todos="closed".*?</details>', page, re.S)
    assert closed is not None and ">D<" in closed.group(0)
    assert "Example BV" in _text(page)
    only = s.client.get(f"/todos?scope={s.t.household}").text
    assert _open_titles(only) == ["A", "C"]


@pytest.mark.spec("TDO-002.b")
def test_marking_done_and_reopening(s: TodoSite) -> None:
    item_id = s.t.instance.todos.add("alex", s.t.household, "A", "2027-02-20")
    assert post(s.client, f"/todos/{item_id}/state", to="done").status_code == 200
    assert s.t.instance.todos.todo(item_id).state is TodoState.DONE
    page = post(s.client, f"/todos/{item_id}/state", to="open")
    assert page.status_code == 200 and 'data-state="open"' in page.text
    assert s.t.instance.todos.todo(item_id).state is TodoState.OPEN
    found = [e.summary for e in events(s.t.instance, "todo") if e.actor == "user:alex"]
    assert any("marked done" in e for e in found) and any("reopened" in e for e in found)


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
    assert "Pay the plumber" not in s.client.get("/todos").text


# ── a todo's page (TDO-004) ─────────────────────────────────────────────────
@pytest.mark.spec("TDO-004.a")
def test_the_mail_is_shown_inline(s: TodoSite) -> None:
    item_id = _from_mail(s)
    page = s.client.get(f"/todos/{item_id}").text
    mail_id = s.t.mail(ROOF).item_id
    followed = re.search(r"data-followed=.*?</section>", page, re.S)
    assert followed is not None
    text = _text(followed.group(0))
    assert ROOF in text and "office@example.com" in text and "2026-12-01" in text
    assert f'href="/mail/{mail_id}"' in followed.group(0)
    assert "Find todos in mail" in _text(page)
    assert f'href="/todos/{item_id}"' in s.client.get(f"/mail/{mail_id}").text


# ── corrections (TDO-005) ───────────────────────────────────────────────────
@pytest.mark.spec("TDO-005.a")
def test_dismissing_an_assistants_todo(s: TodoSite) -> None:
    item_id = _from_mail(s)
    todo = s.t.instance.todos.todo(item_id)
    assert todo.source == "mail.extract_actions" and todo.call_id is not None
    assert post(s.client, f"/todos/{item_id}/state", to="dismiss").status_code == 200
    assert s.t.instance.todos.todo(item_id).state is TodoState.DISMISSED
    found = [e for e in episodes(s.t.instance, todo.scope_id) if e.item_id == item_id]
    assert [(e.outcome, "Sign and return the quote" in e.what) for e in found] == [
        (Outcome.REJECTED, True)
    ]
    assert feedback(s.t.instance, todo.call_id) == [("alex", "disagree")]


@pytest.mark.spec("TDO-005.b")
def test_editing_an_assistants_todo(s: TodoSite) -> None:
    item_id = _from_mail(s)
    todo = s.t.instance.todos.todo(item_id)
    assert todo.due is not None and todo.due.isoformat() == "2027-02-15"
    page = post(s.client, f"/todos/{item_id}", title=todo.title, due="2027-02-28", notes="")
    assert page.status_code == 200
    found = [e for e in episodes(s.t.instance, todo.scope_id) if e.item_id == item_id]
    assert [e.outcome for e in found] == [Outcome.CORRECTED]
    assert todo.call_id is not None
    assert feedback(s.t.instance, todo.call_id) == [("alex", "disagree")]
    cases = s.t.rig.llm.personal_cases()
    assert [(c.workload, c.expect) for c in cases] == [
        (
            "mail.extract_actions",
            {"todos": [{"title": "Sign and return the quote", "due": "2027-02-28"}]},
        )
    ]


# ── the briefing (BRF-004) ──────────────────────────────────────────────────
@pytest.mark.spec("BRF-004.b")
def test_todos_that_are_due(s: TodoSite) -> None:
    _on(s, "2027-02-10")
    todos = s.t.instance.todos
    todos.add("alex", s.t.household, "Pay the plumber", "2027-02-08")
    todos.add("alex", s.t.household, "Sign the quote", "2027-02-15")
    todos.add("alex", s.t.household, "Paint the fence", "2027-03-01")
    todos.add("alex", s.t.household, "Book the holiday", "2027-04-01", lead=60)
    done = todos.add("alex", s.t.household, "Call the bank", "2027-02-09")
    todos.set_state("alex", done, TodoState.DONE)
    page = s.client.get("/").text
    section = re.search(r'data-section="deadlines".*?</section>', page, re.S)
    assert section is not None
    rows = re.findall(r'data-deadline="todo"[^>]*data-overdue="(\w+)".*?>([^<]+)</a>', section[0])
    assert rows == [
        ("true", "Pay the plumber"),
        ("false", "Sign the quote"),
        ("false", "Book the holiday"),
    ]


# ── lead time (TDO-006) ─────────────────────────────────────────────────────
@pytest.mark.spec("TDO-006.a")
def test_a_todo_with_a_lead_time(s: TodoSite) -> None:
    page = post(
        s.client,
        "/todos",
        title="File the tax return",
        due="2027-05-01",
        lead_days="30",
        scope_id=str(s.t.household),
    )
    assert page.status_code == 303
    item_id = int(page.headers["location"].rsplit("/", 1)[1])
    assert s.t.instance.todos.todo(item_id).lead_days == 30
    shown = s.client.get(f"/todos/{item_id}").text
    assert 'value="30"' in shown
    assert "2027-04-01" in _text(re.search(r"data-comes-up>[^<]*", shown)[0])  # type: ignore[index]


@pytest.mark.spec("TDO-006.b")
def test_invalid_lead_times_are_refused(s: TodoSite) -> None:
    todos = s.t.instance.todos
    before = len(todos.todos())
    with pytest.raises(ActionRefused, match="lead time"):
        todos.add("alex", s.t.household, "Too early", "2027-05-01", lead=400)
    with pytest.raises(ActionRefused, match="lead time"):
        todos.add("alex", s.t.household, "No date", "", lead=3)
    item_id = todos.add("alex", s.t.household, "Fine", "2027-05-01")
    page = post(s.client, f"/todos/{item_id}", title="Fine", due="2027-05-01", lead_days="400")
    assert page.status_code == 400 and "lead time" in _text(page.text).lower()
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
    assert post(s.client, f"/todos/{first}/state", to="done").status_code == 200
    assert _open(s, "Pay the rent") == [("Pay the rent", "2027-02-28")]
    (following,) = [t for t in s.t.instance.todos.todos() if t.state is TodoState.OPEN and t.repeat]
    assert following.repeat is not None
    assert (following.repeat.unit.value, following.repeat.every) == ("month", 1)
    assert following.scope_id == s.t.household
    assert any(
        "Pay the rent" in e.summary and "2027-02-28" in e.summary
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
    post(s.client, f"/todos/{first}/state", to="open")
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
    s.site.clock.now = s.site.clock.now + timedelta(minutes=5)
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
