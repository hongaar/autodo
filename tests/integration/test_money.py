"""Money in a few sentences, the accounts, in and out, a payment opened, and its papers confirmed,
turned down or linked (redesign-money, confirm-payment-matches, LED-016 to LED-026, REC-003.b).
Synthetic only: IBANs are made at runtime with the bank code ``FAKE``."""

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
from autodo.money import UNSORTED, MoneyView, due_day
from autodo.reconciliation import Status
from tests.fixtures.folders import make_folders
from tests.fixtures.instance import PASSWORD
from tests.fixtures.payment_rows import booked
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
    rows = booked(view.payments(None, accounts[business[-4:]].id))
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

    rows = {r.transaction.item_id: r for r in booked(MoneyView(rec.instance).payments(None))}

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

    assert len(booked(page)) == 50
    assert booked(page)[0].transaction.item_id == newest
    paper = booked(page)[0].matched
    assert paper is not None and paper.item_id == bill
    days = [r.transaction.booked for r in booked(page)]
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


@pytest.mark.spec("LED-032.a")
def test_in_short_says_something_or_is_not_there(vat: Vat) -> None:
    rec = vat.rec
    rec.claimed.clock.now = datetime(2026, 12, 8, 9, tzinfo=UTC)
    iban = fake_iban()

    def paid(amount: str, booked: str, who: str) -> Entry:
        return Entry(f"-{amount}", booked=booked, counterparty=who)

    added = statement(
        rec,
        rec.household,
        iban,
        paid("9.99", "2026-10-03", "Example Streaming"),
        paid("9.99", "2026-11-03", "Example Streaming"),
        paid("41.00", "2026-11-14", "Example Pizzeria"),
        paid("58.12", "2026-12-02", "Supermarkt Groen"),
        paid("9.99", "2026-12-03", "Example Streaming"),
        paid("31.40", "2026-12-04", "Supermarkt Groen"),
        paid("64.50", "2026-12-04", "Example Vet"),
        paid("48.50", "2026-12-06", "Example Pizzeria"),
        paid("12.00", "2026-12-07", "Supermarkt Groen"),
        n="s",
    )
    view = MoneyView(rec.instance)
    streaming, vet, pizzeria, grocer = (view.opened(added[i]) for i in (4, 6, 7, 8))

    assert grocer and grocer.before and (grocer.before.count, grocer.before.minor) == (3, -10152)
    assert pizzeria and pizzeria.before and pizzeria.before.last
    last = pizzeria.before.last
    assert (pizzeria.before.count, str(last.booked), last.amount_minor) == (1, "2026-11-14", -4100)
    assert vet and vet.before and (vet.before.count, vet.before.last) == (1, None)
    assert vet.next is None
    assert streaming and (streaming.row.every, str(streaming.next)) == ("month", "2027-01-03")


@pytest.mark.spec("LED-022.e")
def test_only_the_payments_not_sorted_yet(vat: Vat) -> None:
    rec = vat.rec
    grocer, shop = statement(
        rec,
        rec.household,
        fake_iban(),
        Entry("-7.00", booked="2026-12-03", counterparty="Example Grocer"),
        Entry("-9.00", booked="2026-12-04", counterparty="Example Shop"),
        n="u",
    )
    rec.instance.categories.set("alex", grocer, None, "Hobby")

    page = MoneyView(rec.instance).payments(None, category=UNSORTED)

    assert [r.transaction.item_id for r in booked(page)] == [shop]


# ── the API on the synthetic world (LED-016 to LED-024) ──────────────────────────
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
    assert [s.kind for s in everything.sentences] == [
        "to_pay",
        "comes_back",
        "owed",
        "vat",
        "worth",
    ]
    household = contract.MoneyHome.model_validate(
        client.get("/api/money", params={"area": area["Household"]}).json()
    )
    assert [s.kind for s in household.sentences] == ["to_pay", "comes_back", "worth"]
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


