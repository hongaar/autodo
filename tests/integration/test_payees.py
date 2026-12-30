"""Who was really paid: card payments and payment services, for new payments and ones imported
before (LED-031, SUB-018, CAT-002.e, CAT-005).

Synthetic only: IBANs are made at runtime with the bank code ``FAKE`` and every shop is made up."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.subscriptions import ACTIVE, DISMISSED, STOPPED, group_key
from autodo.money import MoneyView
from autodo.ports.categories import Placed
from autodo.ports.subscriptions import Subscription
from tests.fixtures.categories import Cats, categorised, entry
from tests.fixtures.payment_rows import booked
from tests.fixtures.subscriptions import Subs, subscribed
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban

SERVICE = "STICHTING DERDENGELDEN BUCKAROO"
CARD = "BCK*LUNCHROOM ABC 0104 - EXAMPLETOWN - Terminal XX000001 - 17-12-2026 16:21 - CONTACTLOOS"
MANDATE = "NL00ZZZ000000000000 0A1B2C3D4E5F60718293A4B5C6D7E8F9"


@pytest.fixture
def cats(tmp_path: Path) -> Iterator[Cats]:
    with categorised(tmp_path) as found:
        yield found


@pytest.fixture
def subs(tmp_path: Path) -> Iterator[Subs]:
    with subscribed(tmp_path) as found:
        yield found


def card(cats: Cats, booked: str = "2026-12-17") -> int:
    """A card payment as some banks give it: no name, and the account's own IBAN."""
    paid = Entry("-2.65", booked, None, counterparty_iban=cats.account, description=CARD)
    (made,) = cats.statement(paid)
    return made


# ── LED-031 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("LED-031.a")
def test_a_card_payment(cats: Cats) -> None:
    opened = MoneyView(cats.instance).opened(card(cats))
    assert opened is not None
    t = opened.row.transaction
    assert (t.payee, t.payee_iban) == ("LUNCHROOM ABC", None)
    assert (t.counterparty, t.counterparty_iban) == (None, cats.account)
    assert t.description == CARD


@pytest.mark.spec("LED-031.b")
def test_through_a_payment_service(cats: Cats) -> None:
    says = f"{MANDATE} Huurhulp regio Oost: HO-000001 Kosten voor inschrijving"
    (made,) = cats.statement(entry("-7.00", "2026-12-06", SERVICE, fake_iban(), says))
    (row,) = booked(MoneyView(cats.instance).payments(None))
    assert (row.transaction.item_id, row.transaction.payee) == (made, "Huurhulp regio Oost")
    assert row.transaction.counterparty == SERVICE
    assert row.transaction.description == says


@pytest.mark.spec("LED-031.c")
def test_a_service_that_does_not_say(cats: Cats) -> None:
    cats.statement(
        entry("-7.00", "2026-12-06", "Stichting Mollie Payments", fake_iban(), "Order 1234")
    )
    (row,) = booked(MoneyView(cats.instance).payments(None))
    assert row.transaction.payee == "Stichting Mollie Payments"


@pytest.mark.spec("LED-031.d")
def test_found_by_the_shops_name(cats: Cats) -> None:
    made = card(cats)
    cats.instance.run_job("search-reindex")
    hits = cats.instance.search.search("lunchroom").hits
    assert [(h.item_id, h.title) for h in hits] == [(made, "LUNCHROOM ABC")]


@pytest.mark.spec("LED-031.e")
def test_card_payments_that_all_start_the_same(cats: Cats) -> None:
    def says(n: int, amount: str, shop: str) -> str:
        return f"CARD-100000000{n} Card transaction of {amount} EUR issued by {shop} EXAMPLETOWN"

    market, _ = cats.statement(
        Entry("-69.59", "2026-12-06", None, description=says(1, "69.59", "Example Market")),
        Entry("-12.00", "2026-12-06", None, description=says(2, "12.00", "Example Bakery")),
    )
    view = MoneyView(cats.instance)
    rows = booked(view.payments(None))
    assert {r.transaction.payee for r in rows} == {"Example Market", "Example Bakery"}
    opened = view.opened(market)
    assert opened is not None and opened.before is not None
    assert opened.before.count == 1


# ── SUB-018 ─────────────────────────────────────────────────────────────────────
MONTHS = ("2026-09-18", "2026-10-18", "2026-11-18")


def through(subs: Subs, iban: str, *shops: tuple[str, str]) -> None:
    """Three monthly payments to each ``(amount, description)``, all through one service."""
    entries = [
        Entry(f"-{amount}", day, SERVICE, counterparty_iban=iban, description=says)
        for amount, says in shops
        for day in MONTHS
    ]
    subs.upload(
        camt053(
            Statement(
                iban=subs.account,
                id="PAY-1",
                start=MONTHS[0],
                end=MONTHS[-1],
                opening="5000.00",
                entries=entries,
            )
        )
    )


