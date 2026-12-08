"""The ledger pages (ledger/accounts-ledger): upload, accounts per area, transactions, trace.

LED-011.a, LED-013.a/b/c, LED-014.b, LED-015.a/b. Statements and mails are synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.core.jobs import JobStatus
from autodo.instance import Instance
from autodo.ledger import IMPORT
from autodo.ports.assistant import ASSISTANT
from tests.fixtures.html import attr, one, select, text, texts
from tests.fixtures.synthetic.camt import (
    EXAMPLE_BV,
    EXAMPLE_HOUSEHOLD,
    Entry,
    Statement,
    camt053,
    january,
)
from tests.fixtures.synthetic.mt940 import mt940
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]


@dataclass
class Pages:
    t: Triaged
    client: TestClient

    @property
    def instance(self) -> Instance:
        return self.t.instance

    def upload(self, data: bytes, scope: int, name: str = "statement-2027-01.xml") -> Any:
        return self.client.post(
            "/ledger",
            data={"scope_id": str(scope)},
            files={"statement": (name, data, "application/xml")},
            headers={"Origin": ORIGIN},
        )

    def account_id(self, iban: str = EXAMPLE_BV) -> int:
        (found,) = [a.id for a in self.instance.ledger.accounts() if a.iban == iban]
        return found


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pages]:
    with triaged(tmp_path) as t:
        site = _site(t.instance, t.rig.claimed.clock)
        yield Pages(t, site.logged_in())


def four_entries() -> bytes:
    return camt053(
        Statement(
            entries=[
                Entry(
                    "-123.45",
                    "2027-01-20",
                    "Example Plumbing",
                    description="Invoice 2027-001",
                    ref="R1",
                ),
                Entry("-12.00", "2027-01-03", "Example Grocer", description="Groceries", ref="R2"),
                Entry("-30.00", "2027-02-02", "Example Grocer", description="Groceries", ref="R3"),
                Entry(
                    "50.00", "2027-01-25", "Example Customer", description="Payment 17", ref="R4"
                ),
            ]
        )
    )


@pytest.mark.spec("LED-013.a")
def test_uploading_a_statement_file(p: Pages) -> None:
    response = p.upload(four_entries(), p.t.bv)
    assert response.status_code == 200, response.text
    row = one(response.text, f"[data-imported='{EXAMPLE_BV}']")
    assert (text(one(row, "[data-new]")), text(one(row, "[data-known]"))) == ("4", "0")
    assert text(one(row, "[data-into]")) == "Example BV"
    with p.instance.store.session() as session:
        events = session.list_events(0, 50)
    assert any(
        e.kind == "ledger" and e.actor == "user:alex" and "4 new" in e.summary for e in events
    )


def test_a_refused_upload_says_why(p: Pages) -> None:
    bad = camt053(Statement(entries=[Entry("-1.00", ref="X")], closing="1000.00"))
    response = p.upload(bad, p.t.bv)
    assert response.status_code == 400
    assert "does not add up" in response.text
    assert p.instance.ledger.accounts() == []
    response = p.upload(b"%PDF-1.4 not a statement", p.t.bv)
    assert response.status_code == 400 and "not a bank statement" in response.text


@pytest.mark.spec("LED-013.b")
def test_accounts_per_scope(p: Pages) -> None:
    p.upload(camt053(january()), p.t.bv)
    p.upload(
        camt053(Statement(iban=EXAMPLE_HOUSEHOLD, id="H", entries=[Entry("-1.00", ref="H1")])),
        p.t.household,
    )
    page = p.client.get("/ledger").text
    bv = one(page, f"[data-scope-group='{p.t.bv}']")
    household = one(page, f"[data-scope-group='{p.t.household}']")
    assert texts(bv, "[data-account-link]") == [EXAMPLE_BV]
    assert texts(household, "[data-account-link]") == [EXAMPLE_HOUSEHOLD]
    assert text(one(bv, "[data-balance]")) == "EUR 3410.05"
    assert text(one(bv, "[data-balance-date]")) == "2027-01-31"
    assert text(one(household, "[data-balance]")) == "EUR 999.00"


@pytest.mark.spec("LED-013.c")
def test_an_accounts_transactions(p: Pages) -> None:
    p.upload(four_entries(), p.t.bv)
    base = f"/ledger/accounts/{p.account_id()}"
    everything = p.client.get(base).text
    assert len(select(everything, "[data-transaction]")) == 4
    january_only = p.client.get(f"{base}?start=2027-01-01&end=2027-01-31&q=plumb").text
    assert texts(january_only, "[data-counterparty]") == ["Example Plumbing"]
    by_text = p.client.get(f"{base}?q=PLUMB").text
    assert texts(by_text, "[data-counterparty]") == ["Example Plumbing"]
    january_rows = p.client.get(f"{base}?start=2027-01-01&end=2027-01-31").text
    assert "Example Grocer" in texts(january_rows, "[data-counterparty]")
    assert len(select(january_rows, "[data-transaction]")) == 3


@pytest.mark.spec("LED-011.a")
def test_from_a_transaction_to_its_file(p: Pages) -> None:
    data = four_entries()
    p.upload(data, p.t.bv, "statement-2027-01.xml")
    (third,) = [t for t in p.instance.ledger.transactions(p.account_id()) if t.bank_ref == "R3"]
    page = p.client.get(f"/ledger/transactions/{third.item_id}").text
    assert text(one(page, "[data-filename]")) == "statement-2027-01.xml"
    assert text(one(page, "[data-statement]")) == "2027-01"
    assert text(one(page, "[data-position]")) == "3"
    assert text(one(page, "[data-imported-by]")) == "alex"
    assert text(one(page, "[data-imported-at]"))
    assert text(one(page, "[data-adapter]")) == "camt053 (camt053-1)"
    download = p.client.get(attr(one(page, "[data-download]"), "href"))
    assert download.status_code == 200 and download.content == data


@pytest.mark.spec("LED-014.b")
def test_a_statement_from_mail_traces_back_to_the_mail(p: Pages) -> None:
    p.t.add(tidy=False)
    p.t.decisions["Your statement"] = ("fyi", 0.9, "a monthly bank statement")
    p.t.deliver(
        "Your statement", attachments=(("statement.xml", "application/xml", camt053(january())),)
    )
    status, why = p.t.sweep()
    assert status is JobStatus.SUCCEEDED, why
    mail = p.t.mail("Your statement")
    (first, *_) = p.instance.ledger.transactions(p.account_id())
    page = p.client.get(f"/ledger/transactions/{first.item_id}").text
    link = one(page, "[data-source-link]")
    assert attr(link, "href") == f"/mail/{mail.item_id}" and text(link) == "Your statement"
    assert text(one(page, "[data-imported-by]")) == ASSISTANT
    (action,) = p.t.by_tool("Your statement", IMPORT)
    assert action.actor == ASSISTANT and action.scope_id == p.t.household
    actions = p.client.get("/actions").text
    assert IMPORT in actions or "bank statement" in actions


# ── every supported format (LED-015) ────────────────────────────────────────
@pytest.mark.spec("LED-015.a")
def test_an_mt940_file_is_read_by_the_mt940_source(p: Pages) -> None:
    data = mt940(
        Statement(
            entries=[
                Entry("-12.00", "2027-01-03", "Example Grocer", description="Groceries"),
                Entry("50.00", "2027-01-25", "Example Customer", description="Payment 17"),
            ]
        )
    )
    response = p.upload(data, p.t.bv, "statement.txt")
    assert response.status_code == 200, response.text
    row = one(response.text, f"[data-imported='{EXAMPLE_BV}']")
    assert (text(one(row, "[data-new]")), text(one(row, "[data-into]"))) == ("2", "Example BV")
    (first, _) = p.instance.ledger.transactions(p.account_id())
    page = p.client.get(f"/ledger/transactions/{first.item_id}").text
    assert text(one(page, "[data-adapter]")) == "mt940 (mt940-1)"
    assert text(one(page, "[data-filename]")) == "statement.txt"


@pytest.mark.spec("LED-015.b")
def test_a_file_in_no_supported_format(p: Pages) -> None:
    response = p.upload(b"Dear customer,\r\nyour statement is attached.\r\n", p.t.bv, "notes.txt")
    assert response.status_code == 400
    assert "CAMT.053" in response.text and "MT940" in response.text
    assert p.instance.ledger.accounts() == []


@pytest.mark.spec("LNG-002.c")
def test_dutch_formats_on_a_transaction(p: Pages) -> None:
    p.upload(
        camt053(Statement(entries=[Entry("-1234.56", "2026-12-08", "Example Shop", ref="NL1")])),
        p.t.bv,
    )
    p.instance.set_language("alex", "nl")
    (tx,) = [t for t in p.instance.ledger.transactions(p.account_id()) if t.bank_ref == "NL1"]
    assert tx.amount_minor == -123456
    page = p.client.get(f"/ledger/transactions/{tx.item_id}").text
    assert text(one(page, "[data-amount]")) == "€ -1.234,56"
    assert "8 december 2026" in text(one(page, "main"))
    p.instance.set_language("alex", "en")
    english = p.client.get(f"/ledger/transactions/{tx.item_id}").text
    assert text(one(english, "[data-amount]")) == "EUR -1234.56"