@pytest.mark.spec("LED-024.a", "SUB-010.a")
def test_money_never_pays(client: TestClient) -> None:
    changes = {e.name for e in contract.ENDPOINTS if e.method != "GET"}
    assert changes == {
        "money.confirm",
        "money.dismiss",
        "money.undo",
        "money.link",
        "money.not_a_plan",
        "money.plan_stopped",
        "money.plan_name",
        "money.plan_dates",
        "money.plan_terms",
        "money.category",
        "money.limit",
        "money.add_account",
        "money.change_account",
        "money.difference",
        "money.set_value",
        "money.remove_account",
    }
    assert all(e.path.startswith("/money") for e in contract.ENDPOINTS)
    for method in ("post", "put", "delete", "patch"):
        answer = client.request(method.upper(), "/api/money", headers={"Origin": ORIGIN})
        assert answer.status_code == 405, method
    texts = (ROOT / "frontend/src/screens/money/texts/en.json").read_text(encoding="utf-8")
    assert "I can only look. I can't pay or move money." in texts


# ── SUB-008, SUB-009: what comes back, on the synthetic world ────────────────────
def household_home(client: TestClient) -> contract.MoneyHome:
    area = {a["name"]: a["id"] for a in client.get("/api/shell").json()["areas"]}
    answer = client.get("/api/money", params={"area": area["Household"]})
    return contract.MoneyHome.model_validate(answer.json())


@pytest.mark.spec("SUB-008.a")
def test_the_sentence_and_the_list(client: TestClient) -> None:
    home = household_home(client)

    (sentence,) = [s for s in home.sentences if s.kind == "comes_back"]
    assert (sentence.amount.minor, sentence.amount.currency) == (72358, "EUR")
    assert len(sentence.behind) == 7
    assert sentence.behind[0].amount.minor == 41200
    assert ("Allianz", 5100) in [(b.text, b.amount.minor) for b in sentence.behind]
    plans = {p.who: p for p in home.plans}
    assert set(plans) == {
        "De Kleine Beer",
        "Vodafone",
        "Spotify",
        "Netflix",
        "Allianz",
        "Eneco",
        "Ziggo",
    }
    assert (plans["Spotify"].tag, plans["Netflix"].tag) == ("new", "went_up")
    assert plans["Allianz"].tag == "cancel_by" and plans["Allianz"].every == "year"
    assert str(plans["Allianz"].cancel_by) == "2027-01-10"
    assert (plans["Vodafone"].kind, plans["Vodafone"].what) == ("phone", "Noor")
    assert {r.every for r in home.payments.rows if r.who == "Vodafone"} == {"month"}
    assert {r.every for r in home.payments.rows if r.who == "Bakker Dakwerken"} == {None}


@pytest.mark.spec("SUB-008.b")
def test_contract_tags(client: TestClient) -> None:
    plans = {p.who: p for p in household_home(client).plans}

    assert (plans["Eneco"].tag, str(plans["Eneco"].fixed_until)) == ("fixed_until", "2027-02-01")
    assert plans["Eneco"].kind == "energy"
    assert (plans["Ziggo"].tag, plans["Ziggo"].kind) == ("runs_on", "internet")


@pytest.mark.spec("SUB-009.b")
def test_a_phone_contract_opened(client: TestClient) -> None:
    vodafone = next(p for p in household_home(client).plans if p.who == "Vodafone")

    opened = contract.PlanDetail.model_validate(
        client.get(f"/api/money/plans/{vodafone.id}").json()
    )

    terms = opened.contract
    assert terms is not None and terms.kind == "phone"
    assert (str(terms.fixed_until), str(terms.device_paid_off)) == ("2027-04-22", "2027-04-22")
    assert terms.paid_off_todo is True and str(terms.compare_on) == "2027-04-22"
    assert [a.name for a in opened.about] == ["Noor"]


