"""Facts, rules, sensitivity, ``memory.update`` and its proposals.

MEM-008.a, MEM-002.a, MEM-004.b, MEM-005.a/b, MEM-014.b/c, MEM-007.a/b/c.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from autodo.core.assistant.today import Card
from autodo.ports.assistant import State
from autodo.ports.scopes import Outcome, Source
from autodo.scopes import LOW_CONFIDENCE, ActionRefused
from tests.fixtures.llm import Rig
from tests.fixtures.scopes import episode, events, line, svc
from tests.unit.test_llm_redaction import make_iban

RULE = "Invoices from example.com belong to Example BV"


def proposals(*items: dict[str, Any], confidence: float = 0.9) -> dict[str, Any]:
    return {"proposals": list(items), "confidence": confidence}


@pytest.mark.spec("MEM-008.a")
def test_a_user_adds_a_fact(rig: Rig) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    item_id = s.add_fact("alex", bv.id, "Accountant is Example Accountants")
    [fact] = s.memory(bv.id).facts
    assert fact.item_id == item_id
    assert (fact.scope_id, fact.anchor_kind, fact.anchor_id) == (bv.id, "scope", bv.id)
    assert fact.source == Source.USER
    assert fact.confidence_pm == 1000
    assert not fact.sensitive
    latest = events(rig)[0]
    assert latest.actor == "user:alex"
    assert line(latest) == "fact.added area=Example BV fact=Accountant is Example Accountants"


@pytest.mark.spec("MEM-002.a")
def test_a_user_adds_a_rule(rig: Rig) -> None:
    s = svc(rig)
    household = s.default_area()
    s.add_rule("alex", household.id, RULE)
    [rule] = s.memory(household.id).rules
    assert (rule.text, rule.scope_id, rule.source) == (RULE, household.id, Source.USER)
    assert f"- {RULE}" in s.context(household.id).text


@pytest.mark.spec("MEM-004.b")
def test_identifiers_make_a_fact_sensitive(rig: Rig) -> None:
    s = svc(rig)
    household = s.default_area()
    item_id = s.add_fact(
        "alex", household.id, f"The savings account is {make_iban('FAKE', '0123456789')}"
    )
    fact = s.memory(household.id).facts[0]
    assert fact.item_id == item_id and fact.sensitive
    assert "savings account" not in s.context(household.id).text
    assert line(events(rig)[0]) == "fact.added_sensitive_area area=Household"


def _with_proposal(rig: Rig) -> tuple[int, Any]:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    seen = [episode(rig, bv.id), episode(rig, bv.id)]
    local = rig.model(
        "local-a",
        proposals(
            {
                "op": "add_rule",
                "text": RULE,
                "reason": "alex moved invoices here",
                "episode_ids": seen,
            }
        ),
    )
    rig.add("local-a", "local")
    return bv.id, local


@pytest.mark.spec("MEM-005.a")
def test_proposals_wait_for_a_user(rig: Rig) -> None:
    bv, local = _with_proposal(rig)
    outcome = rig.instance.run_job("memory-update")
    assert outcome.message == "1 proposal from 1 scope"
    view = svc(rig).memory(bv)
    [row] = view.proposals
    assert (row.proposal.op, row.proposal.text) == ("add_rule", RULE)
    assert row.proposal.reason == "alex moved invoices here"
    assert row.proposal.episode_ids == (1, 2)
    assert view.rules == []
    sent = json.loads(local.received[0].input_json)
    assert [e["id"] for e in sent["episodes"]] == [1, 2]


@pytest.mark.spec("MEM-016.a")
@pytest.mark.parametrize("op", ["add_rule", "change_rule"])
def test_one_correction_is_no_rule(rig: Rig, op: str) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    rule = s.add_rule("alex", bv.id, "Invoices belong here")
    first = episode(rig, bv.id)
    rig.model(
        "local-a",
        proposals(
            {
                "op": op,
                "target_id": rule if op == "change_rule" else None,
                "text": RULE,
                "reason": "You moved one invoice",
                "episode_ids": [first, first],
            }
        ),
    )
    rig.add("local-a", "local")
    rig.instance.run_job("memory-update")
    assert s.memory(bv.id).proposals == []
    assert not [c for c in rig.instance.today.report().cards if c.proposal]


def _answered(rig: Rig, area: int, title: str, answer: int | None) -> int:
    """The episode of a mail whose area question got ``answer``; ``None`` dropped it."""
    s = svc(rig)
    item = s.add_item("user:alex", area, "mail", title, "user")
    with rig.instance.store.session() as session:
        session.place_item(item, area, "user:alex", LOW_CONFIDENCE)
    rig.instance.mail.answer_area("alex", item, answer)
    return s.memory(area).episodes[0].id


@pytest.mark.spec("MEM-017.a")
def test_an_area_answer_supports_only_a_rule_that_names_the_area(rig: Rig) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    seen = [_answered(rig, bv.id, f"Security notice {n}", bv.id) for n in (1, 2)]
    right = "I put security notices in Example BV."
    rig.model(
        "local-a",
        proposals(
            *(
                {"op": "add_rule", "text": text, "reason": "You said so", "episode_ids": seen}
                for text in ("I put security notices in For reading.", right)
            )
        ),
    )
    rig.add("local-a", "local")
    rig.instance.run_job("memory-update")
    assert [p.proposal.text for p in s.memory(bv.id).proposals] == [right]


@pytest.mark.spec("MEM-017.b")
def test_a_dropped_area_question_teaches_nothing(rig: Rig) -> None:
    bv = svc(rig).add_scope("alex", "Example BV")
    _answered(rig, bv.id, "Security notice", None)
    local = rig.model("local-a", proposals())
    rig.add("local-a", "local")
    outcome = rig.instance.run_job("memory-update")
    assert outcome.message == "nothing to do: no scope has new episodes"
    assert local.received == []


@pytest.mark.spec("LNG-015.b")
def test_a_rule_in_the_wrong_language_is_not_asked(rig: Rig) -> None:
    rig.instance.set_language("alex", "nl")
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    seen = [episode(rig, bv.id), episode(rig, bv.id)]

    def said(language: str, text: str) -> dict[str, Any]:
        rule = {"op": "add_rule", "text": text, "reason": "-", "episode_ids": seen}
        return {"language": language, **proposals(rule)}

    dutch = "Ik zet facturen van Example Shop bij Example BV."
    local = rig.model("local-a", said("en", RULE), said("nl", dutch))
    rig.add("local-a", "local")
    assert "1 waiting" in rig.instance.run_job("memory-update").message
    assert len(local.received) == 1
    assert s.memory(bv.id).proposals == []
    rig.instance.run_job("memory-update")
    assert [p.proposal.text for p in s.memory(bv.id).proposals] == [dutch]


@pytest.mark.spec("LNG-015.c")
def test_a_rule_begun_in_english_is_not_asked_in_dutch(rig: Rig) -> None:
    rig.instance.set_language("alex", "nl")
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    seen = [episode(rig, bv.id), episode(rig, bv.id)]

    def said(text: str) -> dict[str, Any]:
        rule = {"op": "add_rule", "text": text, "reason": "Je borg ze op.", "episode_ids": seen}
        return {"language": "nl", **proposals(rule)}

    dutch = "Ik berg meldingen van Example Shop op."
    local = rig.model("local-a", said("I put meldingen van Example Shop opgeborgen."), said(dutch))
    rig.add("local-a", "local")
    assert "1 waiting" in rig.instance.run_job("memory-update").message
    assert s.memory(bv.id).proposals == []
    rig.instance.run_job("memory-update")
    assert [p.proposal.text for p in s.memory(bv.id).proposals] == [dutch]
    for request in local.received:
        assert "`Ik berg nieuwsbrieven" in request.instructions
        assert "`I put" not in request.instructions


@pytest.mark.spec("MEM-018.a")
def test_a_doubted_rule_is_not_asked(rig: Rig) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    seen = [episode(rig, bv.id), episode(rig, bv.id)]

    def rule(text: str, sure: bool, confidence: float) -> dict[str, Any]:
        found = {"op": "add_rule", "text": text, "reason": "Seen", "episode_ids": seen}
        return {**found, "sure": sure, "confidence": confidence}

    rig.model(
        "local-a",
        proposals(rule("Doubted", False, 0.9), rule("Low", True, 0.6), rule(RULE, True, 0.9)),
    )
    rig.add("local-a", "local")
    message = rig.instance.run_job("memory-update").message
    assert message == "1 proposal from 1 scope, 2 invalid proposals dropped"
    assert [p.proposal.text for p in s.memory(bv.id).proposals] == [RULE]
    assert len([c for c in rig.instance.today.report().cards if c.proposal]) == 1


def _card(rig: Rig) -> Card:
    [card] = [c for c in rig.instance.today.report().cards if c.proposal]
    return card


@pytest.mark.spec("ACT-023.a")
def test_not_now_teaches_nothing(rig: Rig) -> None:
    bv, _ = _with_proposal(rig)
    rig.instance.run_job("memory-update")
    s = svc(rig)
    before = s.memory(bv).episodes
    card = _card(rig)
    rig.instance.today.answer("alex", card.id, "not_now")
    action = rig.instance.assistant.action(int(card.id.partition(":")[2]))
    assert action.state is State.DISMISSED
    assert any(
        e.actor == "user:alex" and line(e).startswith("action.dismissed") for e in events(rig)
    )
    assert s.memory(bv).episodes == before
    outcome = rig.instance.run_job("memory-update")
    assert outcome.message == "nothing to do: no scope has new episodes"


@pytest.mark.spec("BRF-031.a")
def test_not_now_and_undo(rig: Rig) -> None:
    bv, _ = _with_proposal(rig)
    rig.instance.run_job("memory-update")
    s, today = svc(rig), rig.instance.today
    card = _card(rig)
    assert [a.id for a in card.answers] == ["yes", "not_now"] and not card.can_drop
    today.answer("alex", card.id, "not_now")
    assert not [c for c in today.report().cards if c.proposal]
    assert s.memory(bv).proposals == [] and s.memory(bv).rules == []
    today.undo("alex", card.id)
    assert _card(rig).id == card.id
    today.answer("alex", card.id, "yes")
    assert [r.text for r in s.memory(bv).rules] == [RULE]


@pytest.mark.spec("BRF-031.c")
@pytest.mark.parametrize("op", ["add_fact", "remove_rule"])
def test_other_proposals_keep_their_no(rig: Rig, op: str) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    rule = s.add_rule("alex", bv.id, "Invoices belong here")
    found = {"op": op, "text": "You shop at Example Shop", "reason": "Seen"}
    target = rule if op == "remove_rule" else None
    ids = [episode(rig, bv.id)]
    rig.model("local-a", proposals({**found, "target_id": target, "episode_ids": ids}))
    rig.add("local-a", "local")
    rig.instance.run_job("memory-update")
    card = _card(rig)
    assert [a.id for a in card.answers] == ["yes", "no"]
    # A no that is taken back can still be answered with yes (BRF-011).
    rig.instance.today.answer("alex", card.id, "no")
    rig.instance.today.undo("alex", card.id)
    rig.instance.today.answer("alex", card.id, "yes")
    assert not [c for c in rig.instance.today.report().cards if c.proposal]


@pytest.mark.spec("MEM-005.b")
def test_no_new_episodes_no_call(rig: Rig) -> None:
    bv, local = _with_proposal(rig)
    rig.instance.run_job("memory-update")
    local.received.clear()
    outcome = rig.instance.run_job("memory-update")
    assert outcome.message == "nothing to do: no scope has new episodes"
    assert local.received == []
    assert bv


def test_a_waiting_call_is_retried(rig: Rig) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    episode(rig, bv.id)
    assert "1 waiting" in rig.instance.run_job("memory-update").message
    rig.model("local-a", proposals())
    rig.add("local-a", "local")
    assert rig.instance.run_job("memory-update").message == "0 proposals from 1 scope"


@pytest.mark.spec("MEM-007.a")
def test_accepting_applies_the_proposal(rig: Rig) -> None:
    bv, _ = _with_proposal(rig)
    rig.instance.run_job("memory-update")
    s = svc(rig)
    proposal = s.memory(bv).proposals[0].proposal
    s.accept("alex", proposal.id)
    view = s.memory(bv)
    [rule] = view.rules
    assert (rule.text, rule.source, rule.proposal_id) == (RULE, Source.MEMORY_UPDATE, proposal.id)
    assert view.proposals == []
    assert view.episodes[0].outcome is Outcome.APPROVED
    latest = events(rig)[0]
    assert (latest.actor, line(latest)) == (
        "user:alex",
        f"proposal.accepted op=add_rule text={RULE}",
    )


@pytest.mark.spec("MEM-007.b")
def test_rejecting_records_why(rig: Rig) -> None:
    bv, _ = _with_proposal(rig)
    rig.instance.run_job("memory-update")
    s = svc(rig)
    proposal = s.memory(bv).proposals[0].proposal
    s.reject("alex", proposal.id)
    view = s.memory(bv)
    assert view.rules == [] and view.facts == [] and view.proposals == []
    assert view.episodes[0].outcome is Outcome.REJECTED
    assert str(proposal.id) in view.episodes[0].what


@pytest.mark.spec("MEM-007.c")
def test_stale_proposals_cannot_be_accepted(rig: Rig) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    fact = s.add_fact("alex", bv.id, "The accountant is Example Accountants")
    first = episode(rig, bv.id)
    rig.model(
        "local-a",
        proposals(
            {
                "op": "change_fact",
                "target_id": fact,
                "text": "The accountant is Other Accountants",
                "reason": "A new accountant",
                "episode_ids": [first],
            }
        ),
    )
    rig.add("local-a", "local")
    rig.instance.run_job("memory-update")
    s.delete("alex", fact)
    [row] = s.memory(bv.id).proposals
    assert row.stale
    with pytest.raises(ActionRefused, match="stale"):
        s.accept("alex", row.proposal.id)
    s.reject("alex", row.proposal.id)
    assert s.memory(bv.id).proposals == []


@pytest.mark.spec("MEM-014.b")
def test_correcting_the_assistants_memory(rig: Rig) -> None:
    bv, local = _with_proposal(rig)
    local.answers[:] = [
        proposals(
            {
                "op": "add_fact",
                "text": "The accountant is Example Accountants",
                "reason": "Seen",
                "episode_ids": [1],
            }
        )
    ]
    rig.instance.run_job("memory-update")
    s = svc(rig)
    s.accept("alex", s.memory(bv).proposals[0].proposal.id)
    fact = s.memory(bv).facts[0]
    assert fact.source == Source.MEMORY_UPDATE
    s.edit_text("alex", fact.item_id, "The accountant is Other Accountants")
    assert s.memory(bv).facts[0].text == "The accountant is Other Accountants"
    assert (
        "fact.changed old=The accountant is Example Accountants "
        "text=The accountant is Other Accountants"
    ) in [line(e) for e in events(rig)]
    assert s.memory(bv).episodes[0].outcome is Outcome.CORRECTED


@pytest.mark.spec("MEM-014.c")
def test_delete(rig: Rig) -> None:
    s = svc(rig)
    household = s.default_area()
    keep = s.add_fact("alex", household.id, "The house number is 4")
    gone = s.add_fact("alex", household.id, "Bin day is Tuesday")
    s.delete("alex", gone)
    assert "The house number is 4" in s.context(household.id).text
    assert [f.item_id for f in s.memory(household.id).facts] == [keep]
    assert "Bin day is Tuesday" not in s.context(household.id).text
