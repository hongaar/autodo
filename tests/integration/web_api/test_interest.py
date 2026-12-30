"""Interest a bank adds to the balance without a payment (LED-029, LED-038 to
LED-041, SEB-011).

Each test is a bank read by the fake Enable Banking, one fetch a day, seen through Money's and
Today's own answers. IBANs are made at runtime with the bank code ``FAKE``; amounts are synthetic.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.ledger import IMPORT
from tests.fixtures.banks import Account, FakeEnableBanking, Tx
from tests.fixtures.scopes import line
from tests.fixtures.site import ORIGIN, Site
from tests.fixtures.synthetic.camt import Entry, Statement, camt053

APP_ID = "1a2b3c4d-0000-4000-8000-000000000001"
BACK = "https://autodo.example.com/api/office/connections/bank/back"
NAME = "Euro balance"


@dataclass
class Bank:
    """One account at a bank, fetched once a day at 03:10."""

    site: Site
    app: TestClient
    eb: FakeEnableBanking
    held: Account
    connection: int = 0

    def connect(self, name: str) -> None:
        banks = self.site.instance.banks
        made = banks.finish("alex", self.eb.sign_in(banks.start("alex", name, "NL", BACK)))
        scope = self.site.instance.scopes.areas()[0].id
        banks.set_areas("alex", made.id, {link.id: scope for link in made.links})
        self.connection = made.id

    def on(self, day: str, balance: str | None = None, *payments: Tx) -> None:
        """The fetch of ``day``, with the balance the bank reports and what was booked new."""
        self.today(day)
        self.held.transactions += payments
        self.held.balance = balance
        reason = self.site.instance.banks.fetch(self.connection)
        assert reason is None, reason

    def today(self, day: str) -> None:
        self.eb.today = date.fromisoformat(day)
        self.site.clock.now = datetime.combine(self.eb.today, time(3, 10), UTC)
        assert self.site.login(self.app, "alex").status_code == 200  # days later, so again

    # ── what the screens get ────────────────────────────────────────────────
    def get(self, path: str, **params: str) -> Any:
        answer = self.app.get(f"/api{path}", params=params)
        assert answer.status_code == 200, answer.text
        return answer.json()

    def post(self, path: str, body: object = None) -> Any:
        answer = self.app.post(f"/api{path}", json=body, headers={"Origin": ORIGIN})
        assert answer.status_code == 200, answer.text
        return answer.json()

    def account(self) -> dict[str, Any]:
        found = self.get("/money")["accounts"]
        return next(a for a in found if a["number"] == self.held.iban[-4:])

    def off(self) -> tuple[int, str, bool] | None:
        found = self.account()["difference"]
        return None if found is None else (found["amount"]["minor"], found["since"], found["asks"])

    def interest(self) -> int:
        """All interest counted, over every month's line."""
        return sum(r["amount"]["minor"] for r in self.lines() if r["interest"])

    def lines(self) -> list[dict[str, Any]]:
        return self.get("/money/payments", account=self.account()["id"])["rows"]

    def payments(self) -> list[int]:
        return [r["amount"]["minor"] for r in self.lines() if not r["interest"]]

    def questions(self) -> list[dict[str, Any]]:
        cards = self.get("/today")["cards"]
        return [c for c in cards if c["asks"] and c["asks"]["kind"] == "interest"]

    def change(self, interest: str) -> str:
        body = {"name": NAME, "kind": "everyday", "interest": interest}
        return self.post(f"/money/accounts/{self.account()['id']}", body)["undo"]

    def say(self, what: str) -> str:
        return self.post(f"/money/accounts/{self.account()['id']}/difference", {"what": what})[
            "undo"
        ]

    def undo(self, press: str) -> None:
        self.post("/money/undo", {"undo": press})

    def answer(self, answer: str) -> str:
        (card,) = self.questions()
        self.post(f"/today/cards/{card['id']}/answer", {"answer": answer})
        return card["id"]


Open = Callable[..., Bank]


