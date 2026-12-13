"""Steps written for a todo when its card is opened, and the choices of ``Change how this
works`` on a todo's card (tasks/todos TDO-012, assistant/briefing BRF-016; change
``actionable-todo-cards``). Synthetic mail from example.com only."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.mail.triage import MAIL_EXTRACT_ACTIONS, NEVER, TODO_MODE
from autodo.today import FORGET, HOW, MODE, MUTE, PressRefused
from tests.fixtures.llm import make_rig
from tests.fixtures.triage import Triaged, triaged

NEWS = "Please confirm your subscription"
SENDER = "Shop News <news@example.com>"
TITLE = "Confirm the newsletter subscription"


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.add(tidy=False)
        made.decisions[NEWS] = ("action", 0.9, "asks to confirm")
        made.todos[NEWS] = ([(TITLE, "")], 0.9)
        made.deliver(
            NEWS, sender=SENDER, html="<p>Click <a href='https://example.com/c'>here</a></p>"
        )
        made.sweep()
        yield made


def from_mail(t: Triaged) -> str:
    (todo,) = t.instance.todos.following(t.mail(NEWS).item_id)
    return f"todo:{todo.item_id}"


def by_hand(t: Triaged) -> int:
    """A todo without steps that follows the mail, as a chat or a user makes one."""
    done = t.instance.assistant.request(
        "todo.create",
        t.household,
        {"title": "Confirm it before Friday", "follows_up": t.mail(NEWS).item_id},
        "asked in chat",
    )
    assert done.result is not None, done
    return int(done.result["todo_id"])


@pytest.mark.spec("TDO-012.a")
def test_steps_are_written_once(t: Triaged) -> None:
    todo = by_hand(t)
    card = f"todo:{todo}"
    today = t.instance.today
    assert today.writes_how(today.card(card))
    assert today.write_how(card) and today.write_how(card)
    (request,) = t.how_requests
    assert request["mail"]["subject"] == NEWS
    assert "<p>" not in str(request) and "<a " not in str(request)
    assert t.instance.todos.todo(todo).details.steps == ("Open the mail.", "Do what it asks.")
    assert not today.writes_how(today.card(card))


@pytest.mark.spec("TDO-012.b")
def test_no_model_no_steps(tmp_path: Path) -> None:
    rig = make_rig(tmp_path / "state")
    try:
        instance = rig.instance
        found = instance.todos.add("alex", instance.scopes.default_area().id, TITLE)
        assert not instance.today.write_how(f"todo:{found}")
        assert instance.todos.todo(found).details.steps == ()
        assert instance.today.writes_how(instance.today.card(f"todo:{found}"))
    finally:
        rig.instance.close()


@pytest.mark.spec("BRF-016.a")
def test_never_for_this_area_and_back(t: Triaged) -> None:
    card = from_mail(t)
    today = t.instance.today
    choices = today.choices(today.card(card))
    assert choices is not None and choices.from_mail and choices.sender == "news@example.com"
    assert choices.mode == "clear"
    undo = today.change("alex", card, MODE, NEVER)
    options = t.instance.tuning.choice_settings(t.household, MAIL_EXTRACT_ACTIONS.name)
    mode = next(c for c in options if c.key == TODO_MODE)
    assert (mode.option, mode.origin) == (NEVER, "here")
    assert undo == (MODE, "")
    today.change("alex", card, *undo)
    options = t.instance.tuning.choice_settings(t.household, MAIL_EXTRACT_ACTIONS.name)
    assert next(c for c in options if c.key == TODO_MODE).origin == "default"


@pytest.mark.spec("BRF-016.b")
def test_no_more_todos_from_a_sender(t: Triaged) -> None:
    card = from_mail(t)
    what, line = t.instance.today.change("alex", card, MUTE, "")
    assert what == FORGET
    lines = t.instance.tuning.lines(t.household, MAIL_EXTRACT_ACTIONS.name)
    assert [r.item_id for r in lines] == [int(line)] and "news@example.com" in lines[0].text
    t.deliver("Another offer", sender=SENDER, message_id="<offer@example.com>")
    t.decisions["Another offer"] = ("action", 0.9, "an offer")
    t.sweep()
    assert "news@example.com" in t.extract_requests[-1]["scope_context"]
    t.instance.today.change("alex", card, FORGET, line)
    assert t.instance.tuning.lines(t.household, MAIL_EXTRACT_ACTIONS.name) == []


@pytest.mark.spec("BRF-016.c")
def test_the_users_own_how_to(t: Triaged) -> None:
    card = from_mail(t)
    words = "Confirm newsletters only for shops I use"
    _, line = t.instance.today.change("alex", card, HOW, words)
    rule = t.instance.scopes.item(int(line))
    assert rule.kind == "rule" and rule.source == "user" and rule.scope_id == t.household
    t.instance.today.write_how(f"todo:{by_hand(t)}")
    assert words in t.how_requests[-1]["scope_context"]


def test_a_choice_that_does_not_fit_is_refused(t: Triaged) -> None:
    hand = f"todo:{t.instance.todos.add('alex', t.household, 'Water the plants')}"
    with pytest.raises(PressRefused):
        t.instance.today.change("alex", hand, MUTE, "")
    with pytest.raises(PressRefused):
        t.instance.today.change("alex", from_mail(t), "everything", "")