@pytest.mark.spec("SUB-016.b")
def test_compare_offers_in_the_sheet(client: TestClient) -> None:
    eneco = next(p for p in household_home(client).plans if p.who == "Eneco")
    opened = contract.PlanDetail.model_validate(client.get(f"/api/money/plans/{eneco.id}").json())
    (ask,) = opened.asks
    assert ask.title == "Compare offers: Eneco, energy"

    done = client.post(f"/api/today/cards/{ask.id}/done", headers={"Origin": ORIGIN})

    assert done.status_code == 200, done.text
    assert done.json()["done"] is True
    again = contract.PlanDetail.model_validate(client.get(f"/api/money/plans/{eneco.id}").json())
    assert again.asks == [] and again.contract is not None
    undone = client.post(f"/api/today/cards/{ask.id}/undo", headers={"Origin": ORIGIN})
    assert undone.status_code == 200, undone.text
    back = contract.PlanDetail.model_validate(client.get(f"/api/money/plans/{eneco.id}").json())
    assert [a.title for a in back.asks] == [ask.title]


@pytest.mark.spec("SUB-009.a")
def test_a_rise_answered_in_the_sheet(client: TestClient) -> None:
    netflix = next(p for p in household_home(client).plans if p.who == "Netflix")
    opened = contract.PlanDetail.model_validate(client.get(f"/api/money/plans/{netflix.id}").json())
    assert [p.amount.minor for p in opened.payments] == [-1399, -1199, -1199, -1199]
    assert [p.up for p in opened.payments] == [True, False, False, False]
    (ask,) = opened.asks
    assert ask.kind == "question" and "went up" in ask.title
    assert opened.previous is not None and opened.previous.minor == 1199

    answered = client.post(
        f"/api/today/cards/{ask.id}/answer",
        json={"answer": "Keep it"},
        headers={"Origin": ORIGIN},
    )
    assert answered.status_code == 200, answered.text
    again = contract.PlanDetail.model_validate(client.get(f"/api/money/plans/{netflix.id}").json())
    assert again.asks == []


def test_a_plan_answered_and_undone(client: TestClient) -> None:
    plans = household_home(client).plans
    vodafone = next(p for p in plans if p.who == "Vodafone")
    origin = {"Origin": ORIGIN}
    pressed = client.post(f"/api/money/plans/{vodafone.id}/not-one", headers=origin)
    assert pressed.status_code == 200
    assert "Vodafone" not in {p.who for p in household_home(client).plans}
    undo = contract.Pressed.model_validate(pressed.json()).undo
    assert client.post("/api/money/undo", json={"undo": undo}, headers=origin).status_code == 200
    assert "Vodafone" in {p.who for p in household_home(client).plans}
    dated = client.post(
        f"/api/money/plans/{vodafone.id}/dates",
        json={"renews_on": "2027-06-01", "cancel_by": None},
        headers=origin,
    )
    assert dated.status_code == 200
    opened = contract.PlanDetail.model_validate(
        client.get(f"/api/money/plans/{vodafone.id}").json()
    )
    assert (str(opened.dates.renews_on), opened.dates.renews_from) == ("2027-06-01", "user")
    assert opened.dates.todo is False
    assert client.get("/api/money/plans/999999").status_code == 404


@pytest.mark.spec("SUB-019.b")
def test_one_name_everywhere(client: TestClient) -> None:
    eneco = next(p for p in household_home(client).plans if p.who == "Eneco")
    origin = {"Origin": ORIGIN}
    renamed = client.post(
        f"/api/money/plans/{eneco.id}/name", json={"name": "Power at home"}, headers=origin
    )
    assert renamed.status_code == 200, renamed.text

    home = household_home(client)
    opened = contract.PlanDetail.model_validate(client.get(f"/api/money/plans/{eneco.id}").json())
    assert (opened.row.who, opened.name) == ("Power at home", "Eneco")
    assert "Power at home" in {p.who for p in home.plans}
    (sentence,) = [s for s in home.sentences if s.kind == "comes_back"]
    assert "Power at home" in {b.text for b in sentence.behind}
    row = next(r for r in home.payments.rows if r.who == "Power at home")
    paid = contract.PaymentDetail.model_validate(client.get(f"/api/money/payments/{row.id}").json())
    assert paid.bank.counterparty == "Eneco"


def test_a_plan_that_is_not_there(client: TestClient) -> None:
    origin = {"Origin": ORIGIN}
    assert client.post("/api/money/plans/999999/stopped", headers=origin).status_code == 409


