"""Money in a few sentences, the accounts, in and out, and a payment opened (redesign-money,
LED-016 to LED-021). Synthetic only: IBANs are made at runtime with the bank code ``FAKE``."""

from __future__ import annotations

import warnings
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo.adapters.web.api.contracts import money as contract
from autodo.adapters.web.app import create_web_app
from autodo.core.vat import Length, period_of
from autodo.money import MoneyView, due_day
from tests.fixtures.folders import make_folders
from tests.fixtures.instance import PASSWORD
from tests.fixtures.reconcile import Rec
from tests.fixtures.site import ORIGIN, make_site
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tests.fixtures.vat import Vat, line, vat_instance
from tools.world import load, seeded

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def vat(tmp_path: Path) -> Iterator[Vat]:
    with vat_instance(tmp_path) as found:
        found.rec.claimed.clock.now = datetime(2026, 12, 9, 9, tzinfo=UTC)
        yield found


def statement(
    rec: Rec,
    scope: int,
    iban: str,
    *entries: Entry,
    opening: str = "1000.00",
    end: str = "2026-12-09",
    n: str = "1",
) -> list[int]:
    """Import one statement as ``alex``; the new transactions' item ids, in order."""
    stated = Statement(
        iban=iban, id=f"M-{n}", start="2026-11-01", end=end, opening=opening, entries=list(entries)
    )
    done = rec.instance.ledger.upload("alex", scope, f"{n}.xml", camt053(stated))
    assert done.action_id is not None
    result = rec.instance.assistant.action(done.action_id).result or {}
    return [int(i) for i in result.get("added") or []]


def sentences(view: MoneyView, ids: list[int] | None) -> dict[str, object]:
    return {f.kind: f for f in view.figures(ids)}


# ── LED-016 money in sentences ───────────────────────────────────────────────────
@pytest.mark.spec("LED-016.a")
def test_household_only(vat: Vat) -> None:
    rec = vat.rec
    open_bill = rec.invoice("Example Dentist", "86.40", "2026-11-12")
    partly = rec.invoice("Example Daycare", "100.00", "2026-11-20")
    iban = fake_iban()
    statement(rec, rec.household, iban, opening="500.00", end="2026-11-05", n="old")
    (paid,) = statement(
        rec,
        rec.household,
        iban,
        Entry("-40.00", booked="2026-12-01", counterparty="Example Daycare"),
        opening="500.00",
        n="new",
    )
    rec.instance.reconciliation.link("alex", paid, partly)

    found = sentences(MoneyView(rec.instance), [rec.household])

    assert set(found) == {"to_pay", "worth"}
    to_pay = found["to_pay"]
    assert to_pay.minor == 14640  # type: ignore[attr-defined]
    assert [b.document.item_id for b in to_pay.behind] == [open_bill, partly]  # type: ignore[attr-defined]
    assert [b.minor for b in to_pay.behind] == [8640, 6000]  # type: ignore[attr-defined]
    worth = found["worth"]
    assert worth.minor == 46000  # type: ignore[attr-defined]
    assert worth.change == -4000  # type: ignore[attr-defined]


@pytest.mark.spec("LED-016.b")
def test_business_in_view(vat: Vat) -> None:
    owed = vat.document("sales", [line("21%", "domestic", "1500.00", "315.00")], "2026-12-02")
    vat.document("purchase", [line("21%", "domestic", "100.00", "21.00")], "2026-10-15")

    found = sentences(MoneyView(vat.instance), [vat.bv])

    assert found["owed"].minor == 181500  # type: ignore[attr-defined]
    assert [b.document.item_id for b in found["owed"].behind] == [owed]  # type: ignore[attr-defined]
    figure = found["vat"]
    assert figure.minor == 31500 - 2100  # type: ignore[attr-defined]
    assert figure.due.isoformat() == "2027-01-31"  # type: ignore[attr-defined]
    assert "to_pay" in found and found["to_pay"].minor == 12100  # type: ignore[attr-defined]


