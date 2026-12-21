"""After triage: todos from action mail, filing, completing and corrections (mail/triage).

MTR-008.a (episode), MTR-010.a/b/c, MTR-011.a/b/d, MTR-012.a, MTR-013.a.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.archive.fields import FILE, FILED_FROM
from autodo.core.jobs import JobStatus
from autodo.ports.assistant import State
from autodo.ports.scopes import Outcome
from autodo.ports.todos import TodoState
from tests.fixtures.followups import episodes, invoice_pdf
from tests.fixtures.imap_server import Message
from tests.fixtures.triage import MARK_READ, MOVE, Triaged, triaged

ROOF = "Quote for the new roof"
PDF = "application/pdf"
CREATE = "todo.create"


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        yield made


def _roof(t: Triaged, confidence: float = 0.9) -> None:
    t.decisions[ROOF] = ("action", 0.9, "asks for a signed quote")
    t.todos[ROOF] = ([("Sign and return the quote", "2027-02-15")], confidence)
    t.deliver(ROOF)


def _move(t: Triaged, subject: str, source: str, target: str) -> Message:
    """A user moves a mail in another mail app: it leaves ``source`` and gets a new UID."""
    found = t.server.message(source, subject)
    assert found is not None
    t.server.folders[source].messages.remove(found)
    return t.server.deliver(found.raw, target, flags=tuple(found.flags), email_id=found.email_id)


# ── todos from action mail (MTR-010) ────────────────────────────────────────
@pytest.mark.spec("MTR-010.a")
def test_an_action_mail_gets_a_todo(t: Triaged) -> None:
    t.add(tidy=False)
    t.places[ROOF] = t.bv
    _roof(t)
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    mail = t.mail(ROOF)
    (todo,) = t.instance.todos.following(mail.item_id)
    assert (todo.title, todo.state, todo.scope_id) == (
        "Sign and return the quote",
        TodoState.OPEN,
        t.bv,
    )
    assert todo.due is not None and todo.due.isoformat() == "2027-02-15"
    (request,) = t.extract_requests
    assert request["mail"]["subject"] == ROOF and "Dutch BV" in request["scope_context"]
    with t.instance.store.session() as session:
        found = session.actions(limit=100)
    (action,) = [a for a in found if a.tool == CREATE]
    assert action.state is State.APPLIED and action.reason == "the mail asks for it"
    assert action.call_ids == (todo.call_id,)


@pytest.mark.spec("MTR-010.b")
def test_an_unsure_answer_only_proposes(t: Triaged) -> None:
    t.add(tidy=False)
    t.level(CREATE, "act")
    _roof(t, confidence=0.4)
    t.sweep()
    assert t.instance.todos.todos() == []
    with t.instance.store.session() as session:
        found = session.actions(limit=100)
    (action,) = [a for a in found if a.tool == CREATE]
    assert action.state is State.PROPOSED
    assert action.inputs["title"] == "Sign and return the quote"


@pytest.mark.spec("MTR-010.c")
def test_a_waiting_call_is_tried_again(t: Triaged) -> None:
    t.add(tidy=False)
    chosen = t.rig.pause()
    _roof(t)
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    assert t.instance.todos.todos() == []
    assert t.extract_requests == []
    t.rig.resume(chosen)
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    (todo,) = t.instance.todos.todos()
    assert todo.title == "Sign and return the quote"
    t.sweep()
    assert len(t.instance.todos.todos()) == 1 and len(t.extract_requests) == 1


# ── filing (MTR-011) ────────────────────────────────────────────────────────
@pytest.mark.spec("MTR-011.a")
def test_a_document_mail_with_an_invoice(t: Triaged) -> None:
    t.add(tidy=False)
    t.level(FILE, "act_with_undo")
    t.decisions["Your invoice"] = ("document", 0.9, "an invoice")
    t.fields["invoice.pdf"] = {"type": "invoice", "title": "Invoice", "amount": "123.45"}
    t.fields["terms.txt"] = {"type": "other", "title": "Terms"}
    t.deliver(
        "Your invoice",
        attachments=(
            ("invoice.pdf", PDF, invoice_pdf()),
            ("terms.txt", "text/plain", b"Synthetic terms."),
        ),
    )
    t.sweep()
    mail_id = t.mail("Your invoice").item_id
    found = t.instance.archive.documents_from(mail_id)
    assert sorted(d.filename for d in found) == ["invoice.pdf", "terms.txt"]
    for d in found:
        with t.instance.store.session() as session:
            links = [link for link in session.links_of(d.item_id) if link.type == FILED_FROM]
        assert [link.to_item for link in links] == [mail_id]
    t.sweep()
    assert len(t.instance.archive.documents_from(mail_id)) == 2
    page = t.instance.mail.view(mail_id)
    assert sorted(d.filename for d in page.documents) == ["invoice.pdf", "terms.txt"]


@pytest.mark.spec("MTR-011.d")
def test_logos_in_the_body_are_not_papers(t: Triaged) -> None:
    t.add(tidy=False)
    t.level(FILE, "act_with_undo")
    t.decisions["Your receipt"] = ("document", 0.9, "a receipt")
    logo = b"\x89PNG\r\n\x1a\nsynthetic logo"
    t.deliver(
        "Your receipt",
        text="Thank you for your order at Example Shop.\nTotal: EUR 4.99\n",
        inline=(("logo.png", "image/png", logo), ("badge.png", "image/png", logo + b"2")),
    )
    t.sweep()
    found = t.instance.archive.documents_from(t.mail("Your receipt").item_id)
    assert [d.filename for d in found] == ["Your receipt.txt"]


@pytest.mark.spec("MTR-011.b")
def test_noise_is_not_filed(t: Triaged) -> None:
    t.add(tidy=False)
    t.decisions["Sale"] = ("noise", 0.9, "a promotion")
    t.deliver("Sale", attachments=(("folder.pdf", PDF, invoice_pdf()),))
    t.decisions["Note"] = ("fyi", 0.9, "worth knowing")
    t.deliver("Note", attachments=(("notes.txt", "text/plain", b"Synthetic notes."),))
    t.sweep()
    assert t.instance.archive.documents() == []
    assert t.file_requests == []


# ── completing action mail (MTR-012) ────────────────────────────────────────
@pytest.mark.spec("MTR-012.a")
def test_the_last_todo_is_done(t: Triaged) -> None:
    t.add()
    t.levels("act_with_undo")
    t.decisions["Two things"] = ("action", 0.9, "asks for two things")
    t.todos["Two things"] = ([("Send the meter reading", ""), ("Pay the deposit", "")], 0.9)
    t.deliver("Two things")
    t.sweep()
    first, second = t.instance.todos.following(t.mail("Two things").item_id)
    t.instance.todos.set_state("alex", first.item_id, TodoState.DONE)
    assert t.server.message("INBOX", "Two things") is not None
    assert "\\Seen" not in t.flags("INBOX", "Two things")
    t.instance.todos.set_state("alex", second.item_id, TodoState.DONE)
    assert t.server.message("INBOX", "Two things") is None
    assert "\\Seen" in t.flags("Archive", "Two things")
    tools = {a.tool: a.state for a in t.actions("Two things") if a.tool in (MARK_READ, MOVE)}
    assert tools == {MARK_READ: State.APPLIED, MOVE: State.APPLIED}
    reasons = {a.reason for a in t.actions("Two things") if a.tool in (MARK_READ, MOVE)}
    assert reasons == {"You've done everything this mail asked."}
    t.instance.todos.set_state("alex", second.item_id, TodoState.OPEN)
    t.instance.todos.set_state("alex", second.item_id, TodoState.DONE)
    assert len([a for a in t.actions("Two things") if a.tool == MOVE]) == 1


# ── moved back in another mail app (MTR-013) ────────────────────────────────
@pytest.mark.spec("MTR-013.a")
def test_moved_back_from_the_noise_folder(t: Triaged) -> None:
    t.add()
    t.levels("act_with_undo")
    t.decisions["Sale"] = ("noise", 0.9, "a promotion")
    t.deliver("Sale")
    t.sweep()
    assert t.server.message("Noise", "Sale") is not None
    before = t.actions("Sale")
    assert {a.tool for a in before if a.state is State.APPLIED} == {MARK_READ, MOVE}
    _move(t, "Sale", "Noise", "INBOX")
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    mail = t.mail("Sale")
    found = [e for e in episodes(t.instance, mail.scope_id) if e.item_id == mail.item_id]
    assert [e.outcome for e in found] == [Outcome.CORRECTED]
    assert "Sale" in found[0].what
    triage = t.instance.mail.view(mail.item_id).triage
    assert triage is not None and triage.call_id is not None
    assert [a.id for a in t.actions("Sale")] == [a.id for a in before]
    assert len(t.triage_requests) == 1
    t.sweep()
    assert [a.id for a in t.actions("Sale")] == [a.id for a in before]
    assert t.server.message("INBOX", "Sale") is not None


# ── correcting the category (MTR-008) ───────────────────────────────────────
@pytest.mark.spec("MTR-008.a")
def test_a_corrected_category_is_an_episode(t: Triaged) -> None:
    t.add()
    t.decisions["Misread"] = ("noise", 0.9, "looks like a newsletter")
    t.deliver("Misread")
    t.sweep()
    mail = t.mail("Misread")
    t.instance.mail.set_category("alex", mail.item_id, "action")
    found = [e for e in episodes(t.instance, mail.scope_id) if e.item_id == mail.item_id]
    [corrected] = [e for e in found if e.outcome is Outcome.CORRECTED]
    assert "Misread" in corrected.what and "it needs the person" in corrected.why


# ── card details from the extraction (MTR-019) ──────────────────────────────
DAYCARE = "Renewal 2027"


@pytest.mark.spec("MTR-019.a")
def test_card_details_come_with_the_todo(t: Triaged) -> None:
    t.add(tidy=False)
    t.decisions[DAYCARE] = ("action", 0.9, "asks for a signature")
    t.todos[DAYCARE] = ([("Sign the daycare renewal", "2027-01-08")], 0.9)
    t.details[DAYCARE] = {
        "why": "Due Friday. Sign it in the parent portal.",
        "steps": ["Open the parent portal.", "Sign with the code they text you."],
        "done_words": "I've signed it",
    }
    t.deliver(DAYCARE)
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    (todo,) = t.instance.todos.following(t.mail(DAYCARE).item_id)
    assert todo.details.why == "Due Friday. Sign it in the parent portal."
    assert todo.details.steps == ("Open the parent portal.", "Sign with the code they text you.")
    assert todo.details.done_words == "I've signed it"


@pytest.mark.spec("MTR-019.b")
def test_a_bad_detail_is_left_out(t: Triaged) -> None:
    t.add(tidy=False)
    t.decisions[DAYCARE] = ("action", 0.9, "asks for a signature")
    t.todos[DAYCARE] = ([("Sign the daycare renewal", "2027-01-08")], 0.9)
    t.details[DAYCARE] = {"link": "javascript:alert(1)", "done_words": "I've signed it"}
    t.deliver(DAYCARE)
    t.sweep()
    (todo,) = t.instance.todos.following(t.mail(DAYCARE).item_id)
    assert todo.details.link is None
    assert todo.details.done_words == "I've signed it"
