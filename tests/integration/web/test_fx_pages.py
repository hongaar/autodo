"""The exchange rates pages and the converted net worth total on the page (finance/fx-rates).

FX-001.a/b, FX-003.a, FX-005.a, FX-008.a, NW-004.a, NW-009.a/b. The ECB is a recording stand-in;
every rate and value is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.fx_rates import JOB
from tests.fixtures.fx import MARCH, Network, csv, ecb
from tests.fixtures.html import attr, one, select, text, texts
from tests.fixtures.net_worth import Worth, worth
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]


@dataclass
class Pages:
    w: Worth
    network: Network
    client: TestClient

    def get(self, path: str) -> str:
        response = self.client.get(path)
        assert response.status_code == 200, response.text
        return response.text

    def post(self, path: str, **data: str) -> Any:
        return self.client.post(path, data=data, headers={"Origin": ORIGIN}, follow_redirects=False)

    def on_and_fetch(self) -> None:
        assert self.post("/exchange-rates/enabled", enabled="on").status_code == 303
        self.w.instance.run_job(JOB, started_by="user:alex")


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pages]:
    network = Network().serve(MARCH)
    with worth(tmp_path, fx_source=ecb(network)) as w:
        site = _site(w.instance, w.claimed.clock)
        yield Pages(w, network, site.logged_in())


@pytest.mark.spec("FX-001.a")
def test_the_connection_is_off_on_the_pages(p: Pages) -> None:
    section = one(p.get("/connections"), "[data-fx-connection]")
    assert attr(section, "data-enabled") == "false"
    assert "Switch on" in text(one(section, "[data-testid='fx-switch']"))
    page = p.get("/exchange-rates")
    assert attr(one(page, "[data-fx-connection]"), "data-enabled") == "false"
    assert select(page, "[data-rate]") == []
    assert p.network.requests == []


@pytest.mark.spec("FX-001.b")
def test_switching_it_on_lists_the_host(p: Pages) -> None:
    response = p.post("/exchange-rates/enabled", enabled="on", back_to="connections")
    assert response.headers["location"] == "/connections#exchange-rates"
    page = p.get("/connections")
    section = one(page, "[data-fx-connection]")
    assert attr(section, "data-enabled") == "true"
    assert "data-api.ecb.europa.eu" in text(section)
    audit = p.get("/audit")
    assert "alex switched the exchange rates connection on" in audit


@pytest.mark.spec("FX-003.a")
def test_the_page_lists_the_rates_and_the_fetch(p: Pages) -> None:
    p.on_and_fetch()
    page = p.get("/exchange-rates")
    assert texts(page, "[data-rate] [data-rate-value]") == ["0.8500", "1.0800"]
    assert texts(page, "[data-rate] [data-rate-on]") == ["2027-03-31", "2027-03-31"]
    assert texts(page, "[data-rate] [data-rate-source]") == ["ECB", "ECB"]
    (fetch,) = select(page, "[data-fetch]")
    assert text(one(fetch, "[data-added]")) == "4"
    link = attr(one(fetch, "[data-response]"), "href")
    response = p.client.get(link)
    assert response.status_code == 200
    assert response.content == MARCH


@pytest.mark.spec("FX-005.a")
def test_rates_are_shown_exactly(p: Pages) -> None:
    p.network.serve(csv([("USD", "2027-03-31", "1.0832"), ("JPY", "2027-03-31", "162.47")]))
    p.on_and_fetch()
    page = p.get("/exchange-rates")
    assert texts(page, "[data-rate-value]") == ["162.47", "1.0832"]


@pytest.mark.spec("FX-008.a")
def test_setting_the_reporting_currency_on_the_page(p: Pages) -> None:
    p.on_and_fetch()
    assert p.post("/exchange-rates/currency", currency="USD").status_code == 303
    page = p.get("/exchange-rates")
    selected = one(page, "[data-reporting-currency] option[selected]")
    assert text(selected) == "USD"
    refused = p.post("/exchange-rates/currency", currency="XYZ")
    assert refused.status_code == 400
    assert "XYZ" in refused.text
    assert p.w.instance.fx_rates.reporting_currency() == "USD"
    assert "alex set the reporting currency to USD" in p.get("/audit")


def _holdings(w: Worth) -> None:
    w.value(w.holding("Example Savings"), "2027-03-01", "5000.00")
    w.value(w.holding("Example Brokerage", currency="USD"), "2027-03-01", "1000.00", "USD")
    w.value(w.holding("Example Loan", "liability", "GBP"), "2027-03-01", "500.00", "GBP")


def _net_worth(p: Pages) -> str:
    return p.get(f"/net-worth?on=2027-04-01&scope={p.w.household}")


@pytest.mark.spec("NW-004.a")
def test_no_converted_total_on_the_page_while_off(p: Pages) -> None:
    _holdings(p.w)
    page = _net_worth(p)
    assert len(select(page, "[data-total]")) == 3
    assert select(page, "[data-converted]") == []
    assert select(page, "[data-no-conversion]") == []


@pytest.mark.spec("NW-009.a")
def test_a_converted_total_on_the_page(p: Pages) -> None:
    _holdings(p.w)
    p.on_and_fetch()
    page = _net_worth(p)
    assert len(select(page, "[data-total]")) == 3
    converted = one(page, "[data-converted='EUR']")
    assert [text(one(converted, f"[data-{k}]")) for k in ("assets", "liabilities", "net")] == [
        "5925.93",
        "588.24",
        "5337.69",
    ]
    assert texts(converted, "[data-rate] [data-rate-value]") == ["0.8500", "1.0800"]
    assert texts(converted, "[data-rate] [data-rate-on]") == ["2027-03-31", "2027-03-31"]
    assert texts(converted, "[data-rate] [data-rate-source]") == ["ECB", "ECB"]


@pytest.mark.spec("NW-009.b")
def test_a_currency_without_a_usable_rate_on_the_page(p: Pages) -> None:
    _holdings(p.w)
    p.network.serve(csv([("USD", "2027-03-31", "1.0800"), ("GBP", "2027-03-20", "0.8500")]))
    p.on_and_fetch()
    page = _net_worth(p)
    assert len(select(page, "[data-total]")) == 3
    assert select(page, "[data-converted]") == []
    assert texts(page, "[data-no-conversion] [data-reason]") == [
        "GBP has no exchange rate within 7 days of 2027-04-01"
    ]
