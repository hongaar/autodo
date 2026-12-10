"""Where a transaction came from, and the statement formats read (accounting/ledger).

LED-011.a, LED-014.b, LED-015.a/b. Synthetic only: FAKE IBANs, example.com counterparties.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.jobs import JobStatus
from autodo.ledger import IMPORT
from autodo.ports.assistant import ASSISTANT
from autodo.ports.statements import StatementError
from tests.fixtures.synthetic.camt import EXAMPLE_BV, Entry, Statement, camt053, january
from tests.fixtures.synthetic.mt940 import mt940
from tests.fixtures.triage import Triaged, triaged


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        yield made


def account_id(t: Triaged, iban: str = EXAMPLE_BV) -> int:
    (found,) = [a.id for a in t.instance.ledger.accounts() if a.iban == iban]
    return found


def four_entries() -> bytes:
    return camt053(
        Statement(
            entries=[
                Entry("-123.45", "2027-01-20", "Example Plumbing", description="Inv 1", ref="R1"),
                Entry("-12.00", "2027-01-03", "Example Grocer", description="Groceries", ref="R2"),
                Entry("-30.00", "2027-02-02", "Example Grocer", description="Groceries", ref="R3"),
                Entry("50.00", "2027-01-25", "Example Customer", description="Pay 17", ref="R4"),
            ]
        )
    )


@pytest.mark.spec("LED-011.a")
def test_from_a_transaction_to_its_file(t: Triaged) -> None:
    ledger = t.instance.ledger
    data = four_entries()
    ledger.upload("alex", t.bv, "statement-2027-01.xml", data)
    (third,) = [x for x in ledger.transactions(account_id(t)) if x.bank_ref == "R3"]
    found = ledger.transaction(third.item_id)
    assert found is not None
    trace = found[1]
    assert (trace.filename, trace.statement_id, trace.position) == (
        "statement-2027-01.xml",
        "2027-01",
        3,
    )
    assert (trace.imported_by, trace.adapter, trace.adapter_version) == (
        "user:alex",
        "camt053",
        "camt053-1",
    )
    assert trace.imported_at is not None
    assert ledger.original(third.item_id) == ("statement-2027-01.xml", data)


@pytest.mark.spec("LED-014.b")
def test_a_statement_from_mail_traces_back_to_the_mail(t: Triaged) -> None:
    t.add(tidy=False)
    t.decisions["Your statement"] = ("fyi", 0.9, "a monthly bank statement")
    statement = camt053(january())
    t.deliver("Your statement", attachments=(("statement.xml", "application/xml", statement),))
    status, why = t.sweep()
    assert status is JobStatus.SUCCEEDED, why
    mail = t.mail("Your statement")
    (first, *_) = t.instance.ledger.transactions(account_id(t))
    found = t.instance.ledger.transaction(first.item_id)
    assert found is not None
    assert (found[1].source_item, found[1].imported_by) == (mail.item_id, ASSISTANT)
    (action,) = t.by_tool("Your statement", IMPORT)
    assert action.actor == ASSISTANT and action.scope_id == t.household


@pytest.mark.spec("LED-015.a")
def test_an_mt940_file_is_read_by_the_mt940_source(t: Triaged) -> None:
    data = mt940(
        Statement(
            entries=[
                Entry("-12.00", "2027-01-03", "Example Grocer", description="Groceries"),
                Entry("50.00", "2027-01-25", "Example Customer", description="Payment 17"),
            ]
        )
    )
    done = t.instance.ledger.upload("alex", t.bv, "statement.txt", data)
    (row,) = done.accounts
    assert (row.iban, row.scope_id, row.new, row.created) == (EXAMPLE_BV, t.bv, 2, True)
    (first, _) = t.instance.ledger.transactions(account_id(t))
    found = t.instance.ledger.transaction(first.item_id)
    assert found is not None
    assert (found[1].adapter, found[1].adapter_version, found[1].filename) == (
        "mt940",
        "mt940-1",
        "statement.txt",
    )


@pytest.mark.spec("LED-015.b")
def test_a_file_in_no_supported_format(t: Triaged) -> None:
    text = b"Dear customer,\r\nyour statement is attached.\r\n"
    with pytest.raises(StatementError) as refused:
        t.instance.ledger.upload("alex", t.bv, "notes.txt", text)
    assert "CAMT.053" in str(refused.value) and "MT940" in str(refused.value)
    assert t.instance.ledger.accounts() == []
