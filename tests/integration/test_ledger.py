"""Importing bank statements into the ledger (ledger/accounts-ledger, sources/camt053).

LED-008.a/b, LED-010.a/b/c, LED-012.a/b, LED-014.a, SCM-001.c, SMT-001.c. Every file is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest

from autodo.core.objects import PREFIX, ObjectStore, object_name
from autodo.instance import Instance
from autodo.ledger import IMPORT, Imported, LedgerRejected
from autodo.ports.assistant import State
from tests.fixtures.instance import claim
from tests.fixtures.synthetic.camt import (
    EXAMPLE_BV,
    Entry,
    Statement,
    camt053,
    fake_iban,
    january,
)
from tests.fixtures.synthetic.mt940 import mt940


@dataclass
class Ledger:
    instance: Instance
    household: int
    bv: int

    def upload(
        self, data: bytes, scope: int | None = None, name: str = "statement.xml"
    ) -> Imported:
        return self.instance.ledger.upload("alex", scope or self.bv, name, data)

    def account(self, iban: str = EXAMPLE_BV) -> int:
        (found,) = [a.id for a in self.instance.ledger.accounts() if a.iban == iban]
        return found

    def descriptions(self, iban: str = EXAMPLE_BV) -> list[str]:
        return sorted(t.description for t in self.instance.ledger.transactions(self.account(iban)))

    def objects(self) -> int:
        backend = self.instance.backend
        return len(backend.list(PREFIX))


@pytest.fixture
def ledger(tmp_path: Path) -> Iterator[Ledger]:
    claimed = claim(tmp_path / "state")
    scopes = claimed.instance.scopes
    household = scopes.default_area().id
    bv = scopes.add_scope("alex", "Example BV").id
    yield Ledger(claimed.instance, household, bv)
    claimed.instance.close()


# ── accounts in scopes (LED-008) ────────────────────────────────────────────
@pytest.mark.spec("LED-008.a")
def test_first_import_places_the_account_in_the_chosen_scope(ledger: Ledger) -> None:
    done = ledger.upload(camt053(january()), ledger.bv)
    (account,) = done.accounts
    assert (account.iban, account.scope_id, account.created, account.new) == (
        EXAMPLE_BV,
        ledger.bv,
        True,
        5,
    )
    with ledger.instance.store.session() as session:
        items = [
            session.get_item(t.item_id)
            for t in ledger.instance.ledger.transactions(account.account_id)
        ]
    assert {(i.kind, i.scope_id) for i in items if i is not None} == {("transaction", ledger.bv)}
    assert len(items) == 5


@pytest.mark.spec("LED-008.b")
def test_later_imports_follow_the_accounts_scope(ledger: Ledger) -> None:
    ledger.upload(camt053(january()), ledger.bv)
    february = Statement(
        id="2027-02",
        start="2027-02-01",
        end="2027-02-28",
        opening="3410.05",
        entries=[
            Entry("-20.00", "2027-02-02", "Example Grocer", description="Groceries", ref="F-1")
        ],
    )
    done = ledger.upload(camt053(february), ledger.household)
    (account,) = done.accounts
    assert (account.scope_id, account.created, account.new) == (ledger.bv, False, 1)
    (moved,) = [
        t for t in ledger.instance.ledger.transactions(account.account_id) if t.bank_ref == "F-1"
    ]
    assert moved.scope_id == ledger.bv


# ── idempotent import (LED-010) ─────────────────────────────────────────────
@pytest.mark.spec("LED-010.a")
def test_the_same_file_twice(ledger: Ledger) -> None:
    data = camt053(january(refs=False))
    ledger.upload(data)
    before = ledger.objects()
    assert before == 1
    (again,) = ledger.upload(data).accounts
    assert (again.new, again.known) == (0, 5)
    assert len(ledger.descriptions()) == 5
    assert ledger.objects() == before


@pytest.mark.spec("LED-010.b")
@pytest.mark.parametrize("refs", [True, False])
def test_overlapping_statements(ledger: Ledger, refs: bool) -> None:
    jan = january(refs=refs)
    ledger.upload(camt053(jan))
    repeated = [e for e in jan.entries if e.booked >= "2027-01-15"]
    assert len(repeated) == 2
    extra = [
        Entry(
            "-7.00",
            "2027-02-01",
            "Example Bakery",
            description="Bread",
            ref="X-1" if refs else None,
        ),
        Entry(
            "-8.00", "2027-02-03", "Example Bakery", description="Cake", ref="X-2" if refs else None
        ),
        Entry(
            "100.00",
            "2027-02-10",
            "Example Customer",
            description="Payment 18",
            ref="X-3" if refs else None,
        ),
    ]
    overlap = Statement(
        id="2027-01-15",
        start="2027-01-15",
        end="2027-02-15",
        opening="3337.05",
        entries=repeated + extra,
    )
    (account,) = ledger.upload(camt053(overlap)).accounts
    assert (account.new, account.known) == (3, 2)
    assert len(ledger.descriptions()) == 8


@pytest.mark.spec("LED-010.c")
def test_two_identical_payments_on_one_day(ledger: Ledger) -> None:
    coffee = Entry("-4.50", "2027-01-04", "Example Cafe", description="Coffee")
    data = camt053(Statement(entries=[coffee, coffee]))
    (first,) = ledger.upload(data).accounts
    (second,) = ledger.upload(data).accounts
    assert (first.new, second.new, second.known) == (2, 0, 2)
    assert ledger.descriptions() == ["Coffee", "Coffee"]


# ── balances (LED-012) ──────────────────────────────────────────────────────
@pytest.mark.spec("LED-012.a")
def test_balances_that_add_up(ledger: Ledger) -> None:
    entries = [Entry("-123.45", ref="A"), Entry("50.00", ref="B")]
    ledger.upload(camt053(Statement(opening="1000.00", entries=entries, closing="926.55")))
    (account,) = ledger.instance.ledger.accounts()
    assert (account.balance_minor, account.balance_on) == (92655, date(2027, 1, 31))


@pytest.mark.spec("LED-012.b")
def test_balances_that_dont_add_up(ledger: Ledger) -> None:
    entries = [Entry("-123.45", ref="A"), Entry("50.00", ref="B")]
    before = ledger.objects()
    with pytest.raises(LedgerRejected, match=r"statement 2027-01 .* differs by 0\.05 EUR"):
        ledger.upload(camt053(Statement(opening="1000.00", entries=entries, closing="926.50")))
    assert ledger.instance.ledger.accounts() == []
    with ledger.instance.store.session() as session:
        batches = session.c.exec_driver_sql("select count(*) from import_batch").scalar_one()
        actions = session.actions(limit=100)
    assert batches == 0 and actions == [] and ledger.objects() == before


# ── several statements in one file (SCM-001.c) ──────────────────────────────
@pytest.mark.spec("SCM-001.c")
def test_several_statements_in_one_file(ledger: Ledger) -> None:
    other = fake_iban()
    second = Statement(iban=other, id="H-1", entries=[Entry("-9.99", description="Phone", ref="H")])
    done = ledger.upload(camt053(january(), second))
    counts = {(a.iban, a.new, a.known) for a in done.accounts}
    assert counts == {(EXAMPLE_BV, 5, 0), (other, 1, 0)}
    assert ledger.descriptions(other) == ["Phone"]


@pytest.mark.spec("SMT-001.c")
def test_several_mt940_statements_with_header_lines(ledger: Ledger) -> None:
    other = fake_iban()
    second = Statement(iban=other, id="00002", entries=[Entry("-9.99", description="Phone")])
    data = mt940(january(refs=False), second, header=True)
    assert data.startswith(b"ABNANL2A\r\n940\r\n") and data.count(b"\r\n-\r\n") == 2
    done = ledger.upload(data, name="statement.sta")
    counts = {(a.iban, a.new, a.known) for a in done.accounts}
    assert counts == {(EXAMPLE_BV, 5, 0), (other, 1, 0)}
    assert ledger.descriptions(other) == ["Phone"]
    again = ledger.upload(data, name="statement.sta")
    assert {(a.iban, a.new, a.known) for a in again.accounts} == {
        (EXAMPLE_BV, 0, 5),
        (other, 0, 1),
    }


# ── the tool and its undo (LED-014) ─────────────────────────────────────────
@pytest.mark.spec("LED-014.a")
def test_undoing_an_import(ledger: Ledger) -> None:
    ledger.upload(camt053(Statement(id="old", entries=[Entry("-1.00", ref="O")])))
    three = Statement(
        id="new",
        opening="999.00",
        entries=[Entry("-1.00", ref="N1"), Entry("-2.00", ref="N2"), Entry("-3.00", ref="N3")],
    )
    data = camt053(three)
    done = ledger.upload(data)
    assert done.accounts[0].new == 3 and done.action_id is not None
    with ledger.instance.store.session() as session:
        (action,) = [a for a in session.actions(limit=100) if a.id == done.action_id]
    assert (action.tool, action.state) == (IMPORT, State.APPLIED)
    ledger.instance.assistant.undo("alex", done.action_id)
    refs = sorted(t.bank_ref or "" for t in ledger.instance.ledger.transactions(ledger.account()))
    assert refs == ["O"]
    store = ObjectStore(ledger.instance.backend, ledger.instance.keys)
    assert store.get(str(action.inputs["object_sha"])) == data
    assert ledger.instance.backend.get(
        object_name(ledger.instance.keys, str(action.inputs["object_sha"]))
    )
    (again,) = ledger.upload(data).accounts
    assert again.new == 3
    refs = sorted(t.bank_ref or "" for t in ledger.instance.ledger.transactions(ledger.account()))
    assert refs == ["N1", "N2", "N3", "O"]


def test_undo_removes_an_account_the_import_created(ledger: Ledger) -> None:
    done = ledger.upload(camt053(january()))
    assert done.action_id is not None
    ledger.instance.assistant.undo("alex", done.action_id)
    assert ledger.instance.ledger.accounts() == []
    (again,) = ledger.upload(camt053(january()), ledger.household).accounts
    assert (again.scope_id, again.new) == (ledger.household, 5)


# ── one account in two file formats (LED-028) ───────────────────────────────
@pytest.mark.spec("LED-028.c")
@pytest.mark.parametrize("camt_first", [True, False])
def test_the_same_payments_in_another_format(ledger: Ledger, camt_first: bool) -> None:
    shop = fake_iban()
    held = [
        Entry("-10.00", "2027-01-10", "Example Shop", shop, "Order 1", ref="R1"),
        Entry("-20.00", "2027-01-11", "Example Shop", shop, "Order 2", ref="R2"),
        Entry("-20.00", "2027-01-11", "Example Shop", shop, "Order 3", ref="R3"),
    ]
    more = [*held, Entry("-5.00", "2027-01-12", "Example Cafe", ref="R4")]
    write = [camt053, mt940] if camt_first else [mt940, camt053]
    first = write[0](Statement(id="1", entries=held))
    second = write[1](Statement(id="2", entries=more))
    ledger.upload(first, name="first")
    (done,) = ledger.upload(second, name="second").accounts
    assert (done.new, done.known) == (1, 3)
    (again,) = ledger.upload(second, name="second").accounts
    assert (again.new, again.known) == (0, 4)
    found = ledger.instance.ledger.transactions(ledger.account())
    assert sorted(t.amount_minor for t in found) == [-2000, -2000, -1000, -500]
    both = next(t for t in found if t.amount_minor == -1000)
    opened = ledger.instance.ledger.transaction(both.item_id)
    assert opened is not None
    assert opened[1].filename == "first" and "second" in opened[1].also


@pytest.mark.spec("LED-028.d")
def test_undoing_one_of_two_formats(ledger: Ledger) -> None:
    camt, mt = camt053(january()), mt940(january(refs=False))
    first = ledger.upload(camt)
    second = ledger.upload(mt, name="statement.sta")
    assert first.action_id is not None and second.action_id is not None
    undo = ledger.instance.assistant.undo
    undo("alex", first.action_id)
    assert len(ledger.descriptions()) == 5  # the MT940 file still holds them
    for data in (mt, camt):
        (again,) = ledger.upload(data).accounts
        assert (again.new, again.known) == (0, 5)
    undo("alex", second.action_id)
    assert len(ledger.descriptions()) == 5  # the later imports still hold them


def test_undoing_both_formats_leaves_nothing(ledger: Ledger) -> None:
    first = ledger.upload(camt053(january()))
    second = ledger.upload(mt940(january(refs=False)), name="statement.sta")
    assert first.action_id is not None and second.action_id is not None
    ledger.instance.assistant.undo("alex", first.action_id)
    ledger.instance.assistant.undo("alex", second.action_id)
    assert all(a.transactions == 0 for a in ledger.instance.ledger.accounts())
    (again,) = ledger.upload(mt940(january(refs=False)), name="statement.sta").accounts
    assert again.new == 5


def test_payments_the_other_format_tells_apart_stay_apart(ledger: Ledger) -> None:
    """Another counterparty IBAN on the same day and amount is another payment (P4)."""
    one, other = (Entry("-10.00", "2027-01-10", "Shop", fake_iban()) for _ in range(2))
    ledger.upload(camt053(Statement(id="1", entries=[one])))
    (done,) = ledger.upload(mt940(Statement(id="2", entries=[other]))).accounts
    assert (done.new, done.known) == (1, 0)
