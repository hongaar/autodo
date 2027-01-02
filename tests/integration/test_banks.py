"""Bank connections on an instance: connect, fetch, renew, remove (sources/enable-banking,
sources/revolut-business, sources/trading212, LED-027 to LED-029, JOB-004.d).

Enable Banking, Revolut Business and Trading 212 are fakes; every IBAN is made at runtime
with the bank code ``FAKE`` and every amount is synthetic.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from autodo.adapters.banks.enable_banking import make_key_pair
from autodo.adapters.banks.trading212 import Trading212
from autodo.banks import JOB, ActionRefused, BankService
from autodo.core.redaction import redact
from autodo.instance import Instance
from autodo.ports.banks import BankConnection
from autodo.ports.jobs import JobStatus
from autodo.ports.ledger import Account as LedgerAccount
from autodo.ports.statements import INVESTMENTS
from autodo.ports.todos import TodoState
from autodo.receipt import Receipt
from tests.fixtures.banks import Account, FakeEnableBanking, FakeRevolut, FakeTrading212, Tx
from tests.fixtures.instance import Claimed, Clock, claim
from tests.fixtures.scopes import line
from tests.fixtures.synthetic.camt import Entry as CamtEntry
from tests.fixtures.synthetic.camt import Statement, camt053, fake_iban

APP_ID = "1a2b3c4d-0000-4000-8000-000000000001"
BACK = "https://autodo.example.com/api/office/connections/bank/back"


@dataclass
class Rig:
    claimed: Claimed
    eb: FakeEnableBanking
    rev: FakeRevolut
    t212: FakeTrading212

    @property
    def instance(self) -> Instance:
        return self.claimed.instance

    @property
    def banks(self) -> BankService:
        return self.instance.banks

    @property
    def clock(self) -> Clock:
        return self.claimed.clock

    def area(self, name: str) -> int:
        for scope in self.instance.scopes.scopes():
            if scope.name == name:
                return scope.id
        return self.instance.scopes.add_scope("alex", name).id

    def set_up(self) -> None:
        setup = self.banks.start_setup("alex")
        assert setup.public_key is not None
        self.eb.public_pem, self.eb.app_id = setup.public_key, APP_ID
        self.banks.set_app_id("alex", APP_ID)

    def connect(self, bank: str = "Fakebank", **areas: str | None) -> BankConnection:
        url = self.banks.start("alex", bank, "NL", BACK)
        made = self.banks.finish("alex", self.eb.sign_in(url))
        picks = {link.id: self._pick(link.name, areas) for link in made.links}
        return self.banks.set_areas("alex", made.id, picks)

    def _pick(self, name: str, areas: dict[str, str | None]) -> int | None:
        wanted = areas.get(name.split()[0].lower(), "Household")
        return None if wanted is None else self.area(wanted)

    def run(self) -> tuple[JobStatus, str]:
        done = self.instance.run_job(JOB)
        return done.status, done.message

    def transactions(self, iban: str) -> list[int]:
        for account in self.instance.ledger.accounts():
            if account.iban == iban:
                return [t.amount_minor for t in self.instance.ledger.transactions(account.id)]
        return []

    def balance(self, iban: str) -> tuple[int | None, date | None]:
        for account in self.instance.ledger.accounts():
            if account.iban == iban:
                return account.balance_minor, account.balance_on
        return None, None

    def events(self) -> list[str]:
        with self.instance.store.session() as session:
            return [line(e) for e in session.list_events(0, 200)]


@pytest.fixture
def rig(tmp_path: Path) -> Iterator[Rig]:
    eb = FakeEnableBanking()
    rev = FakeRevolut()
    t212 = FakeTrading212()
    clock = Clock(datetime(2026, 12, 16, 3, 10, tzinfo=UTC))
    claimed = claim(
        tmp_path / "state",
        clock,
        bank_networks={"enable-banking": eb, "revolut-business": rev, "trading212": t212},
    )
    try:
        yield Rig(claimed, eb, rev, t212)
    finally:
        claimed.instance.close()


def _two_accounts(rig: Rig) -> tuple[Account, Account]:
    current = Account(
        "Current account",
        transactions=[
            Tx("-12.50", "2026-12-10", counterparty="Example Grocer"),
            Tx("2000.00", "2026-12-12", counterparty="Example Employer", text="Salary"),
            Tx("-30.00", "2026-12-15", status="PDNG"),
        ],
    )
    savings = Account("Savings account", opening="2500.00")
    rig.eb.with_bank("Fakebank", current, savings)
    return current, savings


# ── setting up (SEB-001) ────────────────────────────────────────────────────
@pytest.mark.spec("SEB-001.a")
def test_only_the_public_key_leaves(rig: Rig, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    setup = rig.banks.start_setup("alex")
    assert setup.public_key is not None and setup.public_key.startswith("-----BEGIN PUBLIC KEY")
    with rig.instance.store.session() as session:
        app = session.bank_app("enable-banking")
    assert app is not None and app[1].splitlines()[0] == " ".join(
        ("-----BEGIN", "PRIVATE", "KEY-----")
    )
    private = app[1]
    assert rig.banks.start_setup("alex").public_key == setup.public_key  # made once
    assert all(private not in e for e in rig.events())
    assert private not in caplog.text
    assert "bank.key_made" in rig.events()


@pytest.mark.spec("SEB-001.b")
def test_the_application_id_is_kept_for_the_next_bank(rig: Rig) -> None:
    _two_accounts(rig)
    rig.eb.with_bank("Testbank", Account("Joint account"))
    rig.set_up()
    rig.connect("Fakebank")
    assert rig.banks.setup().ready
    rig.connect("Testbank")  # no setup again; the fake checks each signature and application id
    assert [c.bank for c in rig.banks.connections()] == ["Fakebank", "Testbank"]
    assert all(r.headers["authorization"].startswith("Bearer ey") for r in rig.eb.requests)


def test_a_wrong_application_id_is_refused(rig: Rig) -> None:
    rig.banks.start_setup("alex")
    with pytest.raises(ActionRefused, match="not an application id"):
        rig.banks.set_app_id("alex", "not-an-id")


# ── connecting (SEB-002, SEB-007) ───────────────────────────────────────────
@pytest.mark.spec("SEB-002.a")
def test_two_accounts_at_one_bank(rig: Rig) -> None:
    current, savings = _two_accounts(rig)
    rig.set_up()
    made = rig.connect("Fakebank")
    household = rig.area("Household")
    assert made.bank == "Fakebank"
    assert [(link.iban, link.scope_id) for link in made.links] == [
        (current.iban, household),
        (savings.iban, household),
    ]
    assert made.valid_until == datetime(2027, 6, 14, tzinfo=UTC)
    [auth] = rig.eb.auths
    until = datetime.fromisoformat(auth["access"]["valid_until"])
    assert set(auth["access"]) == {"valid_until"}  # account information only
    assert (until - rig.clock.now).days <= 180
    assert any(e.startswith("bank.connected") for e in rig.events())


@pytest.mark.spec("SEB-002.b")
def test_the_address_pasted_from_another_device(rig: Rig) -> None:
    _two_accounts(rig)
    rig.set_up()
    url = rig.banks.start("alex", "Fakebank", "NL", BACK)
    landed = rig.eb.sign_in(url)  # on a phone that could not reach autodo
    made = rig.banks.finish("alex", f"  {landed}  ")
    assert made.bank == "Fakebank" and len(made.links) == 2


@pytest.mark.spec("SEB-002.c")
def test_an_address_that_answers_another_request(rig: Rig) -> None:
    _two_accounts(rig)
    rig.set_up()
    with pytest.raises(ActionRefused, match="30 minutes"):
        rig.banks.finish("alex", f"{BACK}?state=someone-else&code=code-1")
    url = rig.banks.start("alex", "Fakebank", "NL", BACK)
    landed = rig.eb.sign_in(url)
    rig.clock.advance(minutes=31)
    with pytest.raises(ActionRefused, match="30 minutes"):
        rig.banks.finish("alex", landed)
    assert not any(r.url.path == "/sessions" for r in rig.eb.requests)
    assert rig.banks.connections() == []


@pytest.mark.spec("SEB-010.a")
def test_accounts_not_linked_at_enable_banking(rig: Rig) -> None:
    current, savings = _two_accounts(rig)
    current.linked = savings.linked = False
    rig.set_up()
    url = rig.banks.start("alex", "Fakebank", "NL", BACK)
    with pytest.raises(ActionRefused) as refused:
        rig.banks.finish("alex", rig.eb.sign_in(url))
    assert refused.value.code == "no_accounts"
    assert rig.banks.connections() == []
    assert len(rig.eb.closed) == 1 and rig.eb.sessions == {}
    current.linked = True
    assert [link.iban for link in rig.connect("Fakebank").links] == [current.iban]


@pytest.mark.spec("SEB-010.a")
def test_renewing_without_accounts_changes_nothing(rig: Rig) -> None:
    current, savings = _two_accounts(rig)
    rig.set_up()
    before = rig.connect("Fakebank")
    current.linked = savings.linked = False
    url = rig.banks.start("alex", "Fakebank", "NL", BACK, before.id)
    with pytest.raises(ActionRefused):
        rig.banks.finish("alex", rig.eb.sign_in(url))
    assert rig.banks.connection(before.id) == before
    assert before.session_id in rig.eb.sessions


def _currencies(rig: Rig) -> tuple[Account, Account]:
    current = Account("Current account", transactions=[Tx("-12.50", "2026-12-10")])
    dollars = Account(
        "Dollar balance", iban="", currency="USD", transactions=[Tx("40.00", "2026-12-11")]
    )
    rig.eb.with_bank("Fakebank", current, dollars)
    rig.set_up()
    return current, dollars


def _held(rig: Rig) -> dict[str, tuple[str, int | None, list[int]]]:
    """Per account in the ledger, by currency: its name, balance and transactions."""
    ledger = rig.instance.ledger
    return {
        a.currency: (
            a.name,
            a.balance_minor,
            [t.amount_minor for t in ledger.transactions(a.id)],
        )
        for a in ledger.accounts([rig.area("Household")])
    }


@pytest.mark.spec("SEB-009.a")
def test_a_currency_balance_without_an_iban(rig: Rig) -> None:
    _current, dollars = _currencies(rig)
    made = rig.connect("Fakebank")
    link = next(lk for lk in made.links if lk.currency == "USD")
    assert (link.iban, link.reference, link.name) == ("", dollars.hash, "Dollar balance")
    assert link.last4, "the end of the number the bank gives"
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert _held(rig) == {
        "EUR": ("Current account", 98750, [-1250]),
        "USD": ("Dollar balance", 104000, [4000]),
    }


@pytest.mark.spec("SEB-009.b")
def test_renewing_finds_the_accounts_again(rig: Rig) -> None:
    rig.eb.new_ids = True
    current, dollars = _currencies(rig)
    made = rig.connect("Fakebank")
    assert rig.run()[0] is JobStatus.SUCCEEDED
    url = rig.banks.start("alex", "Fakebank", "NL", BACK, connection_id=made.id)
    renewed = rig.banks.finish("alex", rig.eb.sign_in(url))
    assert [lk.uid for lk in renewed.links] == [current.uid, dollars.uid]
    assert [(lk.id, lk.key, lk.scope_id) for lk in renewed.links] == [
        (lk.id, lk.key, rig.area("Household")) for lk in made.links
    ]
    current.transactions.append(Tx("-7.50", "2026-12-16"))
    dollars.transactions.append(Tx("5.00", "2026-12-16"))
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert {c: (minor, sorted(txs)) for c, (_, minor, txs) in _held(rig).items()} == {
        "EUR": (98000, [-1250, -750]),
        "USD": (104500, [500, 4000]),
    }


@pytest.mark.spec("LED-008.c")
def test_two_accounts_without_an_iban(rig: Rig) -> None:
    rig.eb.with_bank(
        "Fakebank",
        Account("Dollars", iban="", currency="USD", transactions=[Tx("40.00", "2026-12-15")]),
        Account("Pounds", iban="", currency="GBP", transactions=[Tx("30.00", "2026-12-15")]),
    )
    rig.set_up()
    rig.connect("Fakebank")
    for _ in range(2):
        assert rig.run()[0] is JobStatus.SUCCEEDED
    assert _held(rig) == {
        "USD": ("Dollars", 104000, [4000]),
        "GBP": ("Pounds", 103000, [3000]),
    }


@pytest.mark.spec("LED-033.a", "SEB-009.a")
def test_the_bank_marks_an_account_as_savings(rig: Rig) -> None:
    rig.eb.with_bank("Fakebank", Account("Saver", iban="", kind="SVGS"), Account("Current"))
    rig.set_up()
    rig.connect("Fakebank")
    assert rig.run()[0] is JobStatus.SUCCEEDED
    kinds = {a.name: a.kind for a in rig.instance.ledger.accounts()}
    assert kinds == {"Saver": "savings", "Current": "everyday"}


@pytest.mark.spec("SEB-007.a")
def test_a_business_account_carries_a_warning(rig: Rig) -> None:
    rig.eb.with_bank(
        "Fakebank", Account("Personal account"), Account("Business account", usage="ORGA")
    )
    rig.set_up()
    made = rig.connect("Fakebank", business="Business")
    assert [(link.name, link.business) for link in made.links] == [
        ("Personal account", False),
        ("Business account", True),
    ]
    assert all(link.scope_id is not None for link in made.links)


@pytest.mark.spec("SEB-007.b")
def test_an_account_left_out(rig: Rig) -> None:
    current, savings = _two_accounts(rig)
    rig.set_up()
    rig.connect("Fakebank", savings=None)
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert rig.transactions(current.iban) == [200000, -1250]
    assert rig.transactions(savings.iban) == []
    asked = {
        r.url.path.split("/")[2] for r in rig.eb.requests if r.url.path.startswith("/accounts")
    }
    assert asked == {current.uid}


# ── fetching (SEB-003, LED-027, LED-029) ────────────────────────────────────
@pytest.mark.spec("SEB-003.a")
def test_booked_payments_only(rig: Rig) -> None:
    current, _ = _two_accounts(rig)
    rig.set_up()
    rig.connect("Fakebank")
    assert JOB in rig.instance.job_intervals()  # 03:10, at night
    rig.clock.now = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)
    assert JOB not in rig.instance.job_intervals()  # not in the day
    rig.clock.now = datetime(2026, 12, 16, 3, 10, tzinfo=UTC)
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert rig.transactions(current.iban) == [200000, -1250]
    current.transactions[2] = Tx("-30.00", "2026-12-16")
    rig.clock.advance(days=1)
    rig.eb.today = date(2026, 12, 17)
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert rig.transactions(current.iban) == [-3000, 200000, -1250]


@pytest.mark.spec("SEB-003.b", "LED-027.a")
def test_only_what_is_new(rig: Rig) -> None:
    current, _ = _two_accounts(rig)
    current.transactions = [Tx(f"-{n}.00", f"2026-12-{10 + n}") for n in range(1, 5)]
    rig.set_up()
    rig.connect("Fakebank", savings=None)
    rig.run()
    current.transactions.append(Tx("-7.00", "2026-12-16"))
    rig.clock.advance(days=1)
    rig.eb.today = date(2026, 12, 17)
    before = len(rig.eb.requests)
    rig.run()
    [asked] = [r for r in rig.eb.requests[before:] if r.url.path.endswith("/transactions")]
    assert asked.url.params["date_from"] == "2026-12-16"  # from yesterday's fetch on
    assert len(rig.transactions(current.iban)) == 5
    imports = [e for e in reversed(rig.events()) if e.startswith("statement.imported")]
    assert "known=0" in imports[0] and "new=4" in imports[0]
    assert "known=0" in imports[1] and "new=1" in imports[1]  # 12-14 and before not asked again
    with rig.instance.store.session() as session:
        rows = session.c.exec_driver_sql(
            "select count(distinct object_sha) from bank_statement where filename like 'Fakebank%'"
        ).scalar()
    assert rows == 2  # one raw object per fetch


@pytest.mark.spec("LED-027.a")
def test_the_same_transactions_fetched_again(rig: Rig) -> None:
    current, _ = _two_accounts(rig)
    current.transactions = [Tx(f"-{n}.00", "2026-12-16") for n in range(1, 5)]
    rig.set_up()
    rig.connect("Fakebank", savings=None)
    rig.run()
    current.transactions.append(Tx("-9.00", "2026-12-16"))
    rig.clock.advance(hours=6)
    rig.run()
    assert len(rig.transactions(current.iban)) == 5
    last = next(e for e in rig.events() if e.startswith("statement.imported"))  # newest first
    assert "known=4" in last and "new=1" in last


@pytest.mark.spec("ACT-021.d")
def test_the_receipt_says_what_a_fetch_brought(rig: Rig) -> None:
    _two_accounts(rig)
    rig.set_up()
    rig.connect("Fakebank")
    rig.run()
    rig.clock.advance(days=1)
    rig.run()
    lines = [line for line in Receipt(rig.instance).lines() if line.place == "money"]
    assert [(x.code, x.titles, x.payments) for x in lines] == [
        ("bank_fetch", ("Fakebank",), 0),
        ("bank_fetch", ("Fakebank",), 2),
    ]


def test_two_banks_in_one_run_are_one_line(rig: Rig) -> None:
    _two_accounts(rig)
    rig.eb.with_bank("Testbank", Account("Joint account", transactions=[Tx("-5.00", "2026-12-11")]))
    rig.set_up()
    rig.connect("Fakebank")
    rig.connect("Testbank")
    rig.run()
    [found] = [line for line in Receipt(rig.instance).lines() if line.place == "money"]
    assert (found.count, found.payments) == (2, 3)
    assert [m.title for m in found.members] == ["Fakebank", "Testbank"]


@pytest.mark.spec("LED-027.b")
def test_from_a_fetched_transaction_to_the_banks_answer(rig: Rig) -> None:
    current, _ = _two_accounts(rig)
    rig.set_up()
    rig.connect("Fakebank", savings=None)
    rig.run()
    account = next(a for a in rig.instance.ledger.accounts() if a.iban == current.iban)
    salary = next(t for t in rig.instance.ledger.transactions(account.id) if t.amount_minor > 0)
    found = rig.instance.ledger.transaction(salary.item_id)
    assert found is not None
    trace = found[1]
    assert trace.filename == "Fakebank, fetched 2026-12-16 03:10"
    assert (trace.adapter, trace.adapter_version) == ("bank:enable-banking", "enable-banking-1")
    original = rig.instance.ledger.original(salary.item_id)
    assert original is not None
    assert b'"remittance_information"' in original[1] and b"Salary" in original[1]


@pytest.mark.spec("LED-029.a")
def test_a_fetch_that_adds_up(rig: Rig) -> None:
    current, _ = _two_accounts(rig)
    current.transactions, current.opening = [], "1000.00"
    rig.set_up()
    rig.connect("Fakebank", savings=None)
    rig.run()
    assert rig.balance(current.iban) == (100000, date(2026, 12, 16))
    current.transactions += [Tx("-123.45", "2026-12-17"), Tx("50.00", "2026-12-17")]
    rig.clock.advance(days=1)
    rig.eb.today = date(2026, 12, 17)
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert rig.balance(current.iban) == (92655, date(2026, 12, 17))
    assert sorted(rig.transactions(current.iban)) == [-12345, 5000]


@pytest.mark.spec("LED-029.b")
def test_a_fetch_that_does_not_add_up(rig: Rig) -> None:
    current, _ = _two_accounts(rig)
    current.transactions, current.opening = [], "1000.00"
    rig.set_up()
    made = rig.connect("Fakebank", savings=None)
    rig.run()
    current.transactions += [Tx("-123.45", "2026-12-17"), Tx("50.00", "2026-12-17")]
    current.balance = "926.50"
    rig.clock.advance(days=1)
    rig.eb.today = date(2026, 12, 17)
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert sorted(rig.transactions(current.iban)) == [-12345, 5000]
    assert rig.balance(current.iban) == (92650, date(2026, 12, 17))
    assert rig.banks.status(rig.banks.connection(made.id)).state == "fine"


@pytest.mark.spec("JOB-004.d", "HLT-015.b")
def test_a_failed_bank_fetch_is_a_problem_on_today(rig: Rig) -> None:
    _two_accounts(rig)
    rig.set_up()
    rig.connect("Fakebank")
    rig.eb.down = True
    status, message = rig.run()
    assert status is JobStatus.FAILED and "could not be reached" in message
    assert message.startswith("Fakebank:")
    cards = rig.instance.today._problem_cards(None)  # pyright: ignore[reportPrivateUsage]
    assert [c.id for c in cards] == [f"problem:job:{JOB}"]


# ── from two sources (LED-028) ──────────────────────────────────────────────
@pytest.mark.spec("LED-028.a")
def test_a_statement_after_a_fetch(rig: Rig) -> None:
    current, _ = _two_accounts(rig)
    shop = fake_iban()
    current.opening = "100.00"
    current.transactions = [
        Tx("-10.00", "2026-12-10", counterparty="Example Shop", counterparty_iban=shop),
        Tx("-20.00", "2026-12-11", counterparty="Example Shop", counterparty_iban=shop),
        Tx("-20.00", "2026-12-11", counterparty="Example Shop", counterparty_iban=shop),
    ]
    rig.set_up()
    rig.connect("Fakebank", savings=None)
    rig.run()
    camt = camt053(
        Statement(
            iban=current.iban,
            id="2026-12",
            start="2026-12-01",
            end="2026-12-14",
            opening="100.00",
            entries=[
                CamtEntry("-10.00", "2026-12-10", "Example Shop", shop),
                CamtEntry("-20.00", "2026-12-11", "Example Shop", shop),
                CamtEntry("-20.00", "2026-12-11", "Example Shop", shop),
                CamtEntry("-5.00", "2026-12-13", "Example Cafe"),
                CamtEntry("-1.00", "2026-12-14", "Example Cafe"),
            ],
        )
    )
    done = rig.instance.ledger.upload("alex", rig.area("Household"), "december.xml", camt)
    [summary] = done.accounts
    assert (summary.new, summary.known) == (2, 3)
    assert len(rig.transactions(current.iban)) == 5
    account = next(a for a in rig.instance.ledger.accounts() if a.iban == current.iban)
    first = next(t for t in rig.instance.ledger.transactions(account.id) if t.amount_minor == -1000)
    trace = rig.instance.ledger.transaction(first.item_id)
    assert trace is not None and trace[1].also == ("december.xml",)


@pytest.mark.spec("LED-028.b")
def test_a_fetch_after_a_statement(rig: Rig) -> None:
    current, _ = _two_accounts(rig)
    business = rig.area("Business")
    shop = fake_iban()
    camt = camt053(
        Statement(
            iban=current.iban,
            id="2026-12",
            start="2026-12-01",
            end="2026-12-11",
            opening="100.00",
            entries=[
                CamtEntry("-10.00", "2026-12-10", "Example Shop", shop),
                CamtEntry("-20.00", "2026-12-11", "Example Shop", shop),
            ],
        )
    )
    rig.instance.ledger.upload("alex", business, "december.xml", camt)
    current.opening = "100.00"
    current.transactions = [
        Tx("-10.00", "2026-12-10", counterparty="Example Shop", counterparty_iban=shop),
        Tx("-20.00", "2026-12-11", counterparty="Example Shop", counterparty_iban=shop),
        Tx("-3.00", "2026-12-12", counterparty="Example Cafe"),
    ]
    rig.set_up()
    rig.connect("Fakebank", savings=None)  # picked Household, but the account is known
    assert rig.run()[0] is JobStatus.SUCCEEDED
    account = next(a for a in rig.instance.ledger.accounts() if a.iban == current.iban)
    assert account.scope_id == business
    assert len(rig.transactions(current.iban)) == 3


# ── renewing (SEB-005) ──────────────────────────────────────────────────────
def _todos(rig: Rig) -> list[tuple[str, str | None, TodoState]]:
    found = rig.instance.todos.todos()
    return [
        (t.title, t.due.isoformat() if t.due else None, t.state)
        for t in found
        if t.title.startswith(("Renew", "Vernieuw"))
    ]


@pytest.mark.spec("SEB-005.a")
def test_a_card_two_weeks_ahead(rig: Rig) -> None:
    _two_accounts(rig)
    rig.eb.valid_until = "2026-12-20T00:00:00+00:00"
    rig.clock.now = datetime(2026, 12, 1, 9, tzinfo=UTC)
    rig.set_up()
    rig.connect("Fakebank")
    rig.clock.now = datetime(2026, 12, 5, 9, tzinfo=UTC)
    rig.instance.run_job("deadlines")
    assert _todos(rig) == []
    rig.clock.now = datetime(2026, 12, 6, 9, tzinfo=UTC)
    rig.instance.run_job("deadlines")
    rig.instance.run_job("deadlines")
    assert _todos(rig) == [("Renew your bank connection: Fakebank", "2026-12-20", TodoState.OPEN)]


@pytest.mark.spec("LNG-016.c")
def test_a_dutch_card_to_renew(rig: Rig) -> None:
    rig.instance.set_language("alex", "nl")
    _two_accounts(rig)
    rig.eb.valid_until = "2026-12-20T00:00:00+00:00"
    rig.clock.now = datetime(2026, 12, 6, 9, tzinfo=UTC)
    rig.set_up()
    rig.connect("Fakebank")
    rig.instance.run_job("deadlines")
    assert _todos(rig) == [
        ("Vernieuw de verbinding met je bank: Fakebank", "2026-12-20", TodoState.OPEN)
    ]


@pytest.mark.spec("SEB-005.b")
def test_renewing_keeps_everything(rig: Rig) -> None:
    _two_accounts(rig)
    rig.eb.valid_until = "2026-12-20T00:00:00+00:00"
    rig.set_up()
    made = rig.connect("Fakebank", savings="Business")
    rig.instance.run_job("deadlines")
    rig.eb.valid_until = "2027-06-14T00:00:00+00:00"
    url = rig.banks.start("alex", "Fakebank", "NL", BACK, connection_id=made.id)
    renewed = rig.banks.finish("alex", rig.eb.sign_in(url))
    assert renewed.id == made.id
    assert renewed.valid_until == datetime(2027, 6, 14, tzinfo=UTC)
    assert [(lk.iban, lk.scope_id) for lk in renewed.links] == [
        (lk.iban, lk.scope_id) for lk in made.links
    ]
    assert _todos(rig) == [("Renew your bank connection: Fakebank", "2026-12-20", TodoState.DONE)]


@pytest.mark.spec("SEB-005.c")
def test_an_ended_permission(rig: Rig) -> None:
    _two_accounts(rig)
    rig.eb.valid_until = "2026-12-20T00:00:00+00:00"
    rig.set_up()
    made = rig.connect("Fakebank")
    rig.clock.now = datetime(2026, 12, 21, 3, 10, tzinfo=UTC)
    before = len(rig.eb.requests)
    rig.run()
    assert len(rig.eb.requests) == before
    assert rig.banks.status(rig.banks.connection(made.id)).state == "ended"


# ── removing (SEB-006) ──────────────────────────────────────────────────────
@pytest.mark.spec("SEB-006.a")
def test_removed_history_kept(rig: Rig) -> None:
    current, _ = _two_accounts(rig)
    current.transactions = [Tx(f"-{n}.00", "2026-12-15") for n in range(1, 13)]
    rig.set_up()
    made = rig.connect("Fakebank", savings=None)
    rig.run()
    rig.banks.remove("alex", made.id)
    assert rig.eb.closed == [made.session_id]
    assert len(rig.transactions(current.iban)) == 12
    assert rig.banks.connections() == []
    assert JOB not in rig.instance.job_intervals()
    assert "bank.removed bank=Fakebank" in rig.events()


# ── Revolut Business (SRB-001, SRB-002) ─────────────────────────────────────
@pytest.mark.spec("SRB-001.a")
def test_a_revolut_key_that_works(rig: Rig, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    rig.rev.accounts = [Account("Main", opening="200.00")]
    made = rig.banks.connect_key("alex", "Revolut Business", rig.rev.key)
    made = rig.banks.set_areas("alex", made.id, {made.links[0].id: rig.area("Business")})
    assert made.bank == "Revolut Business"
    assert made.links[0].scope_id == rig.area("Business")
    assert all(rig.rev.key not in e for e in rig.events())
    assert rig.rev.key not in caplog.text


@pytest.mark.spec("SRB-001.b")
def test_a_revolut_key_that_does_not_work(rig: Rig) -> None:
    rig.rev.accounts = [Account("Main")]
    with pytest.raises(ActionRefused, match="refused the key"):
        rig.banks.connect_key("alex", "Revolut Business", "wrong-key-0000")
    assert rig.banks.connections() == []


@pytest.mark.spec("SRB-002.a")
def test_completed_revolut_transactions_only(rig: Rig) -> None:
    main = Account(
        "Main",
        opening="200.00",
        transactions=[
            Tx("-20.00", "2026-12-09", counterparty="Example Hosting"),
            Tx("120.50", "2026-12-10", counterparty="Example Client"),
            Tx("-5.00", "2026-12-11", status="PDNG"),
        ],
    )
    rig.rev.accounts = [main]
    made = rig.banks.connect_key("alex", "Revolut Business", rig.rev.key)
    rig.banks.set_areas("alex", made.id, {made.links[0].id: rig.area("Business")})
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert sorted(rig.transactions(main.iban)) == [-2000, 12050]


@pytest.mark.spec("CON-026.a")
def test_changing_a_key_keeps_the_connection(rig: Rig) -> None:
    rig.rev.accounts = [Account("Main", opening="200.00")]
    made = rig.banks.connect_key("alex", "Revolut Business", rig.rev.key)
    rig.banks.set_areas("alex", made.id, {made.links[0].id: rig.area("Business")})
    rig.rev.key = "fake-revolut-read-key-0002"
    assert rig.run()[0] is JobStatus.FAILED
    rig.banks.connect_key("alex", "Revolut Business", rig.rev.key, connection_id=made.id)
    [kept] = rig.banks.connections()
    assert (kept.id, kept.links[0].scope_id) == (made.id, rig.area("Business"))
    assert rig.banks.status(kept).state == "fine"


# ── Trading 212 (ST2-001, ST2-002, ST2-004) ─────────────────────────────────
def _trading212(rig: Rig) -> BankConnection:
    """Connected, its account in Household, not fetched yet."""
    made = rig.banks.connect_key("alex", "Trading 212", rig.t212.key, rig.t212.secret)
    return rig.banks.set_areas("alex", made.id, {made.links[0].id: rig.area("Household")})


def _broker(rig: Rig) -> LedgerAccount:
    [account] = rig.instance.ledger.accounts()
    return account


def _amounts(rig: Rig) -> list[tuple[str | None, int]]:
    found = rig.instance.ledger.transactions(_broker(rig).id)
    return sorted((t.type, t.amount_minor) for t in found)


@pytest.mark.spec("ST2-001.a")
def test_a_trading212_key_that_works(rig: Rig, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    made = _trading212(rig)
    [link] = made.links
    assert (made.bank, link.kind, link.currency) == ("Trading 212", INVESTMENTS, "EUR")
    assert (link.scope_id, link.last4) == (rig.area("Household"), "0468")
    assert rig.run()[0] is JobStatus.SUCCEEDED
    sent = rig.t212.requests[0].headers["authorization"].removeprefix("Basic ")
    logging.getLogger("autodo.test").warning("%s %s %s", rig.t212.key, rig.t212.secret, sent)
    for hidden in (rig.t212.key, rig.t212.secret, sent):
        assert all(hidden not in e for e in rig.events())
        assert hidden not in redact(f"it said {hidden}")
        assert all(hidden not in r.getMessage() for r in caplog.records if r.name != "autodo.test")


@pytest.mark.spec("ST2-001.b")
def test_a_trading212_key_that_does_not_work(rig: Rig) -> None:
    with pytest.raises(ActionRefused, match="refused the key") as refused:
        rig.banks.connect_key("alex", "Trading 212", rig.t212.key, "wrong-secret-0000")
    assert refused.value.code == "key_refused"
    with pytest.raises(ActionRefused) as empty:
        rig.banks.connect_key("alex", "Trading 212", rig.t212.key)
    assert empty.value.code == "key_empty"
    assert rig.banks.connections() == []


@pytest.mark.spec("ST2-001.c")
@pytest.mark.parametrize("missing", ["dividends", "transactions"])
def test_a_trading212_permission_is_missing(rig: Rig, missing: str) -> None:
    rig.t212.denied = {f"/history/{missing}"}
    with pytest.raises(ActionRefused) as refused:
        rig.banks.connect_key("alex", "Trading 212", rig.t212.key, rig.t212.secret)
    assert refused.value.code == f"key_{missing}"
    assert rig.banks.connections() == []


@pytest.mark.spec("CON-026.a")
def test_changing_the_trading212_key(rig: Rig) -> None:
    made = _trading212(rig)
    rig.t212.key, rig.t212.secret = "fake-t212-read-key-0002", "fake-t212-secret-0002"
    assert rig.run()[0] is JobStatus.FAILED
    assert rig.banks.status(rig.banks.connection(made.id)).reason == "refused"
    rig.banks.connect_key("alex", "Trading 212", rig.t212.key, rig.t212.secret, made.id)
    assert rig.banks.fetch(made.id) is None
    [kept] = rig.banks.connections()
    assert (kept.id, kept.links) == (made.id, rig.banks.connection(made.id).links)
    assert kept.links[0].scope_id == rig.area("Household")

    rig.t212.number = 90000999
    with pytest.raises(ActionRefused) as other:
        rig.banks.connect_key("alex", "Trading 212", rig.t212.key, rig.t212.secret, made.id)
    assert other.value.code == "key_other"
    assert "another Trading 212 account" in (rig.banks.fetch(made.id) or "")


@pytest.mark.spec("ST2-002.a")
def test_the_trading212_value_and_history(rig: Rig) -> None:
    rig.t212.invested = "2900.00"
    rig.t212.cash = {"availableToTrade": "150.40", "inPies": "50.00", "reservedForOrders": "50.00"}
    rig.t212.move("DEPOSIT", "3000.00", "2023-02-01")  # longer ago than a bank's first fetch
    rig.t212.move("INTEREST_ON_FREE_CASH", "0.12", "2026-12-01")
    rig.t212.move("FEE", "-1.00", "2026-12-02")
    rig.t212.payout("6.40", "2026-12-03")
    _trading212(rig)
    assert rig.run()[0] is JobStatus.SUCCEEDED
    held = _broker(rig)
    assert (held.kind, held.balance_minor, held.balance_on) == (
        INVESTMENTS,
        315040,
        date(2026, 12, 16),
    )
    assert _amounts(rig) == [("deposit", 300000), ("dividend", 640), ("interest", 12)]


@pytest.mark.spec("ST2-002.b")
def test_trading212_fetched_again(rig: Rig) -> None:
    rig.t212.move("DEPOSIT", "3000.00", "2026-12-01")
    rig.t212.payout("6.40", "2026-12-15")
    _trading212(rig)
    assert rig.run()[0] is JobStatus.SUCCEEDED
    rig.t212.payout("5.00", "2026-12-16")
    for _ in range(2):
        rig.clock.now += timedelta(days=1)
        assert rig.run()[0] is JobStatus.SUCCEEDED
    assert _amounts(rig) == [("deposit", 300000), ("dividend", 500), ("dividend", 640)]


@pytest.mark.spec("ST2-002.c")
def test_a_trading212_withdrawal_leaves_whatever_its_sign(rig: Rig) -> None:
    rig.t212.move("WITHDRAW", "200.00", "2026-12-01")
    rig.t212.move("WITHDRAW", "-100.00", "2026-12-02")
    rig.t212.move("TRANSFER", "-40.00", "2026-12-03")
    rig.t212.move("TRANSFER", "30.00", "2026-12-04")
    _trading212(rig)
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert _amounts(rig) == [
        ("deposit", 3000),
        ("withdrawal", -20000),
        ("withdrawal", -10000),
        ("withdrawal", -4000),
    ]


@pytest.mark.spec("ST2-004.a")
def test_a_long_trading212_history(rig: Rig, monkeypatch: pytest.MonkeyPatch) -> None:
    waited: list[float] = []
    init = Trading212.__init__
    monkeypatch.setattr(
        Trading212, "__init__", lambda self, *a, **k: init(self, *a, **k, wait=waited.append)
    )
    first = date(2026, 1, 1)
    for i in range(120):
        rig.t212.payout("0.10", (first + timedelta(days=i)).isoformat())
    _trading212(rig)
    # The summary, one page of transactions and the first page of dividends come before it.
    rig.t212.limited = {len(rig.t212.requests) + 4}
    assert rig.run()[0] is JobStatus.SUCCEEDED
    assert _amounts(rig) == [("dividend", 10)] * 120
    assert len(waited) == 1 and 15 < waited[0] < 25


@pytest.mark.spec("ST2-004.b")
def test_an_unknown_trading212_transaction(rig: Rig) -> None:
    rig.t212.move("DEPOSIT", "10.00", "2026-12-01")
    made = _trading212(rig)
    rig.t212.move("SOMETHING_NEW", "5.00", "2026-12-02")
    status, message = rig.run()
    assert status is JobStatus.FAILED and "SOMETHING_NEW" in message
    assert rig.instance.ledger.accounts() == []
    assert rig.banks.status(rig.banks.connection(made.id)).state == "needs_you"


def test_the_private_key_pair_is_rsa(rig: Rig) -> None:
    private, public = make_key_pair()
    assert "PRIVATE" in private and "PUBLIC" in public
