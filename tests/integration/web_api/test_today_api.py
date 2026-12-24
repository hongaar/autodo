"""Today's endpoints (BRF-006): one read, one call per press answered with Today as it is now.
BRF-006.b, and the API side of BRF-011.a, BRF-012.a/b. Synthetic only."""

from __future__ import annotations

from typing import Any

import pytest

from autodo.adapters.web.api.contracts.today import CardDetail, Pressed, Today
from autodo.core.memory import update as mu
from autodo.ports.todos import TodoState
from tests.fixtures.site import ORIGIN, Site
from tests.unit.test_llm_redaction import make_iban


def home(site: Site) -> int:
    """The default area every fresh instance starts with (#215)."""
    return next(s.id for s in site.instance.scopes.scopes() if s.name == "Household")


def post(client: Any, path: str, body: object = None, origin: str = ORIGIN) -> Any:
    return client.post(path, json=body, headers={"Origin": origin})


@pytest.mark.spec("BRF-006.b")
def test_a_change_from_another_site_is_refused(site: Site, app: Any) -> None:
    found = site.instance.todos.add("alex", home(site), "Sign the daycare renewal")
    answer = post(app, f"/api/today/cards/todo:{found}/done", origin="https://elsewhere.example")
    assert answer.status_code == 403
    assert site.instance.todos.todo(found).state is TodoState.OPEN


def test_one_read_and_a_press_with_undo(site: Site, app: Any) -> None:
    found = site.instance.todos.add("alex", home(site), "Pay the dentist bill")
    card = f"todo:{found}"
    today = Today.model_validate(app.get("/api/today").json())
    assert [c.id for c in today.cards] == [card]
    pressed = Pressed.model_validate(post(app, f"/api/today/cards/{card}/done").json())
    assert pressed.done and pressed.today.cards == []
    assert site.instance.todos.todo(found).state is TodoState.DONE
    again = Pressed.model_validate(post(app, f"/api/today/cards/{card}/undo").json())
    assert [c.id for c in again.today.cards] == [card]
    later = post(app, f"/api/today/cards/{card}/later", {"until": "tomorrow"})
    assert later.status_code == 200 and later.json()["today"]["cards"] == []


def test_a_card_that_is_gone(site: Site, app: Any) -> None:
    found = site.instance.todos.add("alex", home(site), "Call the bank")
    site.instance.todos.set_state("alex", found, TodoState.DONE)
    assert post(app, f"/api/today/cards/todo:{found}/done").status_code == 409
    assert app.get(f"/api/today/cards/todo:{found}").status_code == 404


@pytest.mark.spec("BRF-012.a", "BRF-012.b")
def test_an_opened_card(site: Site, app: Any) -> None:
    scope = home(site)
    iban = "NL00FAKE" + "0123456789"
    done = site.instance.assistant.request(
        "todo.create",
        scope,
        {
            "title": "Studio Vos has not paid invoice 2026-031",
            "details": {
                "explanation": "I wrote a short reminder. I never send mail.",
                "steps": ["Read the draft.", "Send it from your own mail app."],
                "copy": [
                    {"label": "Amount", "value": "€ 86,40"},
                    {"label": "Account", "value": iban},
                    {"label": "Reference", "value": "2026-11-0412"},
                ],
                "draft": "Hi Sanne, a small nudge about invoice 2026-031.",
                "draft_to": "sanne@example.com",
                "done_words": "I've paid it",
                "open_words": "Read the draft",
            },
        },
        "the mail asks",
    )
    assert done.result is not None
    card = f"todo:{done.result['todo_id']}"
    with site.instance.store.session() as session:
        before = session.actions(limit=500)
    detail = CardDetail.model_validate(app.get(f"/api/today/cards/{card}").json())
    assert detail.card.open_label == "Read the draft"
    assert detail.card.done_label == "I've paid it" and detail.card.stamp == "paid"
    assert detail.body == "I wrote a short reminder. I never send mail."
    assert [c.key for c in detail.copy_values] == ["Amount", "Account", "Reference"]
    assert [s.text for s in detail.steps] == ["Read the draft.", "Send it from your own mail app."]
    assert detail.draft is not None and detail.draft.to == "sanne@example.com"
    with site.instance.store.session() as session:
        assert session.actions(limit=500) == before


@pytest.mark.spec("BRF-018.a")
def test_a_proposal_card_sends_a_code_and_facts(site: Site, app: Any) -> None:
    done = site.instance.assistant.request(
        "todo.create", home(site), {"title": "Pay the rent"}, "a letter", propose=True
    )
    today = Today.model_validate(app.get("/api/today").json())
    card = next(c for c in today.cards if c.id == f"action:{done.action_id}")
    assert card.proposal is not None
    assert (card.proposal.code, card.proposal.facts) == ("make_card", {"title": "Pay the rent"})


@pytest.mark.spec("BRF-018.c")
def test_changing_or_dropping_a_rule_shows_the_rule(site: Site, app: Any) -> None:
    now, then = "I file invoices under Home.", "I file invoices under Business."
    rule = site.instance.scopes.add_rule("alex", home(site), now)
    ids: list[int] = []
    for op, text in ((mu.CHANGE_RULE, then), (mu.REMOVE_RULE, "")):
        with site.instance.store.session() as session:
            pid = session.add_proposal(
                home(site), op, rule, text, "You moved two invoices.", (), 900, "call-1", 0,
                site.instance.attribution("assistant"),
            )  # fmt: skip
        done = site.instance.assistant.request(
            "memory.change", home(site), {"proposal_id": pid}, "You moved two invoices."
        )
        assert done.action_id is not None
        ids.append(done.action_id)
    today = Today.model_validate(app.get("/api/today").json())
    facts = {c.id: c.proposal.facts for c in today.cards if c.proposal}
    area = site.instance.scopes.scope(home(site)).name
    assert facts[f"action:{ids[0]}"] == {
        "case": "change_rule",
        "text": then,
        "old": now,
        "area": area,
    }
    assert facts[f"action:{ids[1]}"] == {"case": "remove_rule", "text": now, "area": area}


def test_a_sensitive_fact_stays_off_the_card(site: Site, app: Any) -> None:
    secret = f"The savings account is {make_iban('FAKE', '0123456789')}"
    fact = site.instance.scopes.add_fact("alex", home(site), secret)
    with site.instance.store.session() as session:
        pid = session.add_proposal(
            home(site), mu.REMOVE_FACT, fact, "", "It is old.", (), 900, "call-1", 0,
            site.instance.attribution("assistant"),
        )  # fmt: skip
    site.instance.assistant.request("memory.change", home(site), {"proposal_id": pid}, "It is old.")
    assert "savings account" not in app.get("/api/today").text


def test_steps_and_choices_through_the_api(site: Site, app: Any) -> None:
    found = site.instance.todos.add("alex", home(site), "Confirm the newsletter subscription")
    card = f"todo:{found}"
    detail = CardDetail.model_validate(app.get(f"/api/today/cards/{card}").json())
    assert detail.writes_how and detail.steps == []
    assert detail.choices is not None and not detail.choices.from_mail
    wrote = post(app, f"/api/today/cards/{card}/how")
    assert wrote.status_code == 200 and wrote.json()["written"] is False
    changed = post(app, f"/api/today/cards/{card}/change", {"what": "how", "value": "Do it now"})
    assert changed.status_code == 200, changed.text
    undo = changed.json()["undo"]
    assert undo["what"] == "forget"
    assert post(app, f"/api/today/cards/{card}/change", undo).status_code == 200
    refused = post(app, f"/api/today/cards/{card}/change", {"what": "mute"})
    assert refused.status_code == 422
