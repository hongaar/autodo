"""Bank connections in the Office API (CON-023 to CON-025, SEB-001.a, SEB-002.a, SEB-003.c,
SRB-001.b, ST2-001, LED-030.a).

Enable Banking, Revolut Business and Trading 212 are fakes; every IBAN is made at runtime
with the bank code ``FAKE``.
"""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx2
import pytest
from fastapi.testclient import TestClient

from autodo.adapters.web.api.contracts.office import ENDPOINTS
from tests.fixtures.banks import Account, FakeEnableBanking, FakeRevolut, FakeTrading212, Tx
from tests.fixtures.instance import PASSWORD
from tests.fixtures.site import ORIGIN, Site
from tests.fixtures.synthetic.camt import Entry, Statement, camt053

APP_ID = "1a2b3c4d-0000-4000-8000-000000000001"


def fakes(site: Site) -> tuple[FakeEnableBanking, FakeRevolut]:
    nets = site.instance.options.bank_networks
    assert nets is not None
    eb, rev = nets["enable-banking"], nets["revolut-business"]
    assert isinstance(eb, FakeEnableBanking) and isinstance(rev, FakeRevolut)
    return eb, rev


def send(app: TestClient, method: str, path: str, body: object = None) -> httpx2.Response:
    return app.request(method, f"/api/office{path}", json=body, headers={"Origin": ORIGIN})


def ok(response: Any) -> Any:
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def app(site: Site) -> TestClient:
    site.clock.now = datetime(2026, 12, 16, 3, 10, tzinfo=UTC)
    return site.logged_in()


def set_up(app: TestClient) -> dict[str, Any]:
    made = ok(send(app, "POST", "/connections/bank/setup"))
    return ok(send(app, "PUT", "/connections/bank/setup", {"app_id": APP_ID})) | {"first": made}


def household(site: Site) -> int:
    found = site.instance.scopes.areas()
    return found[0].id if found else site.instance.scopes.add_scope("alex", "Household").id


def connect(site: Site, app: TestClient) -> dict[str, Any]:
    """Choose Fakebank, sign in, come back to the return address, pick Household for both."""
    eb, _ = fakes(site)
    start = ok(send(app, "POST", "/connections/bank/start", {"name": "Fakebank"}))
    landed = urlsplit(eb.sign_in(start["url"]))
    back = app.get(f"{landed.path}?{landed.query}")
    assert back.status_code == 303, back.text
    connection = int(parse_qs(urlsplit(back.headers["location"]).query)["bank"][0])
    row = ok(send(app, "GET", "/connections"))["bank_connections"][0]
    assert row["id"] == connection
    areas = {str(a["id"]): household(site) for a in row["accounts"]}
    return ok(send(app, "PUT", f"/connections/bank/{connection}/areas", {"areas": areas}))


@pytest.mark.spec("CON-025.a")
def test_one_list_of_banks(site: Site, app: TestClient) -> None:
    before = ok(send(app, "GET", "/connections/bank/banks"))
    assert not before["ready"]
    assert "Revolut Business" in [b["name"] for b in before["banks"]]
    set_up(app)
    found = ok(send(app, "GET", "/connections/bank/banks"))
    assert found["ready"]
    names = [b["name"] for b in found["banks"]]
    assert names == ["Fakebank", "Revolut Business", "Testbank", "Trading 212", "Wise"]
    assert "Enable Banking" not in str(found)
    assert [b["how"] for b in found["banks"]] == ["sign_in", "key", "sign_in", "key", "sign_in"]


@pytest.mark.spec("SEB-001.a")
def test_no_answer_holds_the_private_key(site: Site, app: TestClient) -> None:
    setup = set_up(app)
    assert setup["first"]["public_key"].startswith("-----BEGIN PUBLIC KEY-----")
    assert setup["back"].endswith("/api/office/connections/bank/back")
    with site.instance.store.session() as session:
        app_row = session.bank_app("enable-banking")
    assert app_row is not None
    private = app_row[1].splitlines()[5]
    answers = [
        app.get(f"/api/{e.path.lstrip('/')}").text
        for e in ENDPOINTS
        if e.method == "GET" and "{" not in e.path and e.name != "office.may"
    ]
    assert all(private not in a for a in answers)