# ── LED-019.b, LED-025, LED-026, REC-003.b: confirm, not this, link a paper ──────
def proposed(rec: Rec, payment: int) -> list[int]:
    """The documents proposed for a payment, by the proposed pays links' order."""
    return [link.to_item for link in rec.links(payment) if link.state == "proposed"]


@pytest.mark.spec("LED-019.b")
def test_a_proposed_paper_comes_with_the_row(vat: Vat) -> None:
    rec = vat.rec
    linde = rec.invoice("Example Dentist", "86.40", "2026-12-01")
    permit = rec.invoice("Example Town", "45.00", "2026-11-28")
    fine = rec.invoice("Example Town", "45.00", "2026-12-02")
    one, two = statement(
        rec,
        rec.household,
        fake_iban(),
        Entry("-86.40", booked="2026-12-07", counterparty="Linde"),
        Entry("-45.00", booked="2026-12-06", counterparty="Example Town"),
        n="p",
    )

    rows = {r.transaction.item_id: r for r in booked(MoneyView(rec.instance).payments(None))}

    assert [m.document.item_id for m in rows[one].maybe] == [linde]
    assert rows[one].maybe[0].link_id in [link.id for link in rec.links(one)]
    assert {m.document.item_id for m in rows[two].maybe} == {permit, fine}
    assert rows[one].state == "needs_you" and rows[one].matched is None


@pytest.fixture
def api(vat: Vat) -> Iterator[tuple[Vat, TestClient]]:
    site = make_site(vat.rec.instance, vat.rec.claimed.clock)
    app = create_web_app(site.context())
    test = TestClient(app, base_url=ORIGIN, client=("127.0.0.1", 50000), follow_redirects=False)
    login = {"user": "alex", "password": PASSWORD, "next": ""}
    assert (
        test.post("/api/firstrun/login", json=login, headers={"Origin": ORIGIN}).status_code == 200
    )
    yield vat, test


def press(test: TestClient, path: str, body: object | None = None) -> contract.Pressed:
    answer = test.post(f"/api{path}", json=body, headers={"Origin": ORIGIN})
    assert answer.status_code == 200, answer.text
    return contract.Pressed.model_validate(answer.json())


def undo(test: TestClient, token: str) -> None:
    answer = test.post("/api/money/undo", json={"undo": token}, headers={"Origin": ORIGIN})
    assert answer.status_code == 200, answer.text


def detail(test: TestClient, payment: int) -> contract.PaymentDetail:
    return contract.PaymentDetail.model_validate(test.get(f"/api/money/payments/{payment}").json())


@pytest.mark.spec("LED-025.a")
def test_confirm(api: tuple[Vat, TestClient]) -> None:
    vat, test = api
    rec = vat.rec
    invoice = rec.invoice("Example Dentist", "86.40", "2026-12-01")
    (payment,) = statement(
        rec, rec.household, fake_iban(), Entry("-86.40", booked="2026-12-07", counterparty="Linde")
    )
    row = detail(test, payment).row
    assert [m.paper.id for m in row.maybe] == [str(invoice)]

    pressed = press(test, f"/money/matches/{row.maybe[0].link}/confirm")

    after = detail(test, payment)
    assert after.row.state == "matched" and after.row.matched and after.row.maybe == []
    assert [p.paper.id for p in after.papers] == [str(invoice)]
    document = rec.instance.archive.document(invoice)
    assert document is not None
    assert rec.instance.reconciliation.payments(document).status is Status.PAID
    assert pressed.undo == f"confirm:{row.maybe[0].link}"