@pytest.fixture
def opened(site: Site) -> Open:
    """An account connected and fetched for the first time on a day."""
    instance = site.instance
    app = site.logged_in()
    nets = instance.options.bank_networks
    assert nets is not None
    eb = nets["enable-banking"]
    assert isinstance(eb, FakeEnableBanking)
    if not instance.scopes.areas():
        instance.scopes.add_scope("alex", "Household")

    def make(day: str, bank: str = "Fakebank", opening: str = "1000.00") -> Bank:
        found = Bank(site, app, eb, Account(NAME, opening=opening))
        eb.with_bank(bank, found.held)
        found.today(day)
        if not instance.banks.setup().ready:
            setup = instance.banks.start_setup("alex")
            eb.public_pem, eb.app_id = setup.public_key, APP_ID
            instance.banks.set_app_id("alex", APP_ID)
        found.connect(bank)
        found.on(day)
        return found

    return make


# ── a fetch that does not add up (LED-029) ──────────────────────────────────
@pytest.mark.spec("LED-029.b")
def test_payments_come_in_and_the_rest_is_a_difference(opened: Open) -> None:
    bank = opened("2026-12-16")
    bank.on("2026-12-17", "926.50", Tx("-123.45", "2026-12-17"), Tx("50.00", "2026-12-17"))
    assert sorted(bank.payments()) == [-12345, 5000]
    assert bank.account()["balance"]["minor"] == 92650
    assert bank.off() == (-5, "2026-12-17", False)
    banks = bank.site.instance.banks
    assert banks.status(banks.connection(bank.connection)).state == "fine"


def test_a_payment_that_comes_late_explains_it(opened: Open) -> None:
    bank = opened("2026-12-10")
    bank.on("2026-12-11", "980.00")
    bank.on("2026-12-14", "980.00")
    assert bank.off() == (-2000, "2026-12-11", False)
    bank.on("2026-12-15", "980.00", Tx("-20.00", "2026-12-11"))  # booked days back
    assert bank.off() is None and bank.payments() == [-2000]


def test_a_statement_file_explains_it(opened: Open) -> None:
    bank = opened("2026-12-10")
    bank.on("2026-12-12", "980.00")
    paid = Entry("-20.00", "2026-12-11", "Example Shop")
    file = Statement(
        iban=bank.held.iban,
        id="2026-12",
        start="2026-12-11",
        end="2026-12-11",
        opening="1000.00",
        entries=[paid],
    )
    scope = bank.site.instance.scopes.areas()[0].id
    bank.site.instance.ledger.upload("alex", scope, "dec.xml", camt053(file))
    assert bank.off() is None


def test_a_payment_booked_after_the_fetch_of_its_day_is_no_difference(opened: Open) -> None:
    bank = opened("2026-12-10")
    bank.on("2026-12-11")
    bank.on("2026-12-12", None, Tx("-5.00", "2026-12-11"))
    assert bank.off() is None
    bank.on("2026-12-13", "990.00")
    assert bank.off() == (-500, "2026-12-13", False)


# ── interest only in the balance (LED-038) ──────────────────────────────────
@pytest.mark.spec("LED-038.a")
def test_interest_after_a_holiday(opened: Open) -> None:
    bank = opened("2026-12-29")
    bank.change("balance")
    bank.on("2026-12-30", "980.35", Tx("-20.00", "2026-12-30"))
    assert bank.payments() == [-2000] and bank.interest() == 35
    assert bank.off() is None and bank.questions() == []
    with bank.site.instance.store.session() as session:
        (event,) = [e for e in session.list_events(0, 200) if e.code == "interest.counted"]
    assert "0.35 EUR" in line(event) and NAME in line(event)


@pytest.mark.spec("LED-038.b")
def test_too_much_for_interest(opened: Open) -> None:
    bank = opened("2026-12-29")
    bank.change("balance")
    bank.on("2026-12-30", "1025.00")
    assert bank.interest() == 0 and bank.off() == (2500, "2026-12-30", False)


@pytest.mark.spec("LED-038.c")
def test_a_payment_that_was_pending(opened: Open) -> None:
    bank = opened("2026-12-28")
    bank.change("balance")
    bank.on("2026-12-29", "999.65")
    assert bank.interest() == -35 and bank.off() is None
    bank.on("2026-12-30", "999.65", Tx("-0.35", "2026-12-29"))
    assert bank.payments() == [-35] and bank.off() is None
    assert [r for r in bank.lines() if r["interest"]] == []  # 0.00 in all is no line


@pytest.mark.spec("LED-038.d")
def test_not_interest_after_all(opened: Open) -> None:
    bank = opened("2026-12-29")
    bank.change("balance")
    bank.on("2026-12-30", "1000.35")
    assert bank.interest() == 35
    undo = bank.change("payment")
    assert bank.interest() == 0 and bank.off() == (35, "2026-12-30", False)
    assert bank.account()["interest_in"] == "payment"
    bank.undo(undo)
    assert bank.interest() == 35 and bank.off() is None