@pytest.mark.spec("SEB-002.a", "CON-023.a")
def test_connect_and_list(site: Site, app: TestClient) -> None:
    eb, rev = fakes(site)
    current = Account("Current account", transactions=[Tx("-12.50", "2026-12-15")])
    eb.with_bank("Fakebank", current, Account("Savings account"))
    rev.accounts = [Account("Main", opening="10.00")]
    set_up(app)
    row = connect(site, app)
    assert row["state"] == "fine" and row["how"] == "sign_in"
    assert [a["area"] for a in row["accounts"]] == [household(site)] * 2
    assert row["last_fetch"].startswith("2026-12-16T03:10")
    assert row["until"].startswith("2027-06-14")
    made = ok(
        send(app, "POST", "/connections/bank/key", {"bank": "Revolut Business", "key": rev.key})
    )
    area = {str(made["accounts"][0]["id"]): household(site)}
    ok(send(app, "PUT", f"/connections/bank/{made['id']}/areas", {"areas": area}))
    file_only = Statement(
        iban=Account("Other").iban,
        id="2026-12",
        start="2026-12-01",
        end="2026-12-08",
        opening="5.00",
    )
    site.instance.ledger.upload("alex", household(site), "dec.xml", camt053(file_only))
    found = ok(send(app, "GET", "/connections"))
    assert [c["bank"] for c in found["bank_connections"]] == ["Fakebank", "Revolut Business"]
    assert [(b["last4"], b["last_statement"]) for b in found["banks"]] == [
        (file_only.iban[-4:], "2026-12-08")
    ]
    assert rev.key not in str(found)


@pytest.mark.spec("CON-024.a")
def test_a_refused_fetch_needs_you(site: Site, app: TestClient) -> None:
    eb, _ = fakes(site)
    current = Account("Current account", opening="1000.00")
    eb.with_bank("Fakebank", current)
    setup = set_up(app)
    row = connect(site, app)
    current.transactions.append(Tx("-123.45", "2026-12-17"))
    current.balance = "876.50"  # a difference, which is no reason to say so
    site.clock.now = datetime(2026, 12, 16, 9, 10, tzinfo=UTC)
    eb.today = datetime(2026, 12, 17, tzinfo=UTC).date()
    after = ok(send(app, "POST", f"/connections/bank/{row['id']}/fetch"))
    assert (after["state"], after["reason"]) == ("fine", None)
    eb.public_pem, eb.app_id = setup["first"]["public_key"], "another"  # not accepted any more
    refused = ok(send(app, "POST", f"/connections/bank/{row['id']}/fetch"))
    assert (refused["state"], refused["reason"]) == ("needs_you", "refused")


@pytest.mark.spec("SEB-003.c")
def test_fetch_now(site: Site, app: TestClient) -> None:
    eb, _ = fakes(site)
    eb.with_bank("Fakebank", Account("Current account"))
    set_up(app)
    row = connect(site, app)
    site.clock.now = datetime(2026, 12, 16, 9, 30, tzinfo=UTC)
    after = ok(send(app, "POST", f"/connections/bank/{row['id']}/fetch"))
    assert after["last_fetch"].startswith("2026-12-16T09:30")


@pytest.mark.spec("ACT-022.a")
def test_autodo_fetched_the_payment_you_asked_for(site: Site, app: TestClient) -> None:
    eb, _ = fakes(site)
    eb.with_bank("Fakebank", Account("Current account", transactions=[Tx("-12.50", "2026-12-15")]))
    set_up(app)
    connect(site, app)  # alex picks the areas, and that fetches
    on_file = Statement(
        iban=Account("Other").iban,
        id="2026-12",
        start="2026-12-01",
        end="2026-12-08",
        opening="5.00",
        entries=[Entry("-3.00", "2026-12-02", "Example Shop")],
    )
    site.instance.ledger.upload("alex", household(site), "dec.xml", camt053(on_file))
    with site.instance.store.session() as session:
        found = session.items("transaction")
    assert len(found) == 2 and {i.created_by for i in found} == {"user:alex"}
    came = [ok(app.get(f"/api/history/{i.id}"))["steps"][-1] for i in found]
    assert {(s["code"], s["who"], s["facts"]["by"]) for s in came} == {
        ("came", "autodo", "bank"),
        ("came", "autodo", "file"),
    }


@pytest.mark.spec("SRB-001.b")
def test_a_refused_key(site: Site, app: TestClient) -> None:
    _, rev = fakes(site)
    rev.accounts = [Account("Main")]
    answer = send(
        app, "POST", "/connections/bank/key", {"bank": "Revolut Business", "key": "wrong-key-0000"}
    )
    assert answer.status_code == 422
    assert answer.json()["error"]["fields"] == {"key": "key_refused"}
    assert ok(send(app, "GET", "/connections"))["bank_connections"] == []


