"""Placing and triaging new mail, and the end state of each category (mail/triage).

MTR-001.a/b, MTR-002.a, MTR-003.b, MTR-004.a/b, MTR-005.a/b/c, MTR-006.a/b/c/d, MTR-008.a,
MTR-009.a, MTR-015.b/c.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest

from autodo.core.assistant.today import Card
from autodo.core.jobs import JobStatus
from autodo.core.llm.evals import packaged_eval_set
from autodo.mail import ActionRefused
from autodo.ports.assistant import State
from tests.fixtures.triage import LABEL, MARK_READ, MOVE, Triaged, triaged


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        yield made


def _requests(t: Triaged) -> int:
    return len(t.rig.factory.models["local-a"].received)


def _triage(t: Triaged, subject: str):
    found = t.instance.mail.view(t.mail(subject).item_id).triage
    assert found is not None
    return found


# ── placing and triaging (MTR-001, MTR-002) ─────────────────────────────────
@pytest.mark.spec("MTR-001.a")
def test_a_new_mail_is_placed_and_triaged(t: Triaged) -> None:
    t.add(tidy=False)
    t.places["Quote"] = t.bv
    t.decisions["Quote"] = ("action", 0.9, "asks for a signed quote")
    t.deliver("Quote")
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    mail = t.mail("Quote")
    assert mail.scope_id == t.bv
    found = _triage(t, "Quote")
    assert (found.category, found.reason, found.review) == (
        "action",
        "asks for a signed quote",
        None,
    )
    assert found.model == "local-a"
    (request,) = t.triage_requests
    assert "Dutch BV, quarterly BTW" in request["scope_context"]
    assert "Family of four" not in request["scope_context"]


@pytest.mark.spec("MTR-001.b")
def test_a_mail_is_triaged_once(t: Triaged) -> None:
    t.server.add_folder("Sent", "\\Sent")
    t.add(tidy=False, sent=True)
    t.deliver("Once")
    t.sweep()
    asked = _requests(t)
    assert asked == 2  # scope.assign and mail.triage
    t.sweep()
    t.deliver("Once", "Sent")
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    assert _requests(t) == asked
    assert len(t.triage_requests) == 1


@pytest.mark.spec("MTR-002.a")
def test_the_models_get_the_summary_only(t: Triaged) -> None:
    t.add(tidy=False)
    html = "<html><body><img src='https://tracker.example.com/p.gif'><p>Hi</p></body></html>"
    text = "a" * 2000 + "BEYOND" + "b" * 2994
    content = b"%PDF-1.4 synthetic-attachment-bytes"
    t.deliver(
        "Summary",
        text=text,
        html=html,
        attachments=(("invoice-2027-001.pdf", "application/pdf", content),),
    )
    t.sweep()
    (request,) = t.triage_requests
    mail = request["mail"]
    assert mail["text"] == "a" * 2000
    assert mail["attachments"] == [{"name": "invoice-2027-001.pdf", "type": "application/pdf"}]
    sent = "\n".join(r.input_json for r in t.rig.factory.models["local-a"].received)
    # scope.assign, mail.triage, the archive's first folders (ARC-007) and filing the PDF
    # (MTR-011): none gets more than the summary
    assert len(t.rig.factory.models["local-a"].received) == 4
    for absent in ("BEYOND", "<img", "<html", "tracker.example.com", "synthetic-attachment"):
        assert absent not in sent
    assert "invoice-2027-001.pdf" in sent


# ── the workload's eval set (MTR-003) ───────────────────────────────────────
@pytest.mark.spec("MTR-003.b")
def test_the_eval_set_covers_every_category(t: Triaged) -> None:
    cases = packaged_eval_set("mail.triage")
    assert cases is not None
    for category in ("noise", "fyi", "action", "document"):
        assert sum(c.expect == {"category": category} for c in cases) >= 3
    text = json.dumps([c.input for c in cases])
    assert "@example.com" in text


# ── unsure or waiting (MTR-004) ─────────────────────────────────────────────
@pytest.mark.spec("MTR-004.a")
def test_low_confidence_changes_nothing(t: Triaged) -> None:
    t.add()
    t.levels("act_with_undo")
    t.decisions["Unsure"] = ("noise", 0.5, "maybe a newsletter")
    t.deliver("Unsure")
    t.sweep()
    found = _triage(t, "Unsure")
    assert (found.category, found.review) == (None, "low confidence")
    assert t.actions("Unsure") == []
    assert t.flags("INBOX", "Unsure") == set()
    assert t.writes() == []
    rows, _ = t.instance.mail.mails(None, None, 0, "review")
    assert [m.subject for m in rows] == ["Unsure"]


@pytest.mark.spec("MTR-004.b")
def test_waiting_for_a_model_then_triaged(t: Triaged) -> None:
    t.add(tidy=False)
    chosen = t.rig.pause()
    t.deliver("Later")
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED and "1 waiting for triage" in text, text
    found = _triage(t, "Later")
    assert found.category is None and found.review
    assert t.mail("Later").item_id in {
        m.item_id for m in t.instance.mail.mails(None, None, 0, "review")[0]
    }
    t.rig.resume(chosen)
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED and "1 triaged" in text, text
    found = _triage(t, "Later")
    assert (found.category, found.review) == ("fyi", None)


# ── which mail (MTR-005) ────────────────────────────────────────────────────
@pytest.mark.spec("MTR-005.a")
def test_sent_mail_is_only_placed(t: Triaged) -> None:
    t.server.add_folder("Sent", "\\Sent")
    t.add(sent=True)
    t.places["Sent only"] = t.bv
    t.deliver("Sent only", "Sent")
    t.sweep()
    assert t.mail("Sent only").scope_id == t.bv
    assert t.triage_requests == []
    found = _triage(t, "Sent only")
    assert found.category is None and found.review is None and found.state == "done"
    assert t.actions("Sent only") == []


@pytest.mark.spec("MTR-005.b")
def test_backfill_is_tidied_only_when_asked(t: Triaged) -> None:
    now = t.instance.clock()
    for i in range(12):
        t.deliver(f"Recent {i}", internal_date=now - timedelta(days=5))
    for i in range(3):
        t.deliver(f"Older {i}", internal_date=now - timedelta(days=20))
    c = t.add()
    mail = t.instance.mail
    mail.confirm_backfill("alex", c.id, "10")
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED and "12 new, 12 triaged" in text, text
    mail.confirm_backfill("alex", c.id, "30", tidy=True)
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED and "3 new, 3 triaged" in text, text
    for i in range(12):
        assert _triage(t, f"Recent {i}").category == "fyi"
        assert t.actions(f"Recent {i}") == []
    for i in range(3):
        tools = sorted(a.tool for a in t.actions(f"Older {i}"))
        assert tools == [LABEL, MARK_READ, MOVE]


@pytest.mark.spec("MTR-005.c")
def test_at_most_fifty_per_run(t: Triaged) -> None:
    t.add(tidy=False)
    now = t.instance.clock()
    for i in range(70):
        t.deliver(f"Bulk {i:02d}", internal_date=now - timedelta(hours=70 - i))
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    assert "70 new, 50 triaged, 20 waiting for triage" in text
    assert t.instance.mail.mails(None, None, 0)[1] == 70
    for i in range(70):
        assert (_triage(t, f"Bulk {i:02d}").category is not None) == (i < 50)
    status, text = t.sweep()
    assert "20 triaged" in text and "waiting for triage" not in text, text
    assert all(_triage(t, f"Bulk {i:02d}").category == "fyi" for i in range(70))


# ── the end state of each category (MTR-006) ───────────────────────────────
@pytest.mark.spec("MTR-006.a")
def test_noise_is_read_and_moved(t: Triaged) -> None:
    t.add()
    t.level(MARK_READ, "act_with_undo")
    t.level(MOVE, "act_with_undo")
    t.decisions["Sale"] = ("noise", 0.95, "a shop newsletter")
    t.deliver("Sale")
    t.sweep()
    assert t.server.message("INBOX", "Sale") is None
    assert "\\Seen" in t.flags("Noise", "Sale")
    actions = t.actions("Sale")
    assert sorted(a.tool for a in actions) == [MARK_READ, MOVE]
    assert all(a.state is State.APPLIED for a in actions)
    assert all(a.reason == "a shop newsletter" for a in actions)


@pytest.mark.spec("MTR-006.b")
def test_fyi_and_document_are_proposed(t: Triaged) -> None:
    t.add()
    t.decisions["Closed"] = ("fyi", 0.9, "school closed")
    t.decisions["Invoice"] = ("document", 0.9, "an invoice")
    t.deliver("Closed")
    t.deliver("Invoice")
    t.sweep()

    def proposed(subject: str) -> list[tuple[str, str]]:
        found = t.actions(subject)
        assert all(a.state is State.PROPOSED for a in found)
        return sorted(
            (a.tool, str(a.inputs.get("label") or a.inputs.get("to") or "")) for a in found
        )

    assert proposed("Closed") == [(LABEL, "Household"), (MARK_READ, ""), (MOVE, "completed")]
    assert proposed("Invoice") == [
        (LABEL, "Document"),
        (LABEL, "Household"),
        (MARK_READ, ""),
        (MOVE, "completed"),
    ]
    assert t.writes() == []


@pytest.mark.spec("MTR-006.c")
def test_action_mail_stays_in_the_inbox(t: Triaged) -> None:
    t.add()
    t.levels("act_with_undo", t.bv)
    t.places["Sign"] = t.bv
    t.decisions["Sign"] = ("action", 0.9, "asks for a signature")
    t.deliver("Sign")
    t.sweep()
    assert t.flags("INBOX", "Sign") == {"Example_BV", "Action"}
    assert t.server.message("Archive", "Sign") is None


@pytest.mark.spec("MTR-006.d")
def test_mailbox_actions_off(t: Triaged) -> None:
    t.add(tidy=False)
    t.levels("act_with_undo")
    t.decisions["Off"] = ("noise", 0.9, "noise")
    t.deliver("Off")
    t.sweep()
    assert _triage(t, "Off").category == "noise"
    assert t.actions("Off") == []
    assert t.writes() == []


# ── correcting (MTR-008) ────────────────────────────────────────────────────
@pytest.mark.spec("MTR-008.a")
def test_correcting_the_category(t: Triaged) -> None:
    t.add()
    t.decisions["Misread"] = ("noise", 0.9, "looks like a newsletter")
    t.deliver("Misread")
    t.sweep()
    before = t.actions("Misread")
    assert sorted(a.tool for a in before) == [MARK_READ, MOVE]
    item_id = t.mail("Misread").item_id
    call_id = _triage(t, "Misread").call_id
    assert call_id is not None
    t.instance.mail.set_category("alex", item_id, "action")
    after = {a.id: a for a in t.actions("Misread")}
    assert all(after[a.id].state is State.REJECTED for a in before)
    new = [a for a in after.values() if a.id not in {b.id for b in before}]
    assert sorted(str(a.inputs.get("label")) for a in new) == ["Action", "Household"]
    assert all(a.state is State.PROPOSED and a.tool == LABEL for a in new)
    assert _triage(t, "Misread").category == "action"
    assert {a.reason for a in new} == {"You said this mail has something to do."}
    [example] = t.instance.tuning.examples(t.household, "mail.triage")
    assert example.value == "action" and example.item_id == item_id
    assert example.fields["subject"] == "Misread"
    assert example.fields["from"] == t.mail("Misread").sender


@pytest.mark.spec("MEM-016.b")
def test_a_corrected_mail_in_everyday_words(t: Triaged) -> None:
    t.add()
    t.decisions["App added"] = ("fyi", 0.3, "a notice")
    t.deliver("App added")
    t.sweep()
    t.instance.mail.set_category("alex", t.mail("App added").item_id, "noise")
    t.instance.run_job("memory-update")
    [request] = t.memory_requests
    [said] = [json.dumps(e) for e in request["episodes"] if "App added" in e["what"]]
    assert "the person does not need it" in said and "Already learned" in said
    assert "noise" not in said and "needs review" not in said


def _learned(t: Triaged, op: str, text: str) -> tuple[int, list[Card]]:
    """What Today asks after two corrections of one mail, from which ``op`` is learned."""
    t.add()
    t.learns = (op, text)
    t.deliver("Spring sale")
    t.sweep()
    item_id = t.mail("Spring sale").item_id
    t.instance.mail.set_category("alex", item_id, "action")
    t.instance.mail.set_category("alex", item_id, "noise")
    t.instance.run_job("memory-update")
    asked = [
        c
        for c in t.instance.today.report().cards
        if c.proposal is not None and c.proposal.code == "memory_change"
    ]
    return item_id, asked


@pytest.mark.spec("BRF-018.d")
def test_what_was_learned_from_one_mail_links_to_it(t: Triaged) -> None:
    item_id, [card] = _learned(t, "add_fact", "You shop at Example Shop")
    assert card.goes_to == ("mail", str(item_id))


@pytest.mark.spec("MEM-016.a")
def test_two_corrections_of_one_mail_are_no_rule(t: Triaged) -> None:
    _, asked = _learned(t, "add_rule", "I put newsletters from Example Shop away.")
    assert len(t.memory_requests) == 1 and asked == []


# ── tuning (MTR-015) ────────────────────────────────────────────────────────
@pytest.mark.spec("MTR-015.b")
def test_a_strict_noise_bar(t: Triaged) -> None:
    t.add()
    t.decisions["Weekly deals"] = ("noise", 0.85, "a newsletter")
    t.deliver("Weekly deals", sender="news@shop.example")
    t.sweep()
    found = _triage(t, "Weekly deals")
    assert (found.category, found.reason, found.answered) == (
        "fyi",
        "I'm not sure this mail can go unread.",
        "noise",
    )
    labels = sorted(
        str(a.inputs.get("label")) for a in t.actions("Weekly deals") if a.tool == LABEL
    )
    tools = sorted(a.tool for a in t.actions("Weekly deals"))
    assert labels == ["Household"]
    assert tools == sorted([LABEL, MARK_READ, MOVE])
    assert [a.inputs.get("to") for a in t.actions("Weekly deals") if a.tool == MOVE] == [
        "completed"
    ]
    request = t.triage_requests[-1]
    assert "Answer noise only when you are sure; otherwise answer fyi." in request["guidance"]


@pytest.mark.spec("MTR-015.c")
def test_a_balanced_action_bar_in_dutch(t: Triaged) -> None:
    t.add()
    t.instance.set_language("alex", "nl")
    t.decisions["Container stopped"] = ("action", 0.75, "a notice")
    t.deliver("Container stopped", sender="nas@home.example")
    t.sweep()
    found = _triage(t, "Container stopped")
    assert (found.category, found.reason, found.answered) == (
        "fyi",
        "Ik weet niet zeker of deze mail iets van je vraagt.",
        "action",
    )


# ── the run message (MTR-009) ───────────────────────────────────────────────
@pytest.mark.spec("MTR-009.a")
def test_counts_in_the_run_message(t: Triaged) -> None:
    t.add()
    t.level(MARK_READ, "act_with_undo")
    t.decisions["Promo 1"] = ("noise", 0.9, "promotion")
    t.decisions["Promo 2"] = ("noise", 0.9, "promotion")
    t.deliver("Promo 1")
    t.deliver("Promo 2")
    assert t.sweep() == (
        JobStatus.SUCCEEDED,
        "imap-test: 2 new, 2 triaged, 2 actions applied, 2 proposed",
    )


# ── the answer nothing, and Undo (MTR-047) ──────────────────────────────────
@pytest.mark.spec("MTR-047.a")
def test_answer_nothing_and_undo(t: Triaged) -> None:
    bike = "Your bike is ready"
    t.add()
    t.decisions[bike] = ("noise", 0.5, "maybe a notice")
    t.deliver(bike)
    t.sweep()
    t.level(MOVE, "act_with_undo")
    item_id = t.mail(bike).item_id
    mail = t.instance.mail
    before = _triage(t, bike)
    assert before.category is None and before.review == "low confidence"

    undo = mail.answer_nothing("alex", item_id)
    assert _triage(t, bike).category == "noise"
    assert mail.shelved(item_id).folder is None
    [example] = t.instance.tuning.examples(t.household, "mail.triage")
    assert (example.item_id, example.value) == (item_id, "noise")
    assert t.server.message("Noise", bike) is not None
    with pytest.raises(ActionRefused):
        mail.answer_nothing("alex", item_id)

    mail.always_away_undo("alex", item_id, undo)
    after = _triage(t, bike)
    assert (after.category, after.review, after.reason) == (None, before.review, before.reason)
    assert (after.extract, after.file) == (before.extract, before.file)
    assert mail.shelved(item_id).folder == "needs_you"
    assert f"mail:{item_id}" in [c.id for c in t.instance.today.cards(only_view=False)]
    assert t.instance.tuning.examples(t.household, "mail.triage") == []
    assert t.server.message("Noise", bike) is None
    assert t.server.message("INBOX", bike) is not None


# ── always put mail like this away (MTR-044) ───────────────────────────────
@pytest.mark.spec("MTR-044.a")
def test_always_put_mail_like_this_away_and_undo(t: Triaged) -> None:
    t.add()
    t.decisions["Weekly letter, group 5"] = ("fyi", 0.9, "a school letter")
    t.deliver("Weekly letter, group 5")
    t.sweep()
    t.level(MOVE, "act_with_undo")
    item_id = t.mail("Weekly letter, group 5").item_id
    mail = t.instance.mail
    assert mail.shelved(item_id).folder == "for_reading"
    assert t.instance.tuning.examples(t.household, "mail.triage") == []
    assert t.server.message("INBOX", "Weekly letter, group 5") is not None

    undo = mail.always_away("alex", item_id)
    assert _triage(t, "Weekly letter, group 5").category == "noise"
    assert mail.shelved(item_id).folder is None
    with t.instance.store.session() as session:
        episodes = session.episodes([t.household], 0, 50)
    assert any(e.item_id == item_id and e.outcome.value == "corrected" for e in episodes)
    [example] = t.instance.tuning.examples(t.household, "mail.triage")
    assert (example.item_id, example.value) == (item_id, "noise")
    assert t.server.message("INBOX", "Weekly letter, group 5") is None
    assert t.server.message("Noise", "Weekly letter, group 5") is not None

    mail.always_away_undo("alex", item_id, undo)
    assert _triage(t, "Weekly letter, group 5").category == "fyi"
    assert mail.shelved(item_id).folder == "for_reading"
    assert t.instance.tuning.examples(t.household, "mail.triage") == []
    assert t.server.message("Noise", "Weekly letter, group 5") is None
    undone = [a for a in t.actions("Weekly letter, group 5") if a.id not in undo.before]
    assert [a.state for a in undone if a.inputs.get("to") == "noise"] == [State.UNDONE]
