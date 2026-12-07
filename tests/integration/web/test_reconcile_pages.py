"""Payments on the document and transaction pages, and the reconciliation page.

REC-007.a/b, REC-008.a/b, REC-009.a (accounting/reconciliation). Every value is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.core.assistant.links import CONFIRMED, PROPOSED
from autodo.core.reconciliation import Status
from tests.fixtures.followups import events
from tests.fixtures.html import attr, one, select, text
from tests.fixtures.reconcile import Rec, reconciled
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]


@dataclass
class Pages:
    r: Rec
    client: TestClient

    def post(self, path: str, **data: str) -> Any:
        return self.client.post(path, data=data, headers={"Origin": ORIGIN})

    def status(self, document_id: int) -> Status | None:
        rec = self.r.instance.reconciliation
        return rec.payments(self.r.instance.archive.document(document_id)).status


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pages]:
    with reconciled(tmp_path) as r:
        site = _site(r.instance, r.claimed.clock)
        yield Pages(r, site.logged_in())


@pytest.mark.spec("REC-007.a")
def test_both_ends_show_the_payment(p: Pages) -> None:
    invoice = p.r.invoice("Example Plumbing", "123.45", "2027-01-20")
    (tx,) = p.r.statement(("-123.45", "2027-02-03", "Example Plumbing"))
    page = p.client.get(f"/documents/{invoice}").text
    assert attr(one(page, "[data-payment-status]"), "data-payment-status") == "paid"
    paid = one(page, f'[data-paid-by="{tx}"]')
    assert text(one(paid, "[data-paid-amount]")) == "-123.45"
    assert text(one(paid, "[data-paid-on]")) == "2027-02-03"
    page = p.client.get(f"/ledger/transactions/{tx}").text
    assert one(page, f'[data-pays="{invoice}"]')


@pytest.mark.spec("REC-007.b")
def test_open_invoices_are_filtered(p: Pages) -> None:
    unpaid = p.r.invoice("Example Plumbing", "80.00", "2027-01-20")
    paid = p.r.invoice("Example Grocer", "12.00", "2027-01-20")
    p.r.statement(("-12.00", "2027-01-22", "Example Grocer"))
    assert p.status(paid) is Status.PAID
    page = p.client.get(f"/documents?scope={p.r.household}&type=open").text
    listed = [attr(li, "data-document") for li in select(page, "[data-document][data-type]")]
    assert listed == [str(unpaid)]


@pytest.mark.spec("REC-008.a")
def test_confirming_a_proposed_link(p: Pages) -> None:
    invoice = p.r.invoice("Example Plumbing", "50.00", "2027-01-20")
    (tx,) = p.r.statement(("-50.00", "2027-01-25", "Someone Else"))
    (link,) = p.r.links(tx)
    assert link.state == PROPOSED
    page = p.client.get(f"/ledger/reconcile?scope={p.r.household}").text
    assert one(page, f'[data-proposal="{link.id}"]')
    done = p.post(f"/ledger/reconcile/{link.id}/confirm", scope=str(p.r.household))
    assert done.status_code == 303
    assert [x.state for x in p.r.links(tx)] == [CONFIRMED]
    assert p.status(invoice) is Status.PAID
    page = p.client.get(done.headers["location"]).text
    assert select(page, f'[data-proposal="{link.id}"]') == []


@pytest.mark.spec("REC-008.b")
def test_a_dismissed_pair_is_not_proposed_again(p: Pages) -> None:
    invoice = p.r.invoice("Example Plumbing", "50.00", "2027-01-20")
    (tx,) = p.r.statement(("-50.00", "2027-01-25", "Someone Else"))
    (link,) = p.r.links(tx)
    done = p.post(f"/ledger/reconcile/{link.id}/dismiss", scope=str(p.r.household))
    assert done.status_code == 303
    assert p.r.links(tx) == []
    found = p.post("/ledger/reconcile", scope=str(p.r.household))
    assert found.status_code == 200
    assert "No new matches found." in found.text
    assert p.r.links(tx) == [] and p.r.links(invoice) == []
    (event,) = events(p.r.instance, "reconciliation")
    assert event.actor == "user:alex" and "dismissed" in event.summary


@pytest.mark.spec("REC-009.a")
def test_linking_by_hand_across_scopes(p: Pages) -> None:
    (tx,) = p.r.statement(("-80.00", "2027-01-25", "Example Plumbing"))
    invoice = p.r.invoice("Example Plumbing", "80.00", "2027-01-20", scope=p.r.bv)
    assert p.r.links(tx) == []
    page = p.client.get(f"/ledger/transactions/{tx}").text
    options = [attr(o, "value") for o in select(page, "[data-link-document] option")]
    assert str(invoice) in options
    done = p.post(f"/ledger/transactions/{tx}/pays", document=str(invoice))
    assert done.status_code == 200, done.text
    (link,) = p.r.links(tx)
    assert (link.to_item, link.state, link.created_by) == (invoice, CONFIRMED, "user:alex")
    assert p.r.instance.ledger.transaction(tx) is not None
    with p.r.instance.store.session() as session:
        item = session.get_item(tx)
    assert item is not None and item.scope_id == p.r.household
    assert p.status(invoice) is Status.PAID