def test_due_days() -> None:
    day = datetime(2026, 12, 9).date()
    assert due_day(period_of(day, Length.QUARTER), Length.QUARTER).isoformat() == "2027-01-31"
    assert due_day(period_of(day, Length.MONTH), Length.MONTH).isoformat() == "2027-01-31"
    assert due_day(period_of(day, Length.YEAR), Length.YEAR).isoformat() == "2027-03-31"
    feb = datetime(2027, 1, 20).date()
    assert due_day(period_of(feb, Length.MONTH), Length.MONTH).isoformat() == "2027-02-28"


# ── LED-017 accounts ─────────────────────────────────────────────────────────────
@pytest.mark.spec("LED-017.a")
def test_an_account_and_its_payments(vat: Vat) -> None:
    rec = vat.rec
    current, business = fake_iban(), fake_iban()
    statement(
        rec, rec.household, current, Entry("-5.00", booked="2026-12-01"), Entry("-6.00"), n="c"
    )
    mine = statement(
        rec, rec.bv, business, Entry("-7.00", booked="2026-12-02"), Entry("8.00"), n="b"
    )
    view = MoneyView(rec.instance)

    accounts = {a.number: a for a in view.accounts(None) if a.kind == "bank"}

    assert set(accounts) == {current[-4:], business[-4:]}
    assert accounts[current[-4:]].minor == 98900
    assert accounts[business[-4:]].minor == 100100
    assert all(a.name is None for a in accounts.values())
    rows = view.payments(None, accounts[business[-4:]].id).rows
    assert sorted(r.transaction.item_id for r in rows) == sorted(mine)


# ── LED-018 the state of a payment ───────────────────────────────────────────────
@pytest.mark.spec("LED-018.a")
def test_four_states(vat: Vat) -> None:
    rec = vat.rec
    bill = rec.invoice("Example Plumbing", "50.00", "2026-11-20")
    matched, asked, plain = statement(
        rec,
        rec.household,
        fake_iban(),
        Entry("-50.00", booked="2026-12-01", counterparty="Example Plumbing"),
        Entry("-60.00", booked="2026-12-02", counterparty="Example Roofer"),
        Entry("-7.00", booked="2026-12-03", counterparty="Example Grocer"),
        n="h",
    )
    (unpapered,) = statement(
        rec, rec.bv, fake_iban(), Entry("-9.00", counterparty="Example Shop"), n="b"
    )
    if not rec.links(matched):
        rec.instance.reconciliation.link("alex", matched, bill)
    rec.instance.chat.raise_question(rec.household, "Home or business?", asked)

    rows = {r.transaction.item_id: r for r in MoneyView(rec.instance).payments(None).rows}

    assert rows[matched].state == "matched"
    document = rows[matched].matched
    assert document is not None and document.item_id == bill
    assert rows[asked].state == "needs_you" and rows[asked].on_today
    assert rows[plain].state == "no_paper_needed" and not rows[plain].on_today
    assert rows[unpapered].state == "no_paper_yet"


# ── LED-019 in and out ───────────────────────────────────────────────────────────
@pytest.mark.spec("LED-019.a")
def test_the_newest_first(vat: Vat) -> None:
    rec = vat.rec
    bill = rec.invoice("Example Energy", "142.10", "2026-12-01")
    entries = [
        Entry(f"-{n + 1}.00", booked=f"2026-11-{n % 28 + 1:02d}", counterparty="Example Grocer")
        for n in range(59)
    ]
    entries.append(Entry("-142.10", booked="2026-12-08", counterparty="Example Energy"))
    added = statement(rec, rec.household, fake_iban(), *entries, opening="5000.00", n="60")
    newest = added[-1]
    if not rec.links(newest):
        rec.instance.reconciliation.link("alex", newest, bill)
    view = MoneyView(rec.instance)

    page = view.payments([rec.household])

    assert len(page.rows) == 50
    assert page.rows[0].transaction.item_id == newest
    assert page.rows[0].matched is not None and page.rows[0].matched.item_id == bill
    days = [r.transaction.booked for r in page.rows]
    assert days == sorted(days, reverse=True)
    assert page.more == 10 and page.next == 50
    rest = view.payments([rec.household], offset=page.next)
    assert len(rest.rows) == 10 and rest.more == 0 and rest.next is None


