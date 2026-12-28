"""What the bank adapters send, and nothing else (SEB-004, SRB-003, ST2-003,
CON-023.b).

The network is a fake Enable Banking, Revolut Business and Trading 212; no request leaves the test.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import httpx2
import pytest

from autodo.adapters.banks.enable_banking import EnableBanking, make_key_pair, signed_token
from autodo.adapters.banks.guard import Allowed, NotAllowed
from autodo.adapters.banks.revolut_business import ALLOWED, HOST, RevolutBusiness
from autodo.adapters.banks.trading212 import Trading212
from autodo.adapters.net.onehost import Refused
from autodo.ports.banks import BankError, BankRefused, BankUnreachable
from tests.fixtures.banks import Account, FakeEnableBanking, FakeRevolut, FakeTrading212, Tx

APP_ID = "1a2b3c4d-0000-4000-8000-000000000001"


def _enable_banking() -> tuple[FakeEnableBanking, EnableBanking]:
    private, public = make_key_pair()
    current = Account(
        "Current account",
        transactions=[
            Tx("-123.45", "2026-12-10"),
            Tx("50.00", "2026-12-11", counterparty="Example Employer", text="Salary"),
            Tx("-9.99", None, status="PDNG"),
        ],
    )
    savings = Account("Savings account", opening="2500.00")
    fake = FakeEnableBanking(public_pem=public, app_id=APP_ID).with_bank(
        "Fakebank", current, savings
    )
    return fake, EnableBanking(APP_ID, private, fake, today=fake.today)


def _connect(fake: FakeEnableBanking, api: EnableBanking):
    [bank] = [b for b in api.banks("NL") if b.name == "Fakebank"]
    url = api.start(
        bank, datetime(2027, 6, 14, tzinfo=UTC), "state-1", "https://autodo.example.com/back"
    )
    landed = httpx2.URL(fake.sign_in(url))
    return api.open_session(landed.params["code"])


@pytest.mark.spec("SEB-004.a")
def test_enable_banking_only_reads() -> None:
    fake, api = _enable_banking()
    session = _connect(fake, api)
    current = session.accounts[0]
    fetched = api.fetch(current, date(2026, 12, 1))
    _connect(fake, api)  # renewing is the same sign-in again
    api.close_session(session.id)
    with api._client() as http, pytest.raises(NotAllowed):  # pyright: ignore[reportPrivateUsage]
        http.post("/payments", json={"amount": "1.00"})
    sent = {(r.method, r.url.path.split("/")[1]) for r in fake.requests}
    assert sent == {
        ("GET", "aspsps"),
        ("POST", "auth"),
        ("POST", "sessions"),
        ("GET", "accounts"),
        ("DELETE", "sessions"),
    }
    assert all(r.url.path != "/payments" for r in fake.requests)
    assert fake.auths[0]["access"] == {"valid_until": "2027-06-14T00:00:00+00:00"}
    assert set(fake.auths[0]) == {"access", "aspsp", "state", "redirect_url", "psu_type"}
    assert [e.amount_minor for e in fetched.entries] == [-12345, 5000]  # pending left out
    assert fetched.balance.amount_minor == 92655


def test_enable_banking_signs_every_request_with_the_application_id() -> None:
    fake, api = _enable_banking()
    _connect(fake, api)
    other_private, _ = make_key_pair()
    forged = EnableBanking(APP_ID, other_private, fake)
    with pytest.raises(BankRefused):
        forged.banks("NL")
    token = signed_token(APP_ID, make_key_pair()[0], now=0)
    assert token.count(".") == 2


def test_enable_banking_reads_every_page_and_maps_amounts() -> None:
    fake, api = _enable_banking()
    fake.page_size = 1
    session = _connect(fake, api)
    fetched = api.fetch(session.accounts[0], date(2026, 12, 1))
    salary = fetched.entries[1]
    assert (salary.amount_minor, salary.counterparty, salary.description) == (
        5000,
        "Example Employer",
        "Salary",
    )
    assert [e.position for e in fetched.entries] == [1, 2]
    assert b"continuation_key" in fetched.raw


@pytest.mark.spec("CON-023.b")
def test_bank_adapters_reach_only_their_host() -> None:
    fake, api = _enable_banking()
    with api._client() as http, pytest.raises(Refused):  # pyright: ignore[reportPrivateUsage]
        http.get("https://other.example.net/aspsps")
    assert fake.requests == []
    assert api.host == "api.enablebanking.com"
    assert RevolutBusiness("k").host == "b2b.revolut.com"
    broker, t212 = _trading212()
    with t212._client() as http, pytest.raises(Refused):  # pyright: ignore[reportPrivateUsage]
        http.get("https://other.example.net/api/v0/equity/account/summary")
    assert broker.requests == []
    assert t212.host == "live.trading212.com"


def test_enable_banking_unreachable_is_a_bank_error() -> None:
    fake, api = _enable_banking()
    fake.down = True
    with pytest.raises(BankError, match="could not be reached"):
        api.banks("NL")


def _revolut() -> tuple[FakeRevolut, RevolutBusiness]:
    account = Account(
        "Main",
        currency="EUR",
        opening="200.00",
        transactions=[
            Tx("-20.00", "2026-12-09", counterparty="Example Hosting"),
            Tx("120.50", "2026-12-10", counterparty="Example Client"),
            Tx("-5.00", "2026-12-11", status="PDNG"),
        ],
    )
    fake = FakeRevolut(accounts=[account])
    return fake, RevolutBusiness(fake.key, fake, today=date(2026, 12, 16))


@pytest.mark.spec("SRB-003.a")
def test_revolut_only_reads() -> None:
    fake, api = _revolut()
    [account] = api.accounts()
    fetched = api.fetch(account, date(2026, 12, 1))
    assert [e.amount_minor for e in fetched.entries] == [-2000, 12050]
    assert fetched.balance.amount_minor == 30050
    with httpx2.Client(transport=Allowed(HOST, ALLOWED, fake)) as http, pytest.raises(NotAllowed):
        http.post(f"https://{HOST}/api/1.0/pay", json={"amount": 1})
    assert {r.method for r in fake.requests} == {"GET"}
    assert all("/pay" not in r.url.path for r in fake.requests)


def test_revolut_refused_key() -> None:
    fake, _ = _revolut()
    with pytest.raises(BankRefused, match="refused the key"):
        RevolutBusiness("wrong-key-0000", fake).accounts()


def _trading212() -> tuple[FakeTrading212, Trading212]:
    fake = FakeTrading212(invested="2900.123456", cash={"availableToTrade": "250.40"})
    fake.move("DEPOSIT", "3000.00", "2026-11-01")
    fake.payout("6.40", "2026-12-01")
    fake.payout("-1.40", "2026-12-02")
    return fake, Trading212(fake.key, fake.secret, fake, today=date(2026, 12, 16), wait=_never)


def _never(seconds: float) -> None:
    raise AssertionError(f"waited {seconds} seconds")


@pytest.mark.spec("ST2-003.a")
def test_trading212_only_reads() -> None:
    fake, api = _trading212()
    [account] = api.accounts()
    fetched = api.fetch(account, None)
    assert [(e.type, e.amount_minor, e.counterparty) for e in fetched.entries] == [
        ("deposit", 300000, "Trading 212"),
        ("dividend", 640, "Example Corp"),
        ("dividend", -140, "Example Corp"),
    ]
    assert fetched.balance.amount_minor == 315052
    assert b"2900.123456" in fetched.raw
    with api._client() as http:  # pyright: ignore[reportPrivateUsage]
        with pytest.raises(NotAllowed):
            http.post("/api/v0/equity/orders/market", json={"ticker": "EXMPL", "quantity": 1})
        with pytest.raises(NotAllowed):
            http.get("/api/v0/equity/orders")
    assert {(r.method, r.url.path) for r in fake.requests} == {
        ("GET", "/api/v0/equity/account/summary"),
        ("GET", "/api/v0/equity/history/transactions"),
        ("GET", "/api/v0/equity/history/dividends"),
    }


def test_trading212_reads_an_oldest_first_history_to_its_end() -> None:
    fake, api = _trading212()
    [account] = api.accounts()
    for i in range(120):
        fake.payout("0.10", f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}")
    fake.payouts.reverse()  # the fake lists its rows from the last one
    fake.payouts.insert(0, fake.payouts.pop())
    fetched = api.fetch(account, date(2026, 12, 8))
    assert [e.amount_minor for e in fetched.entries] == [640, -140]


def test_trading212_gives_up_when_the_limit_stays() -> None:
    fake, _ = _trading212()
    waited: list[float] = []
    api = Trading212(fake.key, fake.secret, fake, wait=waited.append)
    fake.limited = set(range(1, 1000))
    with pytest.raises(BankUnreachable, match="wait too long"):
        api.accounts()
    assert sum(waited) <= 600