def test_undoing_a_fetch_takes_its_interest_along(opened: Open) -> None:
    bank = opened("2026-12-28")
    bank.change("balance")
    bank.on("2026-12-29", "1000.10")
    bank.on("2026-12-30", "1000.20")
    assert bank.interest() == 20
    instance = bank.site.instance
    with instance.store.session() as session:
        last = max(a.id for a in session.actions(limit=50) if a.tool == IMPORT)
    instance.assistant.undo("alex", last)
    assert bank.interest() == 10 and bank.off() is None
    bank.on("2026-12-30", "1000.20")
    assert bank.interest() == 20


def test_investments_have_no_difference_and_no_interest(opened: Open) -> None:
    bank = opened("2026-12-28", "Wise")
    account = bank.account()["id"]
    bank.post(f"/money/accounts/{account}", {"name": NAME, "kind": "investments"})
    bank.on("2026-12-29", "1000.35")
    assert bank.off() is None and bank.questions() == []
    assert not bank.account()["can_ask"]
    bank.post(f"/money/accounts/{account}", {"name": NAME, "kind": "savings"})
    bank.on("2026-12-30", "1000.45")
    assert bank.off() == (10, "2026-12-30", False)  # counted from the last fetch as investments


# ── one line of interest a month (LED-039) ──────────────────────────────────
@pytest.mark.spec("LED-039.a")
def test_three_days_one_line(opened: Open) -> None:
    bank = opened("2026-12-26")
    bank.change("balance")
    bank.on("2026-12-27", "1000.06")
    bank.on("2026-12-28", "1000.12")
    bank.on("2026-12-29", "1000.30")
    (row,) = bank.lines()
    assert (row["amount"]["minor"], row["category"]["key"]) == (30, "income")
    assert (row["interest"], row["day"], row["state"]) == (
        "growing",
        "2026-12-29",
        "no_paper_needed",
    )
    assert bank.account()["interest"]["minor"] == 30
    categories = bank.get("/money/categories")["categories"]
    income = next(c["id"] for c in categories if c["key"] == "income")
    other = next(c["id"] for c in categories if c["key"] == "groceries")
    assert bank.get("/money/payments", category=income)["rows"] == [row]
    assert bank.get("/money/payments", category=other)["rows"] == []


def test_a_new_month_is_a_new_line_and_savings_add_it_to_their_interest(opened: Open) -> None:
    bank = opened("2026-12-30")
    account = bank.account()["id"]
    body = {"name": NAME, "kind": "savings", "interest": "balance"}
    bank.post(f"/money/accounts/{account}", body)
    bank.on("2026-12-31", "1000.10")
    bank.on("2027-01-01", "1000.25")
    rows = [(r["id"], r["amount"]["minor"], r["interest"]) for r in bank.lines()]
    key = account.removeprefix("bank:")
    assert rows == [
        (f"interest:{key}:2027-01", 15, "growing"),
        (f"interest:{key}:2026-12", 10, "whole"),
    ]
    assert bank.account()["did"]["interest"]["minor"] == 15  # this calendar year


@pytest.mark.spec("LED-039.b")
def test_how_it_was_worked_out(opened: Open) -> None:
    bank = opened("2026-12-26", opening="980.00")
    bank.change("balance")
    bank.on("2026-12-27", "980.10")
    bank.on("2026-12-29", "980.30")
    (row,) = bank.lines()
    _, account, month = row["id"].split(":")
    found = bank.get(f"/money/interest/{account}/{month}")
    assert found["row"] == row
    assert (found["balance"]["minor"], found["without"]["minor"]) == (98030, 98000)
    assert (found["start"], found["end"]) == ("2026-12-26", "2026-12-29")
    assert found["account_name"] == NAME
    told = [(s["at"][:16], s["who"], s["facts"]) for s in found["steps"]]
    assert told == [
        ("2026-12-29T03:10", "autodo", {"minor": "20", "currency": "EUR", "bank": "Fakebank"}),
        ("2026-12-27T03:10", "autodo", {"minor": "10", "currency": "EUR", "bank": "Fakebank"}),
    ]
    assert bank.app.get(f"/api/money/interest/{account}/2026-11").status_code == 404