@pytest.mark.spec("LED-025.b", "REC-003.b")
def test_not_this(api: tuple[Vat, TestClient]) -> None:
    vat, test = api
    rec = vat.rec
    permit = rec.invoice("Example Town", "45.00", "2026-11-28")
    fine = rec.invoice("Example Town", "45.00", "2026-12-02")
    (payment,) = statement(
        rec, rec.household, fake_iban(), Entry("-45.00", booked="2026-12-06", counterparty="Town")
    )
    first = next(m for m in detail(test, payment).row.maybe if m.paper.id == str(permit))

    press(test, f"/money/matches/{first.link}/dismiss")

    assert [m.paper.id for m in detail(test, payment).row.maybe] == [str(fine)]
    rec.instance.reconciliation.find_matches("alex", rec.household)
    assert proposed(rec, payment) == [fine]

    # No on Today's card dismisses the same way (REC-003.b).
    (link,) = [x for x in rec.links(payment) if x.state == "proposed"]
    rec.instance.today.answer("alex", f"link:{link.id}", "no")
    assert proposed(rec, payment) == []
    rec.instance.reconciliation.find_matches("alex", rec.household)
    assert proposed(rec, payment) == []
    rec.instance.today.undo("alex", f"link:{link.id}")
    assert proposed(rec, payment) == [fine]


@pytest.mark.spec("LED-025.c")
def test_undo(api: tuple[Vat, TestClient]) -> None:
    vat, test = api
    rec = vat.rec
    a = rec.invoice("Example Dentist", "86.40", "2026-12-01")
    b = rec.invoice("Example Optician", "61.00", "2026-12-01")
    confirmed, dismissed = statement(
        rec,
        rec.household,
        fake_iban(),
        Entry("-86.40", booked="2026-12-07", counterparty="Linde"),
        Entry("-61.00", booked="2026-12-07", counterparty="Ziens"),
    )
    yes = press(test, f"/money/matches/{detail(test, confirmed).row.maybe[0].link}/confirm")
    no = press(test, f"/money/matches/{detail(test, dismissed).row.maybe[0].link}/dismiss")
    assert proposed(rec, confirmed) == [] and proposed(rec, dismissed) == []

    undo(test, yes.undo)
    undo(test, no.undo)

    assert proposed(rec, confirmed) == [a] and proposed(rec, dismissed) == [b]
    assert detail(test, confirmed).row.state == "needs_you"
    bad = test.post("/api/money/undo", json={"undo": "dismiss:1"}, headers={"Origin": ORIGIN})
    assert bad.status_code == 409


@pytest.mark.spec("LED-026.a")
def test_likely_papers_first(api: tuple[Vat, TestClient]) -> None:
    vat, test = api
    rec = vat.rec
    same = rec.invoice("Example Shop", "349.00", "2026-12-04", scope=rec.bv)
    receipt = rec.invoice("Example Hardware", "47.95", "2026-11-30", doc_type="receipt")
    paid = rec.invoice("Example Shop", "349.00", "2026-10-01", scope=rec.bv)
    rec.invoice("Example Shop", "349.00", "2026-12-04", scope=rec.bv, currency="USD")
    (earlier,) = statement(
        rec, rec.bv, fake_iban(), Entry("-349.00", booked="2026-10-02"), n="old", end="2026-10-31"
    )
    if paid not in [x.to_item for x in rec.links(earlier) if x.state == "confirmed"]:
        for x in rec.links(earlier):
            rec.instance.reconciliation.dismiss("alex", x.id)
        rec.instance.reconciliation.link("alex", earlier, paid)
    (payment,) = statement(rec, rec.bv, fake_iban(), Entry("-349.00", booked="2026-12-05"), n="new")
    for x in rec.links(payment):
        rec.instance.reconciliation.dismiss("alex", x.id)

    offered = [c.paper.id for c in detail(test, payment).choices]
    narrowed = contract.Choices.model_validate(
        test.get(f"/api/money/payments/{payment}/papers", params={"narrow": "receipt"}).json()
    )

    assert offered[:2] == [str(same), str(receipt)] and str(paid) not in offered
    assert len(offered) == 2
    assert [c.paper.id for c in narrowed.choices] == [str(receipt)]
    assert detail(test, payment).choices[0].same_amount


