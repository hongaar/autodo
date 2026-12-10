"""The net worth pages (finance/net-worth): the overview, a holding, the forms, the trace.

NW-001.a, NW-002.b, NW-004.a, NW-010.a, NW-006.a, NW-008.a/b. Every value is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from bs4 import Tag
from fastapi.testclient import TestClient

from autodo.core.objects import ObjectStore
from autodo.instance import Instance
from tests.fixtures.html import attr, one, select, text, texts
from tests.fixtures.net_worth import Worth, worth
from tests.fixtures.synthetic.camt import EXAMPLE_HOUSEHOLD
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]


@dataclass
class Pages:
    w: Worth
    client: TestClient

    @property
    def instance(self) -> Instance:
        return self.w.instance

    def get(self, on: str, scope: int | None = None) -> str:
        query = f"?on={on}" + ("" if scope is None else f"&scope={scope}")
        response = self.client.get(f"/net-worth{query}")
        assert response.status_code == 200, response.text
        return response.text

    def post(self, path: str, **data: str) -> Any:
        return self.client.post(path, data=data, headers={"Origin": ORIGIN}, follow_redirects=False)


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pages]:
    with worth(tmp_path) as w:
        site = _site(w.instance, w.claimed.clock)
        yield Pages(w, site.logged_in())


def _line(page: str, name: str) -> Tag:
    return one(page, f"[data-line='{name}']")


@pytest.mark.spec("NW-001.a")
def test_adding_a_holding_on_the_page(p: Pages) -> None:
    response = p.post(
        "/net-worth",
        name="Example Savings",
        kind="asset",
        currency="EUR",
        scope_id=str(p.w.household),
    )
    assert response.status_code == 303
    page = p.get("2027-03-01", p.w.household)
    assets = one(page, "[data-section='assets']")
    row = one(assets, "[data-line='Example Savings']")
    assert text(one(row, "[data-no-value]")) == "no value"
    assert attr(one(row, "[data-source-link]"), "href").startswith("/net-worth/holdings/")


def test_a_refused_holding_says_why(p: Pages) -> None:
    response = p.post(
        "/net-worth", name="Example Boat", kind="asset", currency="EUX", scope_id=str(p.w.household)
    )
    assert response.status_code == 400
    assert "ISO 4217" in response.text


@pytest.mark.spec("NW-002.b")
def test_recording_values_on_the_holding_page(p: Pages) -> None:
    fund = p.w.holding("Example Fund")
    for amount in ("1100.00", "1010.00"):
        response = p.post(f"/net-worth/holdings/{fund}", on="2027-03-31", amount=amount)
        assert response.status_code == 303
    page = p.client.get(f"/net-worth/holdings/{fund}").text
    assert texts(page, "[data-valuation] [data-value]") == ["EUR 1010.00", "EUR 1100.00"]
    assert texts(page, "[data-recorded-by]") == ["alex", "alex"]
    assert all(texts(page, "[data-recorded-at]"))
    refused = p.post(f"/net-worth/holdings/{fund}", on="2027-03-31", amount="-5.00")
    assert refused.status_code == 400
    overview = p.get("2027-04-01")
    assert text(one(_line(overview, "Example Fund"), "[data-value]")) == "EUR 1010.00"


@pytest.mark.spec("NW-004.a")
def test_totals_in_two_currencies_on_the_page(p: Pages) -> None:
    p.w.statement("2027-02-28", "1000.00", "-123.45", "50.00")
    p.w.value(p.w.holding("Example Savings"), "2027-02-01", "5000.00")
    p.w.value(p.w.holding("Example Mortgage", "liability"), "2027-02-01", "200000.00")
    p.w.value(p.w.holding("Example Brokerage", currency="USD"), "2027-02-01", "1000.00", "USD")
    p.w.holding("Example Car")
    page = p.get("2027-03-01", p.w.household)
    eur = one(page, "[data-total='EUR']")
    usd = one(page, "[data-total='USD']")
    assert [text(one(eur, f"[data-{k}]")) for k in ("assets", "liabilities", "net")] == [
        "5926.55",
        "200000.00",
        "-194073.45",
    ]
    assert [text(one(usd, f"[data-{k}]")) for k in ("assets", "liabilities", "net")] == [
        "1000.00",
        "0.00",
        "1000.00",
    ]
    assert len(select(page, "[data-total]")) == 2
    assert text(one(_line(page, "Example Car"), "[data-no-value]")) == "no value"
    liabilities = one(page, "[data-section='liabilities']")
    assert texts(liabilities, "[data-line] [data-source-link]") == ["Example Mortgage"]


@pytest.mark.spec("NW-010.a")
def test_the_page_names_the_areas_it_includes(p: Pages) -> None:
    p.w.holding("Example Savings")
    p.w.holding("Example Kids Savings", scope=p.w.kids)
    p.w.holding("Example BV Car", scope=p.w.bv)
    page = p.get("2027-03-01", p.w.household)
    assert text(one(page, "[data-included]")) == "Includes Household."
    names = texts(page, "[data-section='assets'] [data-source-link]")
    assert names == ["Example Savings"]
    everything = p.get("2027-03-01")
    assert len(select(everything, "[data-section='assets'] [data-line]")) == 3
    assert text(one(everything, "[data-included]")) == "Includes Example BV, Household, Kids."
    assert p.client.get("/net-worth?scope=9999").status_code == 404


@pytest.mark.spec("NW-006.a")
def test_pensions_on_the_page(p: Pages) -> None:
    p.w.value(p.w.holding("Example Savings"), "2027-01-01", "5000.00")
    fund = p.w.holding("Example Pension Fund", "pension")
    state = p.w.holding("Example State Pension", "pension")
    p.w.pension(fund, "2027-01-01", "12000.00", "2055-07-01", capital="150000.00")
    response = p.post(
        f"/net-worth/holdings/{state}", on="2027-01-01", payout="9000.00", payout_from="2056-03-01"
    )
    assert response.status_code == 303
    page = p.get("2027-03-01", p.w.household)
    pensions = one(page, "[data-section='pensions']")
    row = one(pensions, "[data-line='Example Pension Fund']")
    assert text(one(row, "[data-payout]")) == "EUR 12000.00"
    assert text(one(row, "[data-payout-from]")) == "2055-07-01"
    assert text(one(row, "[data-capital]")) == "EUR 150000.00"
    other = one(pensions, "[data-line='Example State Pension']")
    assert text(one(other, "[data-payout-from]")) == "2056-03-01"
    assert text(one(pensions, "[data-payout-sum]")) == "EUR 21000.00"
    assert text(one(one(page, "[data-total='EUR']"), "[data-net]")) == "5000.00"


@pytest.mark.spec("NW-008.a")
def test_from_a_number_to_its_source(p: Pages) -> None:
    p.w.statement("2027-02-28", "1000.00", "-1.00", name="statement-2027-02.xml")
    fund = p.w.holding("Example Fund")
    sha = ObjectStore(p.instance.backend, p.instance.keys).put(b"%PDF-1.4 synthetic")
    filed = p.instance.assistant.request(
        "archive.file",
        p.w.household,
        {
            "source_item": p.instance.scopes.add_item(
                "user:alex", p.w.household, "note", "A synthetic note", "user"
            ),
            "file_key": "file",
            "filename": "fund.pdf",
            "mime": "application/pdf",
            "object_sha": sha,
            "size": 18,
            "fields": {
                "type": "statement",
                "title": "Example Fund statement 2027",
                "date": "2027-03-31",
                "counterparty": "Example Fund",
                "amount": "",
                "currency": "",
                "end_date": "",
            },
        },
        actor="user:alex",
    )
    assert filed.result is not None, filed.error
    document = int(filed.result["document_id"])
    response = p.post(
        f"/net-worth/holdings/{fund}", on="2027-03-31", amount="1000.00", document=str(document)
    )
    assert response.status_code == 303
    page = p.get("2027-04-01")
    account = _line(page, EXAMPLE_HOUSEHOLD)
    (account_id,) = [a.id for a in p.instance.ledger.accounts()]
    assert attr(one(account, "[data-source-link]"), "href") == f"/ledger/accounts/{account_id}"
    file_link = one(account, "[data-statement-file]")
    assert text(file_link) == "statement-2027-02.xml"
    download = p.client.get(attr(file_link, "href"))
    assert download.status_code == 200
    assert b"<IBAN>" + EXAMPLE_HOUSEHOLD.encode() + b"</IBAN>" in download.content
    href = attr(one(_line(page, "Example Fund"), "[data-source-link]"), "href")
    holding = p.client.get(href).text
    assert texts(holding, "[data-recorded-by]") == ["alex"]
    assert text(one(holding, "[data-recorded-at]"))
    link = one(holding, "[data-document-link]")
    assert (text(link), attr(link, "href")) == (
        "Example Fund statement 2027",
        f"/documents/{document}",
    )


@pytest.mark.spec("NW-008.b")
def test_stale_values_are_marked_on_the_page(p: Pages) -> None:
    p.w.value(p.w.holding("Example House"), "2026-01-15", "300000.00")
    p.w.value(p.w.holding("Example Fund"), "2027-03-31", "1000.00")
    page = p.get("2027-04-01")
    assert select(_line(page, "Example House"), "[data-testid='stale']")
    assert not select(_line(page, "Example Fund"), "[data-testid='stale']")
