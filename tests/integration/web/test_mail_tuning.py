"""Todos from mail are tunable, and dismissals say why (mail/triage, tasks/todos, change
``mail-tuning``).

MTR-010.d, MTR-016.a/b, MTR-017.a/b, MTR-018.a, TDO-009.a.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.core.llm.evals import packaged_eval_set
from autodo.core.mail import triage as tr
from autodo.core.tuning import NONE
from autodo.ports.scopes import Outcome
from autodo.ports.todos import TodoState
from tests.fixtures.followups import episodes, feedback
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]

EXTRACT = tr.MAIL_EXTRACT_ACTIONS.name
NEWS = "Example News <news@example.org>"
TERMS = "Our terms are changing"


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


@dataclass
class MailSite:
    t: Triaged
    client: TestClient


@pytest.fixture
def m(tmp_path: Path) -> Iterator[MailSite]:
    with triaged(tmp_path) as t:
        t.instance.assistant  # noqa: B018 - declares the modules
        t.instance.scopes.set_modules("alex", t.household, False, ["mail"])
        yield MailSite(t, _site(t.instance, t.rig.claimed.clock).logged_in())


def _text(page: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


def _action(t: Triaged, subject: str, todos: list[str], sender: str = NEWS, **kw: Any) -> int:
    """Deliver and sweep an action mail whose todos are ``todos``; its item id."""
    t.decisions[subject] = ("action", 0.9, "asks for something")
    t.todos[subject] = ([(title, "") for title in todos], 0.9)
    t.deliver(subject, sender=sender, **kw)
    t.sweep()
    return t.mail(subject).item_id


def _section(page: str) -> str:
    found = re.search(
        rf'<section[^>]*data-workload="{re.escape(EXTRACT)}".*?</section>', page, re.S
    )
    assert found, "no section for todos from mail"
    return found[0]


def _choice(block: str, key: str) -> dict[str, str]:
    found = re.search(rf'<fieldset[^>]* data-choice="{key}"[^>]*>', block)
    assert found, f"no choice {key}"
    return dict(re.findall(r'data-([a-z]+)="([^"]*)"', found[0]))


# ── no todo (MTR-010) ───────────────────────────────────────────────────────
@pytest.mark.spec("MTR-010.d")
def test_no_todo_needed(m: MailSite) -> None:
    t = m.t
    t.add(tidy=False)
    t.decisions["Your monthly payment changes"] = ("action", 0.9, "a payment changes")
    t.todos["Your monthly payment changes"] = ([], 0.9)
    t.extract_reason = "the payment is collected automatically"
    t.deliver("Your monthly payment changes")
    t.sweep()
    item_id = t.mail("Your monthly payment changes").item_id
    assert t.instance.todos.following(item_id) == []
    with t.instance.store.session() as session:
        assert [a for a in session.actions(limit=100) if a.tool == "todo.create"] == []
    page = _text(m.client.get(f"/mail/{item_id}").text)
    assert "No todo: the payment is collected automatically" in page
    cases = packaged_eval_set(EXTRACT)
    assert cases is not None and len(cases) >= 12
    assert len([c for c in cases if c.expect["todos"] == []]) >= 3


# ── the choices (MTR-016) ───────────────────────────────────────────────────
@pytest.mark.spec("MTR-016.a")
def test_only_clear_requests_by_default(m: MailSite) -> None:
    t = m.t
    t.add(tidy=False)
    item_id = _action(t, "Please sign the form", ["Sign the form"])
    page = m.client.get(f"/mail/{item_id}").text
    link = re.search(r'<a href="([^"]+)" data-testid="todo-tuning-link">', page)
    assert link and link[1] == f"/areas/{t.household}/tuning#{EXTRACT}"
    assert "How todos are made from mail" in page
    block = _section(m.client.get(f"/areas/{t.household}/tuning").text)
    assert "How todos are made from mail" in block
    assert _choice(block, "todos") == {"choice": "todos", "option": "clear", "origin": "default"}
    assert _choice(block, "max") == {"choice": "max", "option": "2", "origin": "default"}
    assert "Only clear requests" in block and "At most per mail" in block
    (request,) = t.extract_requests
    clear = tr.TODO_CHOICES[0].option(tr.CLEAR)
    assert clear is not None and clear.sentence is not None
    assert clear.sentence[0] in request["guidance"]


@pytest.mark.spec("MTR-016.b")
def test_the_todo_choice_and_maximum_apply(m: MailSite) -> None:
    t = m.t
    tuning = t.instance.tuning
    garden = t.instance.scopes.add_scope("alex", "Garden", t.household).id
    tuning.set_option("alex", t.household, EXTRACT, "max", "1")
    tuning.set_option("alex", garden, EXTRACT, "todos", "never")
    t.add(tidy=False)
    three = ["Read the letter", "Pay the bill", "Call back"]
    house = _action(t, "Three things at home", three)
    t.places["Three things in the garden"] = garden
    yard = _action(t, "Three things in the garden", three)
    assert [x.title for x in t.instance.todos.following(house)] == ["Read the letter"]
    assert t.instance.todos.following(yard) == []
    assert [r["mail"]["subject"] for r in t.extract_requests] == ["Three things at home"]
    page = _text(m.client.get(f"/mail/{yard}").text)
    assert "No todo: todos from mail are off" in page


# ── examples from corrections (MTR-017) ─────────────────────────────────────
@pytest.mark.spec("MTR-017.a")
def test_a_dismissed_todo_becomes_an_example(m: MailSite) -> None:
    t = m.t
    t.add(tidy=False)
    first = _action(t, TERMS, ["Check the new terms"])
    (todo,) = t.instance.todos.following(first)
    post(m.client, f"/todos/{todo.item_id}/state", to="dismiss", reason="not_wanted")
    (example,) = t.instance.tuning.examples(t.household, EXTRACT)
    assert (example.item_id, example.sender, example.value) == (first, "news@example.org", NONE)
    assert example.fields == {"from": NEWS, "subject": TERMS}
    _action(t, "Our privacy policy is changing", ["Read the policy"])
    carried = t.extract_requests[-1]["examples"]
    assert {"from": NEWS, "subject": TERMS, "todos": NONE} in carried


@pytest.mark.spec("MTR-017.b")
def test_none_needed_from_the_labelling_list(m: MailSite) -> None:
    t = m.t
    t.add(tidy=False)
    item_id = _action(t, "Tell us what you think", ["Reply to the survey"])
    block = _section(m.client.get(f"/areas/{t.household}/tuning").text)
    assert f'data-item="{item_id}" data-value="Reply to the survey"' in block
    assert 'data-testid="none-needed"' in block
    post(m.client, f"/areas/{t.household}/tuning/{EXTRACT}/label", item=str(item_id), value=NONE)
    (todo,) = t.instance.todos.following(item_id)
    assert (todo.state, todo.dismiss_reason) == (TodoState.DISMISSED, "not_wanted")
    (example,) = t.instance.tuning.examples(t.household, EXTRACT)
    assert (example.item_id, example.value) == (item_id, NONE)


# ── fewer todos like this (MTR-018) ─────────────────────────────────────────
@pytest.mark.spec("MTR-018.a")
def test_from_a_dismissed_todo_to_the_tuning(m: MailSite) -> None:
    t = m.t
    t.add(tidy=False)
    item_id = _action(t, TERMS, ["Check the new terms"])
    (todo,) = t.instance.todos.following(item_id)
    page = post(m.client, f"/todos/{todo.item_id}/state", to="dismiss", reason="not_wanted").text
    link = re.search(r'<a href="([^"]+)"[^>]* data-testid="fewer-todos">', page)
    assert link and "Make fewer todos like this" in page
    (example,) = t.instance.tuning.examples(t.household, EXTRACT)
    target = html.unescape(link[1])
    assert target == f"/areas/{t.household}/tuning?example={example.id}#example-{example.id}"
    shown = m.client.get(target.split("#")[0]).text
    assert re.search(rf'id="example-{example.id}"[^>]* data-focus', shown)
    assert "How todos are made from mail" in _section(shown)


# ── why a todo was dismissed (TDO-009, TDO-005) ─────────────────────────────
@pytest.mark.spec("TDO-009.a")
def test_already_handled_teaches_nothing(m: MailSite) -> None:
    t = m.t
    t.add(tidy=False)
    item_id = _action(t, "Quote for the new roof", ["Sign and return the quote"])
    (todo,) = t.instance.todos.following(item_id)
    page = post(m.client, f"/todos/{todo.item_id}/state", to="dismiss", reason="handled").text
    assert 'data-dismiss-reason="handled"' in page and "Already handled" in _text(page)
    assert 'data-testid="fewer-todos"' not in page
    found = [e for e in episodes(t.instance, todo.scope_id) if e.item_id == todo.item_id]
    assert [(e.outcome, "Already handled" in e.why) for e in found] == [(Outcome.REJECTED, True)]
    assert todo.call_id is not None and feedback(t.instance, todo.call_id) == []
    assert t.instance.tuning.examples(t.household, EXTRACT) == []
