"""Savings and investment accounts: a kind per account, what they did, the moves between a user's
own accounts, and accounts kept by hand (LED-033 to LED-037, LED-018.b, CAT-006, CAT-007, NW-011 to
NW-013, SUB-020, REC-010, SCM-003).

Every account, name and amount is synthetic; IBANs are made at runtime with the bank code ``FAKE``.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pytest

from autodo.money import NO_PAPER_NEEDED, Did, Holder, MoneyView
from autodo.ports.ledger import Transaction
from autodo.ports.net_worth import Payee
from autodo.scopes import ActionRefused
from tests.fixtures.broker import FakeBroker, Held, Move
from tests.fixtures.categories import Cats, categorised, entry
from tests.fixtures.payment_rows import booked
from tests.fixtures.reconcile import Rec, reconciled
from tests.fixtures.subscriptions import monthly, subscribed
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tests.fixtures.vat import vat_instance

SAVINGS, INVESTMENTS = "savings", "investments"
OWN = ("Between your accounts", "own")
INCOME = ("Income", "income")
BROKER = Payee("name:example broker", "Example Broker")


@dataclass
class Own:
    """An instance with a fake AI model that names every payment, and a fake broker."""

    cats: Cats
    broker: FakeBroker = field(init=False)

    def __post_init__(self) -> None:
        self.broker = FakeBroker(self.cats.instance)

    @property
    def view(self) -> MoneyView:
        return MoneyView(self.cats.instance)

    def category(self, tx: Transaction) -> tuple[str, str] | None:
        return self.cats.category_of(tx.item_id)

    def tx(self, held: Held, amount: int) -> Transaction:
        (found,) = [t for t in self.broker.transactions(held) if t.amount_minor == amount]
        return found

    def shown(self, name: str) -> Holder:
        """The account as Money lists it."""
        (found,) = [a for a in self.view.accounts(None) if a.name == name]
        return found

    def did(self, name: str) -> Did:
        did = self.shown(name).did
        assert did is not None
        return did

    def up(self, name: str) -> int:
        shown = self.shown(name)
        assert shown.minor is not None and shown.did is not None and shown.did.put_in is not None
        return shown.minor - shown.did.put_in

    def worth(self) -> int:
        (figure,) = [f for f in self.view.figures(None) if f.kind == "worth"]
        return figure.minor

    def asked(self) -> list[str]:
        with self.cats.instance.store.session() as session:
            return [a.workload for a in session.list_attempts()]

    def by_hand(
        self,
        name: str,
        value: int,
        on: str,
        kind: str = INVESTMENTS,
        put: int | None = None,
        payees: tuple[Payee, ...] = (),
    ) -> int:
        """Add an account by hand; the action."""
        cats = self.cats
        return cats.instance.net_worth.by_hand.add(
            "alex",
            cats.household,
            name,
            kind,
            "EUR",
            value,
            date.fromisoformat(on),
            put,
            payees,
        )

    def id_of(self, name: str) -> int:
        return int(self.shown(name).id.removeprefix("holding:"))


@pytest.fixture
def own(tmp_path: Path) -> Iterator[Own]:
    with categorised(tmp_path) as cats:
        cats.today("2026-12-09")
        yield Own(cats)


# ── LED-033 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("LED-033.a")
def test_the_bank_says_it_is_savings(own: Own) -> None:
    saving = own.broker.add("Saver", SAVINGS, "500.00")
    plain = own.broker.add("Current account", "everyday", "80.00")
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    assert own.broker.ledger(saving).kind == "savings"
    assert own.broker.ledger(plain).kind == "everyday"


@pytest.mark.spec("LED-033.b")
def test_changed_by_a_user(own: Own) -> None:
    own.cats.model({"Example Shop": "Shopping"})
    held = own.broker.add(
        "Current account", "everyday", "500.00", Move("-500.00", "2026-12-01", who="Example Shop")
    )
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    ledger = own.cats.instance.ledger
    account = own.broker.ledger(held)
    assert own.category(own.tx(held, -50000)) == ("Shopping", "model")

    action = ledger.change_account("alex", account.id, "Holiday savings", SAVINGS)
    assert own.broker.run() is None
    changed = own.broker.ledger(held)
    assert (changed.called, changed.kind) == ("Holiday savings", SAVINGS)
    assert own.category(own.tx(held, -50000)) == OWN

    ledger.undo_change("alex", action)
    back = own.broker.ledger(held)
    assert (back.called, back.kind) == ("Current account", "everyday")
    assert own.category(own.tx(held, -50000)) == ("Shopping", "model")


# ── LED-034, LED-035 ────────────────────────────────────────────────────────────
@pytest.mark.spec("LED-034.a")
def test_the_market_moved(own: Own) -> None:
    held = own.broker.add("Stocks", INVESTMENTS, "1000.00", Move("900.00", "2026-01-05", "deposit"))
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    assert own.broker.asked == [None], "the first fetch asks for everything"

    own.cats.today("2026-12-12")
    held.moves += [Move("100.00", "2026-12-10", "deposit"), Move("6.40", "2026-12-11", "dividend")]
    held.value = "1130.00"
    assert own.broker.run() is None
    account = own.broker.ledger(held)
    assert (account.balance_minor, account.balance_on) == (113000, date(2026, 12, 12))
    assert sorted(t.amount_minor for t in own.broker.transactions(held)) == [640, 10000, 90000]
    assert own.broker.connection is not None
    connection = own.cats.instance.banks.connection(own.broker.connection.id)
    assert connection.last_error is None


@pytest.mark.spec("LED-035.a")
def test_a_dividend_corrected(own: Own) -> None:
    held = own.broker.add("Stocks", INVESTMENTS, "50.00", Move("6.40", "2026-12-01", "dividend"))
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    held.moves.append(Move("-1.40", "2026-12-09", "dividend"))
    assert own.broker.run() is None
    assert sorted(t.amount_minor for t in own.broker.transactions(held)) == [-140, 640]
    assert own.did("Stocks").dividends == 500


@pytest.mark.spec("LED-035.b")
def test_another_currency(own: Own) -> None:
    held = own.broker.add("Stocks", INVESTMENTS, "50.00", Move("6.40", "2026-12-01", "dividend"))
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    held.moves += [
        Move("20.00", "2026-12-09", "deposit"),
        Move("5.00", "2026-12-09", "dividend", currency="USD"),
    ]
    reason = own.broker.run()
    assert reason is not None and "Stocks" in reason and "USD" in reason
    assert [t.amount_minor for t in own.broker.transactions(held)] == [640]
    banks = own.cats.instance.banks
    assert own.broker.connection is not None
    status = banks.status(banks.connection(own.broker.connection.id))
    assert (status.state, status.reason, status.account, status.currency) == (
        "needs_you",
        "currency",
        "Stocks",
        "USD",
    )


# ── LED-036 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("LED-036.a")
def test_what_savings_did(own: Own) -> None:
    own.broker.add(
        "Saver",
        SAVINGS,
        "9000.00",
        Move("12.00", "2025-12-31"),
        Move("261.60", "2026-01-04"),
        Move("2900.00", "2026-03-02"),
        Move("24.80", "2026-12-01"),
    )
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    own.cats.statement(entry("-2900.00", "2026-03-01", "Savings"))
    did = own.did("Saver")
    assert (did.interest, did.moved, did.put_in) == (28640, 290000, None)


def _stocks(own: Own) -> Held:
    held = own.broker.add(
        "Stocks",
        INVESTMENTS,
        "3150.40",
        Move("2000.00", "2025-06-01", "deposit"),
        Move("1000.00", "2026-02-01", "deposit"),
        Move("-200.00", "2026-05-01", "withdrawal"),
        Move("41.20", "2026-06-01", "dividend"),
    )
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    return held


@pytest.mark.spec("LED-036.b")
def test_what_investments_did(own: Own) -> None:
    _stocks(own)
    did = own.did("Stocks")
    assert (did.put_in, did.dividends, did.moved) == (280000, 4120, 80000)
    assert own.up("Stocks") == 35040


@pytest.mark.spec("LED-036.c")
def test_older_deposits(own: Own) -> None:
    account = own.broker.ledger(_stocks(own))
    ledger = own.cats.instance.ledger
    action = ledger.change_account("alex", account.id, "Stocks", INVESTMENTS, 15000)
    assert (own.did("Stocks").put_in, own.up("Stocks")) == (295000, 20040)
    ledger.undo_change("alex", action)
    assert own.did("Stocks").put_in == 280000


# ── LED-037 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("LED-037.b")
def test_a_move_is_listed_once(own: Own) -> None:
    saver = own.broker.add("Saver", SAVINGS, "300.00", Move("300.00", "2026-12-01"))
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    own.cats.statement(entry("-300.00", "2026-12-01", "Savings"))
    everything = own.view.payments(None)
    assert [r.transaction.amount_minor for r in booked(everything)] == [-30000]
    one = own.view.payments(None, account=f"bank:{own.broker.ledger(saver).id}")
    assert [r.transaction.amount_minor for r in booked(one)] == [30000]


# ── LED-018 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("LED-018.b")
def test_savings_in_a_business_need_no_paper(tmp_path: Path) -> None:
    with vat_instance(tmp_path) as vat:
        vat.enable(vat.bv)
        broker = FakeBroker(vat.instance)
        broker.add("Tax savings", SAVINGS, "900.00", Move("9.12", "2027-01-04"))
        broker.connect(vat.bv)
        assert broker.run() is None
        (row,) = booked(MoneyView(vat.instance).payments([vat.bv]))
        assert row.state == NO_PAPER_NEEDED


# ── CAT-006 ─────────────────────────────────────────────────────────────────────
def _saver(own: Own, amount: str, day: str) -> Held:
    held = own.broker.add("Saver", SAVINGS, "1000.00", Move(amount, day))
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    return held


@pytest.mark.spec("CAT-006.a")
def test_the_other_half_comes_later(own: Own) -> None:
    held = _saver(own, "300.00", "2026-12-01")
    into = own.tx(held, 30000)
    assert own.category(into) == INCOME
    (out,) = own.cats.statement(entry("-300.00", "2026-11-30", "Savings"))
    assert own.cats.category_of(out) == OWN
    assert own.category(into) == OWN


@pytest.mark.spec("CAT-006.b")
def test_two_could_fit(own: Own) -> None:
    _saver(own, "50.00", "2026-12-02")
    shops = own.cats.statement(
        entry("-50.00", "2026-12-01", "Example Shop"),
        entry("-50.00", "2026-12-01", "Example Bakery"),
    )
    assert [own.cats.category_of(i) for i in shops] == [None, None]


@pytest.mark.spec("CAT-006.c")
def test_everyday_accounts_are_not_paired(own: Own) -> None:
    (out,) = own.cats.statement(entry("-20.00", "2026-12-01", "Example Shop"))
    (into,) = own.cats.statement(
        entry("20.00", "2026-12-01", "Example Friend"), account=fake_iban()
    )
    assert own.cats.category_of(out) is None
    assert own.cats.category_of(into) == INCOME


@pytest.mark.spec("CAT-006.d")
def test_payments_to_an_account_by_hand(own: Own) -> None:
    own.by_hand("Investments", 100000, "2026-11-30", payees=(BROKER,))
    (paid,) = own.cats.statement(entry("-200.00", "2026-12-01", "Example Broker"))
    assert own.cats.category_of(paid) == OWN


@pytest.mark.spec("CAT-006.e")
def test_a_users_choice_stays(own: Own) -> None:
    into = own.tx(_saver(own, "300.00", "2026-12-01"), 30000)
    own.cats.instance.categories.set("alex", into.item_id, own.cats.named("Income").id)
    own.cats.statement(entry("-300.00", "2026-11-30", "Savings"))
    assert own.category(into) == ("Income", "user")


# ── CAT-007 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("CAT-007.a")
def test_interest_and_dividends_are_income(own: Own) -> None:
    own.cats.model({})
    saver = own.broker.add("Saver", SAVINGS, "1000.00", Move("24.80", "2026-12-01"))
    stocks = own.broker.add(
        "Stocks",
        INVESTMENTS,
        "1000.00",
        Move("6.40", "2026-12-01", "dividend"),
        Move("-1.40", "2026-12-02", "dividend"),
    )
    own.broker.connect(own.cats.household)
    assert own.broker.run() is None
    found = [*own.broker.transactions(saver), *own.broker.transactions(stocks)]
    assert [own.category(t) for t in found] == [INCOME] * 3
    assert own.asked() == []


# ── NW-011 ──────────────────────────────────────────────────────────────────────
@pytest.mark.spec("NW-011.a")
def test_an_account_by_hand_added_and_undone(own: Own) -> None:
    net_worth = own.cats.instance.net_worth
    car = net_worth.add_holding("alex", own.cats.household, "Example car", "asset", "EUR")
    net_worth.record("alex", car, "2026-12-01", "EUR", "1000.00")
    assert own.worth() == 100000

    action = own.by_hand("Holiday savings", 250000, "2026-12-09", SAVINGS)
    shown = own.shown("Holiday savings")
    assert (shown.kind, shown.account_kind, shown.minor, shown.on) == (
        "holding",
        SAVINGS,
        250000,
        date(2026, 12, 9),
    )
    assert own.worth() == 350000

    net_worth.by_hand.undo("alex", action)
    assert [a.name for a in own.view.accounts(None)] == ["Example car"]
    assert own.worth() == 100000


@pytest.mark.spec("NW-011.b")
def test_earlier_payments_count_too(own: Own) -> None:
    own.cats.model({})
    paid = own.cats.statement(
        entry("-200.00", "2026-10-01", "Example Broker"),
        entry("-200.00", "2026-11-01", "Example Broker"),
    )
    assert [own.cats.category_of(i) for i in paid] == [("Other", "model")] * 2
    hand = own.cats.instance.net_worth.by_hand
    assert hand.payees("brok") == [BROKER]
    action = own.by_hand("Investments", 40000, "2026-12-09", payees=(BROKER,))
    assert [own.cats.category_of(i) for i in paid] == [OWN, OWN]
    assert hand.payees("brok") == [], "a payee pays into one account"
    with pytest.raises(ActionRefused):
        own.by_hand("Another", 1000, "2026-12-09", payees=(BROKER,))
    hand.undo("alex", action)
    assert [own.cats.category_of(i) for i in paid] == [("Other", "model")] * 2


# ── NW-012 ──────────────────────────────────────────────────────────────────────
def _investments(own: Own) -> int:
    own.cats.today("2026-11-30")
    own.by_hand("Investments", 1400000, "2026-11-30", put=1180000, payees=(BROKER,))
    own.cats.today("2026-12-09")
    own.cats.statement(entry("-200.00", "2026-12-01", "Example Broker"))
    return own.id_of("Investments")


@pytest.mark.spec("NW-012.a")
def test_moved_in_since(own: Own) -> None:
    _investments(own)
    shown, did = own.shown("Investments"), own.did("Investments")
    assert (shown.minor, shown.on) == (1420000, date(2026, 11, 30))
    assert (did.given, did.added, did.put_in) == (1400000, 20000, 1200000)
    assert own.up("Investments") == 220000
    assert own.worth() == 1420000 + 480000  # the current account the payment left
    (listed,) = booked(own.view.payments(None, account=own.shown("Investments").id))
    assert listed.transaction.payee == "Example Broker"


@pytest.mark.spec("NW-012.b")
def test_an_updated_value(own: Own) -> None:
    held = _investments(own)
    hand = own.cats.instance.net_worth.by_hand
    action = hand.value("alex", held, date(2026, 12, 9), "14650.00")
    assert own.shown("Investments").minor == 1465000
    assert own.up("Investments") == 265000
    found = own.cats.instance.net_worth.holding_view(held)
    assert found is not None and len(found.valuations) == 2
    hand.undo("alex", action)
    assert own.shown("Investments").minor == 1420000


@pytest.mark.spec("NW-012.c")
def test_no_todo_about_an_old_value(own: Own) -> None:
    _investments(own)
    own.cats.today("2027-06-18")
    own.cats.instance.run_job("deadlines")
    assert own.cats.instance.todos.todos() == []


# ── NW-013 ──────────────────────────────────────────────────────────────────────
@pytest.mark.spec("NW-013.a")
def test_removed_and_brought_back(own: Own) -> None:
    own.by_hand("Holiday savings", 100000, "2026-11-01", SAVINGS)
    hand = own.cats.instance.net_worth.by_hand
    held = own.id_of("Holiday savings")
    hand.value("alex", held, date(2026, 12, 1), "1100.00")
    action = hand.remove("alex", held)
    assert own.view.accounts(None) == []
    assert [f for f in own.view.figures(None) if f.kind == "worth"] == []
    hand.undo("alex", action)
    assert own.shown("Holiday savings").minor == 110000
    found = own.cats.instance.net_worth.holding_view(held)
    assert found is not None and len(found.valuations) == 2


@pytest.mark.spec("NW-013.a")
def test_changed_and_undone(own: Own) -> None:
    held = _investments(own)
    hand = own.cats.instance.net_worth.by_hand
    (paid,) = [r.transaction.item_id for r in booked(own.view.payments(None))]
    action = hand.change("alex", held, "Pot", SAVINGS, 500000, ())
    shown = own.shown("Pot")
    assert (shown.account_kind, shown.minor, own.did("Pot").put_in) == (SAVINGS, 1400000, 500000)
    assert own.cats.category_of(paid) != OWN
    hand.undo("alex", action)
    assert own.up("Investments") == 220000
    assert own.cats.category_of(paid) == OWN


# ── SUB-020 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-020.a")
def test_a_monthly_deposit_is_no_subscription(tmp_path: Path) -> None:
    with subscribed(tmp_path) as subs:
        subs.statement(
            "Example Broker",
            *monthly("2026-09-18", "2026-10-18", "2026-11-18", amount="200.00"),
            by_iban=False,
        )
        listed = subs.instance.subscriptions.listed
        assert [s.name for s in listed()] == ["Example Broker"]
        before = subs.instance.todos.todos()
        hand = subs.instance.net_worth.by_hand
        on = subs.instance.clock().date()
        action = hand.add(
            "alex", subs.household, "Investments", INVESTMENTS, "EUR", 60000, on, None, (BROKER,)
        )
        assert listed() == []
        assert subs.instance.todos.todos() == before
        hand.undo("alex", action)
        assert [s.name for s in listed()] == ["Example Broker"]


# ── REC-010 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("REC-010.a")
def test_interest_that_equals_a_bill(tmp_path: Path) -> None:
    with reconciled(tmp_path) as rec:
        _interest_and_bill(rec)


def _interest_and_bill(rec: Rec) -> None:
    today = rec.instance.clock().date().isoformat()
    bill = rec.invoice("Example Plumbing", "24.80", today)
    broker = FakeBroker(rec.instance)
    held = broker.add("Saver", SAVINGS, "1000.00", Move("24.80", today))
    broker.connect(rec.household)
    assert broker.run() is None
    (interest,) = broker.transactions(held)
    assert rec.links(interest.item_id) == rec.links(bill) == []


# ── SCM-003 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SCM-003.a")
def test_a_savings_accounts_statement(own: Own) -> None:
    ledger = own.cats.instance.ledger
    for n in (1, 2):
        stated = Statement(
            iban="",
            other="D 000-00001",
            id=f"SCM-{n}",
            entries=[Entry("24.80", description="Rent")],
        )
        ledger.upload("alex", own.cats.household, f"{n}.xml", camt053(stated))
    (account,) = ledger.accounts([own.cats.household])
    assert (account.iban, account.last4) == ("", "0001")
    assert [t.amount_minor for t in ledger.transactions(account.id)] == [2480]


@pytest.mark.spec("LED-016.a")
def test_an_added_account_is_no_change_in_worth(own: Own) -> None:
    own.cats.statement(entry("-10.00", "2026-10-01", "Example Shop"))

    def change() -> int | None:
        (figure,) = [f for f in own.view.figures(None) if f.kind == "worth"]
        return figure.change

    assert change() == 0
    own.by_hand("Investments", 1400000, "2026-12-09")
    assert change() is None, "its worth a month ago is not known"
