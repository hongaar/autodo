"""Deadlines, deadline todos and the calendar feed (tasks/deadlines, tasks/calendar-export).

TDO-004.c, TSK-001.a/b, TSK-003.a/b, TSK-004.a, TSK-005.a/b, CAL-001.a/b/c, CAL-002.a/b,
CAL-003.a/b/c.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.core.todos.deadlines import DeadlineState
from autodo.instance import Instance
from autodo.ports.todos import Todo, TodoState
from tests.fixtures.areas import area
from tests.fixtures.followups import at, events
from tests.fixtures.ics import events as events_of
from tests.fixtures.instance import claim
from tests.fixtures.site import ORIGIN, Site, make_site
from tests.fixtures.synthetic.assistant import EXAMPLE

TODAY = "2027-02-10"


@dataclass
class World:
    site: Site
    client: TestClient

    @property
    def instance(self) -> Instance:
        return self.site.instance

    def scope(self, name: str) -> int:
        return area(self.instance, name).id

    def subject(self, scope_id: int, name: str, kind: str = "car", due: str | None = None) -> int:
        facts = [{"key": "example.expiry", "value": due}] if due else []
        made = self.instance.subjects.create("user:alex", scope_id, name, kind, facts)
        assert made is not None
        return made

    def no_todos(self, scope_id: int) -> None:
        self.instance.assistant.set_level("alex", scope_id, "todo.create", "off")

    def fact_of(self, subject_id: int) -> int:
        with self.instance.store.session() as session:
            (fact,) = session.subject_facts([subject_id], include_sensitive=True)
        return fact.item_id

    def following(self, item_id: int) -> list[Todo]:
        return self.instance.todos.following(item_id)


@pytest.fixture
def w(tmp_path: Path) -> Iterator[World]:
    claimed = claim(tmp_path / "state", modules=(EXAMPLE,))
    claimed.instance.close()
    claimed.clock.now = at(TODAY)
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    site = make_site(instance, claimed.clock, claimed.recovery_key)
    yield World(site, site.logged_in())
    instance.close()


def actions(w: World, tool: str) -> list[Any]:
    with w.instance.store.session() as session:
        return session.actions(tool=tool)


# ── deadlines (TSK-001) ─────────────────────────────────────────────────────
@pytest.mark.spec("TSK-001.a")
def test_states_of_deadlines(w: World) -> None:
    household = w.scope("Household")
    for name, due in (
        ("Family car", "2027-03-01"),
        ("Jan Jansen", "2027-06-01"),
        ("Rex", "2027-02-01"),
    ):
        w.subject(household, name, due=due)
    found = [(d.subject_name, d.state) for d in w.instance.deadlines.deadlines()]
    assert found == [
        ("Rex", DeadlineState.OVERDUE),
        ("Family car", DeadlineState.UPCOMING),
        ("Jan Jansen", DeadlineState.LATER),
    ]


@pytest.mark.spec("TSK-001.b")
def test_kind_names_carry_no_behaviour(w: World) -> None:
    household = w.scope("Household")
    seen: list[tuple[Any, ...]] = []
    for name, kind in (("Car one", "car"), ("Car two", "kind 2")):
        subject = w.subject(household, name, kind, "2027-03-01")
        w.instance.deadlines.check()
        (d,) = [d for d in w.instance.deadlines.deadlines() if d.subject_id == subject]
        (todo,) = w.following(w.fact_of(subject))
        seen.append(
            (d.state, d.due, d.label, todo.title.replace(name, "NAME"), todo.due, todo.lead_days)
        )
    assert seen[0] == seen[1]
    assert seen[0][0] is DeadlineState.UPCOMING


@pytest.mark.spec("TDO-004.c")
def test_the_deadline_is_shown_inline(w: World) -> None:
    household = w.scope("Household")
    car = w.subject(household, "Family car", due="2027-03-01")
    fact = w.fact_of(car)
    (todo,) = w.following(fact)
    (followed,) = w.instance.todos.view(todo.item_id).followed
    assert (followed.item.id, followed.anchor, followed.anchor_id) == (fact, "Family car", car)
    assert (followed.label, followed.value) == ("Example expires", "2027-03-01")


# ── deadline todos (TSK-003, TSK-004, TSK-005) ──────────────────────────────
@pytest.mark.spec("TSK-003.a")
def test_the_todo_is_created_once(w: World) -> None:
    household = w.scope("Household")
    car = w.subject(household, "Family car")
    w.instance.subjects.add_fact("alex", car, "", "example.expiry", "2027-03-01")
    w.instance.deadlines.check()
    w.instance.deadlines.check()
    fact = w.fact_of(car)
    (todo,) = w.following(fact)
    assert (todo.due, todo.lead_days, todo.state) == (date(2027, 3, 1), 30, TodoState.OPEN)
    (action,) = actions(w, "todo.create")
    assert action.reason == "“Example expires: Family car” falls on March 1, 2027."


@pytest.mark.spec("TSK-003.b")
def test_an_undone_deadline_todo_stays_undone(w: World) -> None:
    household = w.scope("Household")
    car = w.subject(household, "Family car", due="2027-03-01")
    (action,) = actions(w, "todo.create")
    w.instance.assistant.undo("alex", action.id)
    w.instance.deadlines.check()
    assert w.following(w.fact_of(car)) == []
    assert len(actions(w, "todo.create")) == 1


@pytest.mark.spec("TSK-004.a")
def test_titles_from_the_label_and_the_anchor(w: World) -> None:
    household = w.scope("Household")
    w.subject(household, "Family car", due="2027-03-01")
    policy = w.instance.scopes.add_item(
        "user:alex", household, "document", "Example policy", "user"
    )
    by = w.instance.attribution("user:alex")
    with w.instance.store.session() as session:
        fact = session.add_item(
            household, "fact", "Example policy", f"document:{policy}", by.actor, by
        )
        session.add_fact(
            fact, "Example policy review", 1000, False, None, by,
            fact_key="example.review", value="2027-02-20",
        )  # fmt: skip
    w.instance.deadlines.check()
    titles = sorted(t.title for t in w.instance.todos.todos() if t.state is TodoState.OPEN)
    assert titles == ["Example expires: Family car", "example.review: Example policy"]
    (review,) = w.following(fact)
    assert sorted(w.instance.todos.followed_items(review.item_id)) == sorted([fact, policy])
    assert all("2027" not in t for t in titles)


@pytest.mark.spec("TSK-005.a")
def test_renewing_settles_the_todo(w: World) -> None:
    household = w.scope("Household")
    car = w.subject(household, "Family car", due="2027-03-01")
    (todo,) = w.following(w.fact_of(car))
    w.instance.subjects.add_fact("alex", car, "", "example.expiry", "2029-03-01")
    assert w.instance.todos.todo(todo.item_id).state is TodoState.DONE
    (done,) = actions(w, "todo.done")
    assert done.reason.endswith("It is now March 1, 2029.") and done.inputs == {
        "todo_id": todo.item_id
    }
    assert [t for t in w.following(w.fact_of(car)) if t.state is TodoState.OPEN] == []


@pytest.mark.spec("TSK-005.b")
def test_undoing_reopens_it(w: World) -> None:
    household = w.scope("Household")
    car = w.subject(household, "Family car", due="2027-03-01")
    (todo,) = w.following(w.fact_of(car))
    w.instance.subjects.add_fact("alex", car, "", "example.expiry", "2029-03-01")
    (done,) = actions(w, "todo.done")
    w.instance.assistant.undo("alex", done.id)
    assert w.instance.todos.todo(todo.item_id).state is TodoState.OPEN
    w.instance.deadlines.check()
    assert w.instance.todos.todo(todo.item_id).state is TodoState.OPEN


# ── the calendar (CAL) ──────────────────────────────────────────────────────
def turn_on(w: World) -> str:
    """The feed's address, as ``alex`` gets it once: on, or a new one."""
    return f"/calendar/{w.instance.calendar.new_url('alex')}.ics"


