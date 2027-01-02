"""Bank statements attached to mail are imported into the ledger (mail/triage, MTR-014).

MTR-014.a/b/c. The mails and statements are synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.jobs import JobStatus
from autodo.ledger import IMPORT
from autodo.ports.assistant import ASSISTANT, State
from autodo.receipt import Receipt
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tests.fixtures.synthetic.mt940 import mt940
from tests.fixtures.triage import Triaged, triaged

XML = "application/xml"


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.add(tidy=False)
        yield made


def two_entries(iban: str) -> bytes:
    return camt053(
        Statement(
            iban=iban,
            entries=[
                Entry("-12.00", "2027-01-03", "Example Grocer", description="Groceries"),
                Entry("50.00", "2027-01-25", "Example Customer", description="Payment 17"),
            ],
        )
    )


@pytest.mark.spec("MTR-014.a")
def test_a_statement_attached_to_mail_is_imported(t: Triaged) -> None:
    iban = fake_iban()
    other = b'<?xml version="1.0"?><invoice><total>12.00</total></invoice>'
    t.decisions["Your statement"] = ("fyi", 0.9, "a monthly bank statement")
    t.deliver(
        "Your statement",
        attachments=(("statement.xml", XML, two_entries(iban)), ("other.xml", XML, other)),
    )
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    ledger = t.instance.ledger
    (account,) = ledger.accounts()
    assert (account.iban, account.scope_id, account.transactions) == (iban, t.household, 2)
    (action,) = t.by_tool("Your statement", IMPORT)
    assert (action.state, action.actor) == (State.APPLIED, ASSISTANT)
    assert action.inputs["filename"] == "statement.xml"
    # A second sweep imports nothing again.
    assert t.sweep()[0] is JobStatus.SUCCEEDED
    assert len(t.by_tool("Your statement", IMPORT)) == 1


@pytest.mark.spec("ACT-021.e")
def test_the_receipt_names_a_statement_by_its_file(t: Triaged) -> None:
    t.decisions["Your statement"] = ("fyi", 0.9, "a monthly bank statement")
    t.deliver("Your statement", attachments=(("december.xml", XML, two_entries(fake_iban())),))
    assert t.sweep()[0] is JobStatus.SUCCEEDED
    [line] = [x for x in Receipt(t.instance).lines() if x.place == "money"]
    assert (line.code, line.titles, line.payments) == ("import_statement", ("december.xml",), None)


@pytest.mark.spec("MTR-014.b")
def test_noise_is_not_imported(t: Triaged) -> None:
    t.decisions["Offer"] = ("noise", 0.95, "a newsletter")
    t.deliver("Offer", attachments=(("statement.xml", XML, two_entries(fake_iban())),))
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    assert t.instance.ledger.accounts() == []
    assert t.by_tool("Offer", IMPORT) == []


@pytest.mark.spec("MTR-014.c")
def test_an_mt940_statement_attached_to_mail_is_imported(t: Triaged) -> None:
    iban = fake_iban()
    statement = mt940(
        Statement(
            iban=iban,
            entries=[
                Entry("-12.00", "2027-01-03", "Example Grocer", description="Groceries"),
                Entry("50.00", "2027-01-25", "Example Customer", description="Payment 17"),
            ],
        )
    )
    notes = b"Notes for the accountant: nothing special this month.\r\n"
    t.decisions["Your statement"] = ("fyi", 0.9, "a monthly bank statement")
    t.deliver(
        "Your statement",
        attachments=(
            ("statement.sta", "application/octet-stream", statement),
            ("notes.txt", "text/plain", notes),
        ),
    )
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    (account,) = t.instance.ledger.accounts()
    assert (account.iban, account.scope_id, account.transactions) == (iban, t.household, 2)
    (action,) = t.by_tool("Your statement", IMPORT)
    assert action.inputs["filename"] == "statement.sta"