@pytest.mark.spec("LED-026.b")
def test_linked_with_undo(api: tuple[Vat, TestClient]) -> None:
    vat, test = api
    rec = vat.rec
    (payment,) = statement(rec, rec.bv, fake_iban(), Entry("-349.00", booked="2026-12-05"))
    invoice = rec.invoice("Example Shop", "349.00", "2026-12-04", scope=rec.bv)
    for x in rec.links(payment):
        rec.instance.reconciliation.dismiss("alex", x.id)
    assert [c.paper.id for c in detail(test, payment).choices] == [str(invoice)]

    pressed = press(test, f"/money/payments/{payment}/papers", {"paper": invoice})

    after = detail(test, payment)
    assert after.row.state == "matched" and after.choices == []
    assert [p.how for p in after.papers] == ["by_hand"]
    (link,) = [x for x in rec.links(payment) if x.state == "confirmed"]
    assert link.created_by == "user:alex"
    undo(test, pressed.undo)
    assert [x for x in rec.links(payment) if x.state == "confirmed"] == []
    assert detail(test, payment).row.state != "matched"


# ── NW-011 to NW-013, LED-033: accounts, through the API ────────────────────────
def _account(client: TestClient, name: str) -> contract.Account | None:
    return next((a for a in household_home(client).accounts if a.name == name), None)


@pytest.mark.spec("NW-011.a", "NW-012.b", "NW-013.a")
def test_an_account_by_hand_through_the_api(client: TestClient) -> None:
    origin = {"Origin": ORIGIN}
    area = {a["name"]: a["id"] for a in client.get("/api/shell").json()["areas"]}["Household"]

    def press(path: str, body: dict[str, object] | None = None) -> str:
        answer = client.post(path, json=body, headers=origin)
        assert answer.status_code == 200, answer.text
        return contract.Pressed.model_validate(answer.json()).undo

    def undo(token: str) -> None:
        answer = client.post("/api/money/undo", json={"undo": token}, headers=origin)
        assert answer.status_code == 200, answer.text

    body = {
        "name": "Holiday savings",
        "kind": "savings",
        "area": area,
        "value": {"minor": 250000, "currency": "EUR"},
        "on": "2026-12-09",
        "payees": [{"key": "name:example shop", "name": "Example Shop"}],
    }
    added = press("/api/money/accounts", body)
    account = _account(client, "Holiday savings")
    assert account is not None and account.balance is not None and account.did is not None
    assert (account.kind, account.account_kind, account.balance.minor) == (
        "holding",
        "savings",
        250000,
    )
    assert [p.name for p in account.payees] == ["Example Shop"]

    path = f"/api/money/accounts/{account.id}"
    valued = press(
        f"{path}/value", {"value": {"minor": 260000, "currency": "EUR"}, "on": "2026-12-09"}
    )
    changed = press(path, {"name": "Summer", "kind": "savings", "put": 200000, "payees": []})
    summer = _account(client, "Summer")
    assert summer is not None and summer.balance is not None and summer.did is not None
    assert summer.balance.minor == 260000 and summer.payees == []
    assert summer.did.up is not None and summer.did.up.minor == 60000
    removed = press(f"{path}/remove")
    assert _account(client, "Summer") is None
    for token in (removed, changed, valued):
        undo(token)
    back = _account(client, "Holiday savings")
    assert back is not None and back.balance is not None and back.balance.minor == 250000
    undo(added)
    assert _account(client, "Holiday savings") is None


@pytest.mark.spec("LED-033.b")
def test_a_bank_account_changed_through_the_api(client: TestClient) -> None:
    origin = {"Origin": ORIGIN}
    account = next(a for a in household_home(client).accounts if a.kind == "bank")
    path = f"/api/money/accounts/{account.id}"
    pressed = client.post(path, json={"name": "Pot", "kind": "savings"}, headers=origin)
    assert pressed.status_code == 200, pressed.text
    pot = _account(client, "Pot")
    assert pot is not None and (pot.id, pot.account_kind) == (account.id, "savings")
    assert client.post("/api/money/undo", json=pressed.json(), headers=origin).status_code == 200
    assert _account(client, "Pot") is None
    refused = client.post(f"{path}/remove", headers=origin)
    assert refused.status_code >= 400
    nobody = client.post("/api/money/accounts/holding:999999/remove", headers=origin)
    assert nobody.status_code == 409