@pytest.mark.spec("CAL-001.a")
def test_turning_the_feed_on(w: World) -> None:
    path = turn_on(w)
    token = path.removeprefix("/calendar/").removesuffix(".ics")
    assert len(token) >= 22
    answer = w.site.client().get(path)
    assert answer.status_code == 200 and answer.headers["content-type"].startswith("text/calendar")
    assert w.instance.calendar.status("alex").on
    with w.instance.store.session() as session:
        rows = session.c.exec_driver_sql("SELECT * FROM calendar_feed").all()
        dump = " ".join(str(v) for r in rows for v in r)
    assert rows and token not in dump
    assert any(
        e.actor == "user:alex" and e.code == "calendar.on" for e in events(w.instance, "calendar")
    )


@pytest.mark.spec("CAL-001.b")
def test_a_new_url_replaces_the_old_one(w: World) -> None:
    old = turn_on(w)
    new = turn_on(w)
    anon = w.site.client()
    assert anon.get(old).status_code == 404
    assert anon.get(new).status_code == 200


@pytest.mark.spec("CAL-001.c")
def test_off_and_unknown_tokens(w: World) -> None:
    path = turn_on(w)
    w.instance.calendar.turn_off("alex")
    anon = w.site.client()
    off = anon.get(path)
    made_up = anon.get("/calendar/" + "x" * 43 + ".ics")
    for answer in (off, made_up):
        assert answer.status_code == 404 and "VCALENDAR" not in answer.text