@pytest.mark.spec("ST2-001.a", "ST2-001.c")
def test_connect_trading212(site: Site, app: TestClient) -> None:
    nets = site.instance.options.bank_networks
    assert nets is not None
    fake = nets["trading212"]
    assert isinstance(fake, FakeTrading212)
    fake.invested = "100.00"
    body = {"bank": "Trading 212", "key": fake.key, "secret": fake.secret}
    fake.denied = {"/history/dividends"}
    answer = send(app, "POST", "/connections/bank/key", body)
    assert answer.status_code == 422
    assert answer.json()["error"]["fields"] == {"key": "key_dividends"}
    fake.denied = set()
    made = ok(send(app, "POST", "/connections/bank/key", body))
    assert (made["how"], made["until"]) == ("key", None)
    area = {str(made["accounts"][0]["id"]): household(site)}
    row = ok(send(app, "PUT", f"/connections/bank/{made['id']}/areas", {"areas": area}))
    assert row["state"] == "fine"
    changed = ok(send(app, "POST", "/connections/bank/key", {**body, "connection": made["id"]}))
    assert changed["id"] == made["id"]
    [account] = ok(app.get("/api/money"))["accounts"]
    assert (account["name"], account["number"]) == ("Trading 212", "0468")
    said = str(ok(send(app, "GET", "/connections"))) + str(changed)
    assert fake.key not in said and fake.secret not in said


def test_a_return_address_that_answers_nothing(site: Site, app: TestClient) -> None:
    set_up(app)
    back = app.get("/api/office/connections/bank/back?state=nobody&code=x")
    assert back.status_code == 303
    assert back.headers["location"] == "/office/connections?bank_error=state"


@pytest.mark.spec("API-010.a", "API-010.b")
def test_back_from_the_bank_without_a_session(site: Site, app: TestClient) -> None:
    eb, _ = fakes(site)
    eb.with_bank("Fakebank", Account("Current account"))
    set_up(app)
    start = ok(send(app, "POST", "/connections/bank/start", {"name": "Fakebank"}))
    landed = urlsplit(eb.sign_in(start["url"]))
    out = site.client()
    page = out.get(f"{landed.path}?{landed.query}")
    assert page.status_code == 200
    assert page.headers["content-type"].startswith("text/html")
    refresh = re.search(r'http-equiv="refresh" content="0;url=([^"]+)"', page.text)
    assert refresh is not None
    again = html.unescape(refresh[1])
    assert again.startswith(f"{landed.path}?{landed.query}")
    asked = out.get(again)
    assert asked.status_code == 303
    login = urlsplit(asked.headers["location"])
    assert login.path == "/login"
    assert ok(send(app, "GET", "/connections"))["bank_connections"] == []
    answer = out.post(
        "/api/firstrun/login",
        json={"user": "alex", "password": PASSWORD, "next": parse_qs(login.query)["next"][0]},
        headers={"Origin": ORIGIN},
    )
    back = out.get(ok(answer)["to"])
    assert back.headers["location"].startswith("/office/connections?bank=")
    assert len(ok(send(app, "GET", "/connections"))["bank_connections"]) == 1


@pytest.mark.spec("API-010.a")
def test_a_return_address_puts_nothing_of_its_own_in_the_page(site: Site) -> None:
    for path in ("bank/back", "ai/openrouter/done"):
        page = site.client().get(f'/api/office/connections/{path}?state="><script>x</script>')
        assert page.status_code == 200
        assert "<script" not in page.text


def test_remove(site: Site, app: TestClient) -> None:
    eb, _ = fakes(site)
    eb.with_bank("Fakebank", Account("Current account"))
    set_up(app)
    row = connect(site, app)
    ok(send(app, "DELETE", f"/connections/bank/{row['id']}"))
    assert ok(send(app, "GET", "/connections"))["bank_connections"] == []
    assert send(app, "POST", f"/connections/bank/{row['id']}/fetch").status_code == 404


@pytest.mark.spec("LED-030.a")
def test_where_an_accounts_payments_come_from(site: Site, app: TestClient) -> None:
    eb, _ = fakes(site)
    current = Account("Current account")
    eb.with_bank("Fakebank", current)
    set_up(app)
    connect(site, app)
    other = Statement(
        iban=Account("Other").iban,
        id="2026-12",
        start="2026-12-01",
        end="2026-12-08",
        opening="5.00",
    )
    site.instance.ledger.upload("alex", household(site), "dec.xml", camt053(other))
    accounts = ok(app.get("/api/money"))["accounts"]
    by_number = {a["number"]: a for a in accounts if a["kind"] == "bank"}
    fetched = by_number[current.iban[-4:]]
    assert fetched["fetched_from"] == "Fakebank"
    assert fetched["fetched_at"].startswith("2026-12-16T03:10")
    filed = by_number[other.iban[-4:]]
    assert (filed["fetched_from"], filed["on"]) == (None, "2026-12-08")