# ── LED-020 a payment, opened ────────────────────────────────────────────────────
@pytest.mark.spec("LED-020.a")
def test_opened(vat: Vat) -> None:
    rec = vat.rec
    bill = rec.invoice("Example Energy", "142.10", "2026-12-01")
    make_folders(rec.instance, rec.household, "Bills / Energy")
    rec.instance.archive.move("alex", bill, "Bills / Energy")
    iban = fake_iban()
    (paid,) = statement(
        rec,
        rec.household,
        iban,
        Entry(
            "-142.10",
            booked="2026-12-08",
            counterparty="Example Energy",
            description="Direct debit, customer 55 20 183",
        ),
        n="e",
    )

    opened = MoneyView(rec.instance).opened(paid)

    assert opened is not None
    assert opened.row.transaction.amount_minor == -14210
    assert opened.row.state == "matched"
    assert opened.row.transaction.description == "Direct debit, customer 55 20 183"
    assert opened.number == iban[-4:]
    assert [(p.document.item_id, p.matcher, p.by_hand) for p in opened.papers] == [
        (bill, "reconciliation.unique", False)
    ]
    assert opened.row.transaction.scope_id == rec.household
    assert opened.folder == "Bills / Energy"


# ── the API on the synthetic world (LED-016 to LED-021) ──────────────────────────
@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    claimed = seeded(tmp_path / "state")
    site = make_site(claimed.instance, claimed.clock)
    app = create_web_app(site.context())
    test = TestClient(app, base_url=ORIGIN, client=("127.0.0.1", 50000), follow_redirects=False)
    login = {"user": load(ROOT)["user"]["login"], "password": PASSWORD, "next": ""}
    assert (
        test.post("/api/firstrun/login", json=login, headers={"Origin": ORIGIN}).status_code == 200
    )
    yield test
    claimed.instance.close()


def test_the_world_through_the_api(client: TestClient) -> None:
    shell = client.get("/api/shell").json()
    area = {a["name"]: a["id"] for a in shell["areas"]}
    everything = contract.MoneyHome.model_validate(client.get("/api/money").json())
    assert [s.kind for s in everything.sentences] == ["to_pay", "owed", "vat", "worth"]
    household = contract.MoneyHome.model_validate(
        client.get("/api/money", params={"area": area["Household"]}).json()
    )
    assert [s.kind for s in household.sentences] == ["to_pay", "worth"]
    business = [a for a in everything.accounts if a.area == area["Business"]]
    narrowed = contract.Payments.model_validate(
        client.get("/api/money/payments", params={"account": business[0].id}).json()
    )
    assert {r.account for r in narrowed.rows} <= {business[0].id}
    first = everything.payments.rows[0]
    opened = contract.PaymentDetail.model_validate(
        client.get(f"/api/money/payments/{first.id}").json()
    )
    assert opened.row.id == first.id and opened.bank.account
    assert client.get("/api/money/payments/999999").status_code == 404


@pytest.mark.spec("LED-023.a")
def test_a_payments_question_comes_with_it(client: TestClient) -> None:
    rows = contract.MoneyHome.model_validate(client.get("/api/money").json()).payments.rows
    asked = next(r for r in rows if r.state == "needs_you")
    matched = next(r for r in rows if r.state == "matched")

    opened = contract.PaymentDetail.model_validate(
        client.get(f"/api/money/payments/{asked.id}").json()
    )
    plain = contract.PaymentDetail.model_validate(
        client.get(f"/api/money/payments/{matched.id}").json()
    )

    assert [c.kind for c in opened.asks] == ["question"]
    assert opened.asks[0].answers and asked.who and asked.who in opened.asks[0].title
    assert plain.asks == []


@pytest.mark.spec("LED-021.a")
def test_read_only(client: TestClient) -> None:
    assert {e.method for e in contract.ENDPOINTS} == {"GET"}
    for method in ("post", "put", "delete", "patch"):
        answer = client.request(method.upper(), "/api/money", headers={"Origin": ORIGIN})
        assert answer.status_code == 405, method
    texts = (ROOT / "frontend/src/screens/money/texts/en.json").read_text(encoding="utf-8")
    assert "I can only look. I can't pay or move money." in texts