# ── a difference on an account (LED-040) ────────────────────────────────────
def _off_since_the_first(opened: Open) -> Bank:
    bank = opened("2026-11-30")
    bank.on("2026-12-01", "1001.09")
    return bank


@pytest.mark.spec("LED-040.a")
def test_asked_after_a_week(opened: Open) -> None:
    bank = _off_since_the_first(opened)
    bank.on("2026-12-02", "1001.09")
    assert bank.off() == (109, "2026-12-01", False) and bank.get("/today")["cards"] == []
    bank.on("2026-12-09", "1001.09")
    assert bank.off() == (109, "2026-12-01", True) and bank.get("/today")["cards"] == []


@pytest.mark.spec("LED-040.b")
def test_it_is_interest(opened: Open) -> None:
    bank = _off_since_the_first(opened)
    bank.on("2026-12-09", "1001.09")
    bank.say("interest")
    assert bank.off() is None
    bank.on("2026-12-10", "1001.21")
    (row,) = bank.lines()
    assert (row["day"][:7], row["amount"]["minor"]) == ("2026-12", 121)
    assert bank.off() is None


@pytest.mark.spec("LED-040.c")
def test_use_the_banks_balance(opened: Open) -> None:
    bank = _off_since_the_first(opened)
    bank.on("2026-12-09", "1001.09")
    undo = bank.say("balance")
    assert bank.off() is None and bank.interest() == 0
    bank.undo(undo)
    assert bank.off() == (109, "2026-12-01", True)
    bank.say("balance")
    bank.on("2026-12-10", "1001.59")
    assert bank.off() == (50, "2026-12-10", False)


# ── asked once on Today (LED-041, SEB-011) ──────────────────────────────────
@pytest.mark.spec("LED-041.a")
def test_yes_and_never_again(opened: Open) -> None:
    bank = opened("2026-12-16", "Wise")
    bank.on("2026-12-17", "1000.35")
    (card,) = bank.questions()
    assert card["asks"] == {
        "kind": "interest",
        "one": NAME,
        "other": "Wise",
        "amount": {"minor": 35, "currency": "EUR"},
    }
    assert [a["id"] for a in card["answers"]] == ["yes", "no"]
    bank.answer("yes")
    assert bank.questions() == [] and bank.interest() == 35
    bank.on("2026-12-18", "1000.41")
    assert bank.questions() == []
    bank.on("2026-12-19", "1000.47")
    assert bank.questions() == [] and bank.interest() == 47


@pytest.mark.spec("LED-041.b")
def test_no(opened: Open) -> None:
    bank = opened("2026-12-16", "Wise")
    bank.on("2026-12-17", "1000.35")
    bank.answer("no")
    bank.on("2026-12-18", "1000.41")
    assert bank.interest() == 0 and bank.off() == (41, "2026-12-17", False)
    assert bank.questions() == []


@pytest.mark.spec("LED-041.c")
def test_not_answered_yet(opened: Open) -> None:
    bank = opened("2026-12-16", "Wise")
    bank.on("2026-12-17", "1000.35")
    bank.on("2026-12-18", "988.41", Tx("-12.00", "2026-12-18"))
    assert bank.payments() == [-1200]
    (card,) = bank.questions()
    assert card["asks"]["amount"]["minor"] == 41


@pytest.mark.parametrize("answer", ["yes", "no"])
def test_the_answer_is_undone(opened: Open, answer: str) -> None:
    bank = opened("2026-12-16", "Wise")
    bank.on("2026-12-17", "1000.35")
    card = bank.answer(answer)
    bank.post(f"/today/cards/{card}/undo")
    assert [c["id"] for c in bank.questions()] == [card]
    assert bank.interest() == 0 and bank.account()["interest_in"] is None


def test_too_much_for_interest_is_not_asked(opened: Open) -> None:
    bank = opened("2026-12-16", "Wise")
    bank.on("2026-12-17", "1050.00")
    assert bank.questions() == [] and bank.off() == (5000, "2026-12-17", False)


@pytest.mark.spec("SEB-011.a")
def test_wise_and_another_bank(opened: Open) -> None:
    both = [opened("2026-12-16", name) for name in ("Wise", "Fakebank")]
    for bank in both:
        bank.on("2026-12-17", "1000.35")
        assert bank.off() == (35, "2026-12-17", False) and bank.interest() == 0
    (card,) = both[0].questions()
    assert card["asks"]["other"] == "Wise"