@pytest.mark.spec("CAL-002.a")
def test_fetched_without_a_login(w: World) -> None:
    w.instance.set_web("alex", True, "")
    path = turn_on(w)
    answer = w.site.client("192.168.1.20").get(path)
    assert answer.status_code == 200 and answer.headers["content-type"].startswith("text/calendar")
    status = w.instance.calendar.status("alex")
    assert (status.last_fetch_at, status.last_fetch_client) == (w.site.clock(), "192.168.1.20")
    assert any(e.facts.get("client") == "192.168.1.20" for e in events(w.instance, "calendar"))


@pytest.mark.spec("CAL-002.b")
def test_foreign_clients_and_other_methods(w: World) -> None:
    path = turn_on(w)
    foreign = w.site.client("203.0.113.7").get(path)
    posted = w.site.client().post(path, headers={"Origin": ORIGIN})
    assert (foreign.status_code, posted.status_code) == (403, 405)
    assert "VCALENDAR" not in foreign.text + posted.text


def plumber_world(w: World) -> int:
    household = w.scope("Household")
    w.no_todos(household)
    todos = w.instance.todos
    todos.add("alex", household, "Pay the plumber", "2027-02-15", "Example note", 3)
    bank = todos.add("alex", household, "Call the bank", "2027-02-12")
    todos.set_state("alex", bank, TodoState.DONE)
    w.subject(household, "Family car", due="2027-03-01")
    return household


@pytest.mark.spec("CAL-003.a")
def test_todos_and_deadlines_become_events(w: World) -> None:
    plumber_world(w)
    path = turn_on(w)
    first = w.site.client().get(path).content
    second = w.site.client().get(path).content
    found = events_of(first)
    assert [(e.summary, e.start) for e in found] == [
        ("Pay the plumber", date(2027, 2, 15)),
        ("Example expires: Family car", date(2027, 3, 1)),
    ]
    assert all(type(e.start) is date for e in found)
    assert all("Household" in e.description for e in found)
    assert found[0].alarms == (-timedelta(days=3),)
    assert [e.uid for e in found] == [e.uid for e in events_of(second)]
    assert b"Example note" not in first


@pytest.mark.spec("CAL-003.b")
def test_sensitive_and_duplicate_deadlines_are_left_out(w: World) -> None:
    household = w.scope("Household")
    w.no_todos(household)
    rex = w.subject(household, "Rex", "dog")
    w.instance.subjects.add_fact("alex", rex, "", "example.expiry", "2027-03-01", sensitive=True)
    example_bv = w.scope("Example BV")
    w.subject(example_bv, "Family car", due="2027-03-01")
    path = turn_on(w)
    found = [(e.summary, e.uid) for e in events_of(w.site.client().get(path).content)]
    assert [s for s, _ in found] == ["Example expires: Family car"]
    assert found[0][1].startswith("todo-")


@pytest.mark.spec("CAL-003.c")
def test_chosen_scopes(w: World) -> None:
    household = w.scope("Household")
    example_bv = w.scope("Example BV")
    w.instance.todos.add("alex", household, "Paint the fence", "2027-03-01")
    w.instance.todos.add("alex", example_bv, "Send the invoices", "2027-03-01")
    path = turn_on(w)
    w.instance.calendar.set_scopes("alex", [example_bv])
    found = [e.summary for e in events_of(w.site.client().get(path).content)]
    assert found == ["Send the invoices"]
