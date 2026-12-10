"""Invoices and receipts matched to bank transactions (accounting/reconciliation).

REC-001.a, REC-002.a/b, REC-003.a, REC-004.a/b/c, REC-005.a to e, REC-006.a/b. Every value is
synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.assistant.links import CONFIRMED, PROPOSED
from autodo.core.reconciliation import MATCHER, PAYS, Status
from autodo.ports.assistant import ASSISTANT
from autodo.subjects import ActionRefused
from tests.fixtures.reconcile import Rec, reconciled
from tests.fixtures.synthetic.camt import (
    EXAMPLE_BV,
    EXAMPLE_HOUSEHOLD,
    Entry,
    Statement,
    camt053,
)


@pytest.fixture
def r(tmp_path: Path) -> Iterator[Rec]:
    with reconciled(tmp_path) as rec:
        yield rec


def _status(r: Rec, document_id: int) -> Status | None:
    return r.instance.reconciliation.payments(r.instance.archive.document(document_id)).status


# ── the pays link (REC-001) ─────────────────────────────────────────────────
@pytest.mark.spec("REC-001.a")
def test_only_invoices_and_receipts_in_the_same_currency_are_paid(r: Rec) -> None:
    (tx,) = r.statement(("-123.45", "2027-02-03", "Example Plumbing"))
    letter = r.invoice("Example Plumbing", "123.45", "2027-01-20", doc_type="letter")
    dollars = r.invoice("Example Plumbing", "123.45", "2027-01-20", currency="USD")
    for document in (letter, dollars):
        with pytest.raises(ActionRefused) as refused:
            r.instance.reconciliation.link("alex", tx, document)
        assert str(refused.value)
    assert r.links(tx) == []


# ── candidates (REC-002, REC-003) ───────────────────────────────────────────
@pytest.mark.spec("REC-002.a")
def test_an_exact_amount_in_the_window_is_a_candidate(r: Rec) -> None:
    invoice = r.invoice("Example Plumbing", "123.45", "2027-01-20")
    debit, credit = r.statement(
        ("-123.45", "2027-02-03", "Example Plumbing"),
        ("123.45", "2027-01-25", "Example Customer"),
    )
    assert [link.to_item for link in r.links(debit)] == [invoice]
    assert [link.to_item for link in r.links(credit)] == [invoice]


@pytest.mark.spec("REC-002.b")
def test_near_misses_are_not_candidates(r: Rec) -> None:
    invoice = r.invoice("Example Plumbing", "123.45", "2027-01-20")
    found = r.statement(
        ("-123.44", "2027-02-03", "Example Plumbing"),
        ("-123.45", "2027-05-21", "Example Plumbing"),
    )
    found += r.statement(("-123.45", "2027-02-03", "Example Plumbing"), currency="USD")
    found += r.statement(("-123.45", "2027-02-03", "Example Plumbing"), scope=r.bv, iban=EXAMPLE_BV)
    assert len(found) == 4
    assert all(r.links(tx) == [] for tx in found)
    assert r.links(invoice) == []
    assert r.matches() == []


@pytest.mark.spec("REC-003.a")
def test_a_paid_invoice_is_not_proposed_again(r: Rec) -> None:
    invoice = r.invoice("Example Plumbing", "50.00", "2027-01-20")
    (first,) = r.statement(("-50.00", "2027-01-25", "Example Plumbing"))
    assert [link.state for link in r.links(first)] == [CONFIRMED]
    (second,) = r.statement(("-50.00", "2027-01-28", "Example Plumbing"))
    assert r.links(second) == []
    assert [link.from_item for link in r.links(invoice)] == [first]


# ── the tool (REC-004) ──────────────────────────────────────────────────────
@pytest.mark.spec("REC-004.a")
def test_filing_an_invoice_finds_an_earlier_transaction(r: Rec) -> None:
    (tx,) = r.statement(("-123.45", "2027-02-03", "Example Plumbing"))
    assert r.matches() == []
    invoice = r.invoice("Example Plumbing", "123.45", "2027-01-20")
    (link,) = r.links(tx)
    assert (link.to_item, link.state) == (invoice, CONFIRMED)
    (action_id,) = r.matches()
    action = r.instance.assistant.action(action_id)
    assert (action.actor, action.scope_id) == (ASSISTANT, r.household)


@pytest.mark.spec("REC-004.b")
def test_no_candidates_no_action(r: Rec) -> None:
    r.invoice("Example Plumbing", "80.00", "2027-01-20")
    r.statement(("-12.00", "2027-01-21", "Example Grocer"), ("250.00", "2027-01-22", "Employer"))
    assert r.matches() == []


@pytest.mark.spec("REC-004.c")
def test_undoing_a_run(r: Rec) -> None:
    invoice = r.invoice("Example Plumbing", "123.45", "2027-01-20")
    (tx,) = r.statement(("-123.45", "2027-02-03", "Example Plumbing"))
    assert _status(r, invoice) is Status.PAID
    (action_id,) = r.matches()
    r.instance.assistant.undo("alex", action_id)
    assert r.links(tx) == []
    assert _status(r, invoice) is Status.OPEN


# ── the matcher (REC-005) ───────────────────────────────────────────────────
@pytest.mark.spec("REC-005.a")
def test_a_unique_match_with_the_same_counterparty_is_confirmed(r: Rec) -> None:
    invoice = r.invoice("Example Plumbing", "123.45", "2027-01-20")
    (tx,) = r.statement(("-123.45", "2027-02-03", "EXAMPLE PLUMBING B.V."))
    (link,) = r.links(tx)
    assert (link.to_item, link.state, link.matcher) == (invoice, CONFIRMED, MATCHER)
    assert link.type == PAYS


@pytest.mark.spec("REC-005.b")
def test_an_ambiguous_match_stays_proposed(r: Rec) -> None:
    first = r.invoice("Example Plumbing", "50.00", "2027-01-10")
    second = r.invoice("Example Plumbing", "50.00", "2027-01-20")
    (tx,) = r.statement(("-50.00", "2027-01-25", "Example Plumbing"))
    found = r.links(tx)
    assert sorted(link.to_item for link in found) == [first, second]
    assert {link.state for link in found} == {PROPOSED}


@pytest.mark.spec("REC-005.c")
def test_another_counterparty_stays_proposed(r: Rec) -> None:
    invoice = r.invoice("Example Plumbing", "123.45", "2027-01-20")
    (tx,) = r.statement(("-123.45", "2027-02-03", "Example Grocer"))
    (link,) = r.links(tx)
    assert (link.to_item, link.state) == (invoice, PROPOSED)


@pytest.mark.spec("REC-005.d")
def test_spaces_dashes_and_one_letter_dont_matter(r: Rec) -> None:
    invoice = r.invoice("Examp1e Plumbing", "75.00", "2027-03-01")
    (tx,) = r.statement(("-75.00", "2027-03-10", "EXAMPLE-PLUMBING B.V."))
    (link,) = r.links(tx)
    assert (link.to_item, link.state) == (invoice, CONFIRMED)


@pytest.mark.spec("REC-005.e")
def test_word_order_and_bigger_differences_stay_proposed(r: Rec) -> None:
    reordered = r.invoice("Plumbing Example", "75.00", "2027-03-01")
    misspelt = r.invoice("Exmple Plumbng", "60.00", "2027-03-01")
    first, second = r.statement(
        ("-75.00", "2027-03-10", "Example Plumbing"), ("-60.00", "2027-03-10", "Example Plumbing")
    )
    assert [(link.to_item, link.state) for link in r.links(first)] == [(reordered, PROPOSED)]
    assert [(link.to_item, link.state) for link in r.links(second)] == [(misspelt, PROPOSED)]


# ── payment status (REC-006) ────────────────────────────────────────────────
@pytest.mark.spec("REC-006.a")
def test_paid_in_two_parts(r: Rec) -> None:
    invoice = r.invoice("Example Plumbing", "100.00", "2027-01-20")
    forty, sixty = r.statement(
        ("-40.00", "2027-01-25", "Example Plumbing"), ("-60.00", "2027-02-25", "Example Plumbing")
    )
    assert _status(r, invoice) is Status.OPEN
    r.instance.reconciliation.link("alex", forty, invoice)
    assert _status(r, invoice) is Status.PARTLY_PAID
    r.instance.reconciliation.link("alex", sixty, invoice)
    assert _status(r, invoice) is Status.PAID
    paid = r.instance.reconciliation.payments(r.instance.archive.document(invoice))
    assert sorted(t.item_id for t in paid.transactions) == sorted([forty, sixty])


@pytest.mark.spec("REC-006.b")
def test_undoing_an_import_reopens_the_invoice(r: Rec) -> None:
    invoice = r.invoice("Example Plumbing", "123.45", "2027-01-20")
    done = r.instance.ledger.upload(
        "alex",
        r.household,
        "s.xml",
        _single("-123.45", "2027-02-03", "Example Plumbing"),
    )
    assert _status(r, invoice) is Status.PAID
    assert done.action_id is not None
    r.instance.assistant.undo("alex", done.action_id)
    assert _status(r, invoice) is Status.OPEN


def _single(amount: str, booked: str, counterparty: str) -> bytes:
    return camt053(
        Statement(
            iban=EXAMPLE_HOUSEHOLD,
            start="2027-01-01",
            end="2027-12-31",
            entries=[Entry(amount, booked, counterparty, ref="U-1")],
        )
    )


@pytest.mark.spec("REC-009.a")
def test_linking_by_hand_across_scopes(r: Rec) -> None:
    (tx,) = r.statement(("-80.00", "2027-01-25", "Example Plumbing"))
    invoice = r.invoice("Example Plumbing", "80.00", "2027-01-20", scope=r.bv)
    assert r.links(tx) == []
    r.instance.reconciliation.link("alex", tx, invoice)
    (link,) = r.links(tx)
    assert (link.to_item, link.state, link.created_by) == (invoice, CONFIRMED, "user:alex")
    assert r.instance.scopes.item(tx).scope_id == r.household
    assert _status(r, invoice) is Status.PAID
