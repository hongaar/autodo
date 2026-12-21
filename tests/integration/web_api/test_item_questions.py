"""An item's question from Today, on the item (assistant/briefing, #489): mails and events.

BRF-025.a/c, MTR-033.d, EVT-008.d. A paper's question is in test_papers.py. Synthetic only.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.ports.todos import TodoState
from tests.fixtures.site import ORIGIN, make_site
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web_api.conftest import app_client, fake_build, log_in

SLOTS = "Free slots in January"
NEW_TIME = "Parents' evening, new time"


@dataclass
class Site:
    t: Triaged
    client: TestClient

    def mail(self, subject: str) -> int:
        self.t.decisions[subject] = ("fyi", 0.9, "worth knowing")
        self.t.deliver(subject)
        self.t.sweep()
        return self.t.mail(subject).item_id

    def get(self, path: str) -> dict[str, Any]:
        answer = self.client.get(f"/api{path}")
        assert answer.status_code == 200, answer.text
        return answer.json()

    def press(self, card: str, what: str, body: dict[str, Any] | None = None) -> None:
        answer = self.client.post(
            f"/api/today/cards/{card}/{what}", json=body or {}, headers={"Origin": ORIGIN}
        )
        assert answer.status_code == 200, answer.text

    def propose_todo(self, mail: int) -> str:
        """The assistant is not sure: it asks before it makes the todo."""
        done = self.t.instance.assistant.request(
            "todo.create",
            self.t.household,
            {"title": "Book the car inspection", "follows_up": mail},
            "they have free slots",
            context_items=(mail,),
            propose=True,
        )
        return f"action:{done.action_id}"

    def on_today(self, card: str) -> dict[str, Any] | None:
        return next((c for c in self.get("/today")["cards"] if c["id"] == card), None)


@pytest.fixture
def s(tmp_path: Path) -> Iterator[Site]:
    with triaged(tmp_path) as t:
        t.add(tidy=False)
        site = make_site(t.instance, t.rig.claimed.clock)
        yield Site(t, log_in(site, app_client(site, fake_build(tmp_path / "built"))))


@pytest.mark.spec("BRF-025.a")
def test_a_proposed_todo_on_its_mail(s: Site) -> None:
    mail = s.mail(SLOTS)
    card = s.propose_todo(mail)

    opened = s.get(f"/mail/{mail}")
    assert opened["questions"] == [s.on_today(card)]
    assert [a["id"] for a in opened["questions"][0]["answers"]] == ["yes", "no"]
    assert opened["todos"] == []

    s.press(card, "answer", {"answer": "yes"})
    opened = s.get(f"/mail/{mail}")
    assert opened["questions"] == []
    assert [c["title"] for c in opened["todos"]] == ["Book the car inspection"]
    assert s.on_today(card) is None

    s.press(card, "undo")
    assert s.get(f"/mail/{mail}")["todos"] == []


@pytest.mark.spec("MTR-033.d")
def test_no_todo_offered_while_one_is_proposed(s: Site) -> None:
    mail = s.mail(SLOTS)
    assert s.get(f"/mail/{mail}")["can_make_todo"] is True
    card = s.propose_todo(mail)
    assert s.get(f"/mail/{mail}")["can_make_todo"] is False
    s.press(card, "answer", {"answer": "no"})
    assert s.get(f"/mail/{mail}")["can_make_todo"] is True


@pytest.mark.spec("BRF-025.c")
def test_a_proposed_change_on_the_event_and_its_mail(s: Site) -> None:
    t = s.t
    mail = s.mail(NEW_TIME)
    events = t.instance.events
    evening = events.add("alex", t.household, "Parents' evening", "2026-12-09", "16:00", "16:30")
    other = events.add("alex", t.household, "Swimming lesson", "2026-12-09", "16:00", "16:30")
    done = t.instance.assistant.request(
        "event.change",
        t.household,
        {"event_id": evening, "follows_up": mail, "start": "16:30", "end": "17:00"},
        "their mail names another time",
        context_items=(mail,),
        propose=True,
    )
    card = f"action:{done.action_id}"

    assert [c["id"] for c in s.get(f"/calendar/events/{evening}")["questions"]] == [card]
    assert [c["id"] for c in s.get(f"/mail/{mail}")["questions"]] == [card]
    assert s.get(f"/calendar/events/{other}")["questions"] == []


@pytest.mark.spec("EVT-008.d")
def test_the_todo_that_goes_with_an_event(s: Site) -> None:
    instance, home = s.t.instance, s.t.household
    todo = instance.todos.add("alex", home, "Send the bank statements")
    done = instance.todos.add("alex", home, "Pack the bags")

    def event(title: str, todo_id: int) -> int:
        made = instance.assistant.request(
            "event.create", home, {"title": title, "day": "2026-12-15", "todo_id": todo_id}, "both"
        )
        assert made.result is not None
        return int(made.result["event_id"])

    talk, trip = event("Year end with the accountant", todo), event("Museum trip", done)
    instance.todos.set_state("alex", done, TodoState.DONE)

    assert [c["id"] for c in s.get(f"/calendar/events/{talk}")["todos"]] == [f"todo:{todo}"]
    assert s.get(f"/calendar/events/{trip}")["todos"] == []