def as_before(subs: Subs, sub: Subscription, iban: str, state: str = ACTIVE) -> None:
    """Keep ``sub`` as it was found when only the bank's name for the other side counted."""
    key = group_key(SERVICE, iban)
    assert key is not None
    with subs.instance.store.session() as session:
        session.put_subscription(
            sub.changed(name=SERVICE, key=key, state=state),
            SERVICE,
            subs.instance.attribution("assistant"),
        )


@pytest.mark.spec("SUB-018.a")
def test_two_shops_through_one_service(subs: Subs) -> None:
    through(
        subs,
        fake_iban(),
        ("7.00", "Huurhulp regio Oost: Kosten"),
        ("12.50", "Example Sports: Lidmaatschap"),
    )
    found = {(s.name, s.minor, s.state) for s in subs.all()}
    assert found == {("Huurhulp regio Oost", 700, ACTIVE), ("Example Sports", 1250, ACTIVE)}


@pytest.mark.spec("SUB-018.b")
@pytest.mark.parametrize("state", [ACTIVE, DISMISSED])
def test_one_that_was_known_by_the_service(subs: Subs, state: str) -> None:
    iban = fake_iban()
    through(subs, iban, ("7.00", "Huurhulp regio Oost: Kosten"))
    (sub,) = subs.all()
    as_before(subs, sub, iban, state)
    subs.instance.subscriptions.check()
    (now,) = subs.all()
    assert (now.item_id, now.name, now.state) == (sub.item_id, "Huurhulp regio Oost", state)
    assert subs.instance.subscriptions.payments(now)
    subs.instance.subscriptions.check()  # once is enough
    assert subs.all() == [now]


@pytest.mark.spec("SUB-018.b")
def test_one_that_mixed_payees_is_stopped(subs: Subs) -> None:
    iban = fake_iban()
    through(subs, iban, ("7.00", "Huurhulp regio Oost: Kosten"))
    (sub,) = subs.all()
    as_before(subs, sub.changed(minor=999), iban)
    subs.instance.subscriptions.check()
    states = {s.name: s.state for s in subs.all()}
    assert states == {SERVICE: STOPPED, "Huurhulp regio Oost": ACTIVE}


# ── CAT-002, CAT-005 ────────────────────────────────────────────────────────────
@pytest.mark.spec("CAT-002.e")
def test_a_card_payment_is_not_between_own_accounts(cats: Cats) -> None:
    assert cats.category_of(card(cats)) is None


@pytest.mark.spec("CAT-005.a")
def test_placed_again(cats: Cats) -> None:
    savings = fake_iban()
    cats.statement(entry("10.00", "2026-11-30", "Opening"), account=savings)
    (moved,) = cats.statement(entry("-300.00", "2026-12-01", "Savings", savings))
    wrong, chosen = card(cats), card(cats, "2026-12-18")
    own = cats.named("Between your accounts")
    with cats.instance.store.session() as session:
        by = cats.instance.attribution("assistant")
        session.place(Placed(wrong, own.id, "own"), by)
        session.place(Placed(chosen, own.id, "user"), by)
    cats.model({"LUNCHROOM ABC": "Eating out"})
    cats.instance.run_job("deadlines")
    assert cats.category_of(wrong) == ("Eating out", "model")
    assert cats.category_of(chosen) == (own.name, "user")
    assert cats.category_of(moved) == (own.name, "own")


@pytest.mark.spec("CAT-005.a")
def test_placed_again_without_a_model(cats: Cats) -> None:
    wrong = card(cats)
    own = cats.named("Between your accounts")
    with cats.instance.store.session() as session:
        session.place(Placed(wrong, own.id, "own"), cats.instance.attribution("assistant"))
    cats.instance.categories.check()
    assert cats.category_of(wrong) is None


def test_a_transfer_to_an_account_removed_since_stays(cats: Cats) -> None:
    savings = fake_iban()
    cats.statement(entry("10.00", "2026-11-30", "Opening"), account=savings)
    (moved,) = cats.statement(entry("-300.00", "2026-12-01", "Savings", savings))
    (account,) = [a for a in cats.instance.ledger.accounts() if a.iban == savings]
    with cats.instance.store.session() as session:
        session.delete_bank_account(account.id, cats.instance.clock())
    cats.instance.categories.check()
    assert cats.category_of(moved) == ("Between your accounts", "own")
