"""Todos from mail: when none is made, the tuning that decides, and what a dismissal teaches.

MTR-010.d, MTR-015.a, MTR-016.a/b, MTR-025.a/b, MTR-067.a/b, MTR-068.a, TDO-009.a (mail/triage,
tasks/todos).
Synthetic only: example.org senders, a fake model.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.llm.evals import packaged_eval_set
from autodo.core.mail import triage as tr
from autodo.core.tuning import NONE
from autodo.ports.scopes import Outcome
from autodo.ports.todos import TodoState
from autodo.today import CardGone
from tests.fixtures.followups import episodes
from tests.fixtures.triage import Triaged, triaged

EXTRACT = tr.MAIL_EXTRACT_ACTIONS.name
NEWS = "Example News <news@example.org>"
TERMS = "Our terms are changing"


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as found:
        assert found.instance.assistant  # declares the modules
        found.instance.scopes.set_modules("alex", found.household, ["mail"])
        found.add(tidy=False)
        yield found


def action(t: Triaged, subject: str, todos: list[str]) -> int:
    """Deliver and sweep an action mail whose todos are ``todos``; its item id."""
    t.decisions[subject] = ("action", 0.9, "asks for something")
    t.todos[subject] = ([(title, "") for title in todos], 0.9)
    t.deliver(subject, sender=NEWS)
    t.sweep()
    return t.mail(subject).item_id


def no_todo(t: Triaged, item_id: int) -> str | None:
    triage = t.instance.mail.view(item_id).triage
    return None if triage is None else triage.no_todo


@pytest.mark.spec("MTR-010.d")
def test_no_todo_needed(t: Triaged) -> None:
    subject = "Your monthly payment changes"
    t.decisions[subject] = ("action", 0.9, "a payment changes")
    t.todos[subject] = ([], 0.9)
    t.extract_reason = "the payment is collected automatically"
    t.deliver(subject)
    t.sweep()
    item_id = t.mail(subject).item_id
    assert t.instance.todos.following(item_id) == []
    with t.instance.store.session() as session:
        assert [a for a in session.actions(limit=100) if a.tool == "todo.create"] == []
    assert no_todo(t, item_id) == "the payment is collected automatically"
    cases = packaged_eval_set(EXTRACT)
    assert cases is not None and len([c for c in cases if c.expect["todos"] == []]) >= 3


@pytest.mark.spec("MTR-067.a")
def test_what_belongs_together_is_asked_for_as_one_todo() -> None:
    assert "Make one todo of everything" in tr.MAIL_EXTRACT_ACTIONS.instructions
    assert "its own due date" in tr.MAIL_EXTRACT_ACTIONS.instructions


@pytest.mark.spec("MTR-067.b")
def test_the_eval_set_covers_one_todo_and_separate_ones() -> None:
    cases = packaged_eval_set(EXTRACT) or []
    checks = [
        c
        for c in cases
        if "security checks" in c.input["mail"]["subject"].lower()
        or "beveiligingschecks" in c.input["mail"]["subject"].lower()
    ]
    assert {c.language for c in checks} == {"en", "nl"}
    assert all(len(c.expect["todos"]) == 1 for c in checks)
    several = [c.expect["todos"] for c in cases if len(c.expect["todos"]) > 1]
    assert several
    assert all(len({t["due"] for t in todos}) == len(todos) for todos in several)


@pytest.mark.spec("MTR-068.a")
def test_a_title_without_the_due_date_is_asked_for() -> None:
    assert "The title never holds that due date" in tr.MAIL_EXTRACT_ACTIONS.instructions


@pytest.mark.spec("MTR-015.a")
def test_mail_triage_is_tunable(t: Triaged) -> None:
    _, tunable = t.instance.tuning.workload("mail.triage")
    assert {(b.value, b.stop.value, b.fallback) for b in tunable.bars} == {
        ("action", "balanced", "fyi"),
        ("noise", "strict", "fyi"),
    }


@pytest.mark.spec("MTR-016.a")
def test_only_clear_requests_by_default(t: Triaged) -> None:
    choices = {c.key: c for c in t.instance.tuning.choice_settings(t.household, EXTRACT)}
    assert (choices["todos"].option, choices["todos"].origin) == ("clear", "default")
    assert (choices["max"].option, choices["max"].origin) == ("2", "default")
    action(t, "Please sign the form", ["Sign the form"])
    (request,) = t.extract_requests
    clear = tr.TODO_CHOICES[0].option(tr.CLEAR)
    assert clear is not None and clear.sentence is not None
    assert clear.sentence[0] in request["guidance"]


@pytest.mark.spec("MTR-016.b")
def test_the_todo_choice_and_maximum_apply(t: Triaged) -> None:
    tuning = t.instance.tuning
    garden = t.instance.scopes.add_scope("alex", "Garden").id
    tuning.set_option("alex", t.household, EXTRACT, "max", "1")
    tuning.set_option("alex", garden, EXTRACT, "todos", "never")
    three = ["Read the letter", "Pay the bill", "Call back"]
    house = action(t, "Three things at home", three)
    t.places["Three things in the garden"] = garden
    yard = action(t, "Three things in the garden", three)
    assert [x.title for x in t.instance.todos.following(house)] == ["Read the letter"]
    assert t.instance.todos.following(yard) == []
    assert [r["mail"]["subject"] for r in t.extract_requests] == ["Three things at home"]
    assert no_todo(t, yard) == tr.TODOS_OFF


@pytest.mark.spec("MTR-025.a")
def test_a_dismissed_todo_becomes_an_example(t: Triaged) -> None:
    first = action(t, TERMS, ["Check the new terms"])
    (todo,) = t.instance.todos.following(first)
    t.instance.todos.set_state("alex", todo.item_id, TodoState.DISMISSED, "not_wanted")
    (example,) = t.instance.tuning.examples(t.household, EXTRACT)
    assert (example.item_id, example.sender, example.value) == (first, "news@example.org", NONE)
    assert example.fields == {"from": NEWS, "subject": TERMS}
    action(t, "Our privacy policy is changing", ["Read the policy"])
    carried = t.extract_requests[-1]["examples"]
    assert {"from": NEWS, "subject": TERMS, "todos": NONE} in carried


@pytest.mark.spec("MTR-025.b")
def test_undoing_the_dismissal_puts_the_example_back(t: Triaged) -> None:
    first = action(t, TERMS, ["Check the new terms"])
    (todo,) = t.instance.todos.following(first)
    t.instance.todos.set_state("alex", todo.item_id, TodoState.DISMISSED, "not_wanted")
    t.instance.todos.set_state("alex", todo.item_id, TodoState.OPEN)
    assert t.instance.todos.todo(todo.item_id).state is TodoState.OPEN
    (example,) = t.instance.tuning.examples(t.household, EXTRACT)
    assert (example.item_id, example.value) == (first, "Check the new terms")


@pytest.mark.spec("BRF-030.a")
def test_not_needed_teaches_nothing_and_is_undone(t: Triaged) -> None:
    mail = action(t, "The trip to the museum", ["Return the trip form"])
    (todo,) = t.instance.todos.following(mail)
    card = f"todo:{todo.item_id}"
    today = t.instance.today
    assert today.card(card).can_skip
    today.not_needed("alex", card)
    closed = t.instance.todos.todo(todo.item_id)
    assert (closed.state, closed.dismiss_reason) == (TodoState.DISMISSED, "not_needed")
    with pytest.raises(CardGone):
        today.card(card)
    assert t.instance.tuning.examples(t.household, EXTRACT) == []
    today.undo("alex", card)
    assert t.instance.todos.todo(todo.item_id).state is TodoState.OPEN
    assert today.card(card).title == "Return the trip form"
    assert t.instance.tuning.examples(t.household, EXTRACT) == []


@pytest.mark.spec("TDO-009.a")
def test_already_handled_teaches_nothing(t: Triaged) -> None:
    item_id = action(t, "Quote for the new roof", ["Sign and return the quote"])
    (todo,) = t.instance.todos.following(item_id)
    t.instance.todos.set_state("alex", todo.item_id, TodoState.DISMISSED, "handled")
    assert t.instance.todos.todo(todo.item_id).dismiss_reason == "handled"
    found = [e for e in episodes(t.instance, todo.scope_id) if e.item_id == todo.item_id]
    assert [(e.outcome, "Already handled" in e.why) for e in found] == [(Outcome.REJECTED, True)]
    assert t.instance.tuning.examples(t.household, EXTRACT) == []
