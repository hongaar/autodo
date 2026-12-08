"""Exchange rates on an instance and the converted net worth total (finance/fx-rates).

FX-001.a/b, FX-002.b/c, FX-003.a/b, FX-004.a, FX-005.a/b, FX-008.a, NW-004.a (connection off),
NW-009.a/b. The ECB is a recording stand-in; every rate and value is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import httpx2
import pytest

from autodo.fx_rates import JOB, FxRejected
from autodo.ports.jobs import JobStatus
from tests.fixtures.fx import MARCH, Network, csv, ecb
from tests.fixtures.net_worth import Worth, worth


@dataclass
class Fx:
    w: Worth
    network: Network

    @property
    def instance(self):
        return self.w.instance

    def on(self) -> None:
        self.instance.fx_rates.set_enabled("alex", True)

    def run(self) -> tuple[JobStatus, str]:
        done = self.instance.run_job(JOB, started_by="user:alex")
        return done.status, done.message

    def events(self) -> list[str]:
        with self.instance.store.session() as session:
            return [e.summary for e in session.list_events(0, 200)]


@pytest.fixture
def fx(tmp_path: Path) -> Iterator[Fx]:
    network = Network().serve(MARCH)
    with worth(tmp_path, fx_source=ecb(network)) as w:
        yield Fx(w, network)


# ── the connection (FX-001) ─────────────────────────────────────────────────
@pytest.mark.spec("FX-001.a")
def test_off_by_default(fx: Fx) -> None:
    assert not fx.instance.fx_rates.enabled()
    assert JOB not in fx.instance.job_intervals()
    fx.w.claimed.clock.advance(days=1)
    status, message = fx.run()
    assert (status, message) == (JobStatus.SKIPPED, "the exchange rates connection is off")
    assert fx.network.requests == []
    assert fx.instance.fx_rates.fetches() == []


@pytest.mark.spec("FX-001.b")
def test_switching_it_on(fx: Fx) -> None:
    fx.on()
    assert fx.instance.fx_rates.enabled()
    assert fx.instance.job_intervals()[JOB] == timedelta(hours=24)
    assert "alex switched the exchange rates connection on" in fx.events()
    fx.run()
    fx.instance.fx_rates.set_enabled("alex", False)
    assert JOB not in fx.instance.job_intervals()
    assert len(fx.instance.fx_rates.latest()) == 2  # switching off keeps the rates
    assert fx.run()[0] is JobStatus.SKIPPED
    assert len(fx.network.requests) == 1


# ── only the ECB (FX-002) ───────────────────────────────────────────────────
@pytest.mark.spec("FX-002.b")
def test_a_redirect_fails_the_run(fx: Fx) -> None:
    fx.on()
    fx.network.serve(httpx2.Response(302, headers={"location": "https://other.example.net/x"}))
    status, message = fx.run()
    assert status is JobStatus.FAILED
    assert "other.example.net" in message
    assert fx.instance.fx_rates.latest() == []
    assert [r.url.host for r in fx.network.requests] == ["data-api.ecb.europa.eu"]


@pytest.mark.spec("FX-002.c")
def test_requests_carry_no_instance_data(fx: Fx) -> None:
    fx.w.value(fx.w.holding("Example Brokerage", currency="USD"), "2027-03-01", "1000.00", "USD")
    fx.w.value(fx.w.holding("Example Yen", currency="JPY"), "2027-03-01", "100000", "JPY")
    fx.on()
    assert fx.run()[0] is JobStatus.SUCCEEDED
    (sent,) = fx.network.requests
    assert "D..EUR" in sent.url.path
    seen = (str(sent.url) + str(dict(sent.headers)) + sent.content.decode()).lower()
    for word in ("usd", "jpy", "household", "alex", "cookie", "session"):
        assert word not in seen


# ── fetching (FX-003, FX-004) ───────────────────────────────────────────────
@pytest.mark.spec("FX-003.a")
def test_a_fetch_is_recorded(fx: Fx) -> None:
    fx.on()
    status, message = fx.run()
    assert status is JobStatus.SUCCEEDED, message
    latest = fx.instance.fx_rates.latest()
    assert [(r.currency, str(r.rate), r.on, r.source) for r in latest] == [
        ("GBP", "0.8500", date(2027, 3, 31), "ECB"),
        ("USD", "1.0800", date(2027, 3, 31), "ECB"),
    ]
    (fetch,) = fx.instance.fx_rates.fetches()
    assert (fetch.ok, fetch.added, fetch.start, fetch.end) == (
        True,
        4,
        date(1999, 1, 4),
        date(2027, 3, 31),
    )
    assert fx.instance.fx_rates.fetch_body(fetch.id) == MARCH


@pytest.mark.spec("FX-003.b")
def test_fetching_again_adds_nothing(fx: Fx) -> None:
    fx.on()
    fx.run()
    before = fx.instance.fx_rates.latest()
    status, message = fx.run()
    assert status is JobStatus.SUCCEEDED
    assert message == "added 0 exchange rates from 2027-03-24"
    assert fx.network.requests[1].url.params["startPeriod"] == "2027-03-24"
    second, _ = fx.instance.fx_rates.fetches()
    assert (second.ok, second.added) == (True, 0)
    assert fx.instance.fx_rates.latest() == before


@pytest.mark.spec("FX-004.a")
def test_a_failed_fetch_keeps_the_rates(fx: Fx) -> None:
    fx.on()
    fx.run()
    before = fx.instance.fx_rates.latest()
    fx.network.serve(httpx2.Response(503), b"<html>maintenance</html>")
    first = fx.run()
    second = fx.run()
    assert first[0] is JobStatus.FAILED and "503" in first[1]
    assert second[0] is JobStatus.FAILED and "could not be read" in second[1]
    failed = [f for f in fx.instance.fx_rates.fetches() if not f.ok]
    assert len(failed) == 2
    assert all(f.added == 0 and f.reason for f in failed)
    assert fx.instance.fx_rates.latest() == before
    with fx.instance.store.session() as session:
        assert session.job_histories()[JOB].latest.status is JobStatus.FAILED  # type: ignore[union-attr]


# ── exact rates (FX-005) ────────────────────────────────────────────────────
@pytest.mark.spec("FX-005.a")
def test_rates_are_stored_exactly(fx: Fx) -> None:
    fx.network.serve(csv([("USD", "2027-03-31", "1.0832"), ("JPY", "2027-03-31", "162.47")]))
    fx.on()
    fx.run()
    assert [(r.currency, str(r.rate), r.source) for r in fx.instance.fx_rates.latest()] == [
        ("JPY", "162.47", "ECB"),
        ("USD", "1.0832", "ECB"),
    ]


@pytest.mark.spec("FX-005.b")
def test_a_republished_rate(fx: Fx) -> None:
    fx.network.serve(csv([("USD", "2027-03-31", "1.0832")]), csv([("USD", "2027-03-31", "1.0835")]))
    fx.on()
    fx.run()
    fx.run()
    (usd,) = fx.instance.fx_rates.latest()
    assert usd.rate == Decimal("1.0835")
    assert fx.instance.fx_rates.rate_on("USD", date(2027, 4, 1)) == usd
    assert [f.added for f in fx.instance.fx_rates.fetches()] == [1, 1]
    with fx.instance.store.session() as session:
        kept = session.fx_rates_near("ECB", "USD", date(2027, 3, 31), 0)
    assert sorted(str(r.rate) for r in kept) == ["1.0832", "1.0835"]


# ── the reporting currency (FX-008) ─────────────────────────────────────────
@pytest.mark.spec("FX-008.a")
def test_setting_the_reporting_currency(fx: Fx) -> None:
    assert fx.instance.fx_rates.reporting_currency() == "EUR"
    fx.on()
    fx.run()
    assert fx.instance.fx_rates.set_reporting_currency("alex", "usd") == "USD"
    assert fx.instance.fx_rates.reporting_currency() == "USD"
    assert "alex set the reporting currency to USD" in fx.events()
    for wrong in ("XYZ", "JPY"):
        with pytest.raises(FxRejected):
            fx.instance.fx_rates.set_reporting_currency("alex", wrong)
    assert fx.instance.fx_rates.reporting_currency() == "USD"


# ── the converted net worth (NW-004, NW-009) ────────────────────────────────
def _holdings(w: Worth) -> None:
    w.value(w.holding("Example Savings"), "2027-03-01", "5000.00")
    w.value(w.holding("Example Brokerage", currency="USD"), "2027-03-01", "1000.00", "USD")
    w.value(w.holding("Example Loan", "liability", "GBP"), "2027-03-01", "500.00", "GBP")


@pytest.mark.spec("NW-004.a")
def test_no_converted_total_while_the_connection_is_off(fx: Fx) -> None:
    _holdings(fx.w)
    fx.on()
    fx.run()
    fx.instance.fx_rates.set_enabled("alex", False)
    page = fx.w.page("2027-04-01")
    assert (page.converted, page.unconverted) == (None, ())
    assert [t.currency for t in page.totals] == ["EUR", "GBP", "USD"]


@pytest.mark.spec("NW-009.a")
def test_a_converted_total(fx: Fx) -> None:
    _holdings(fx.w)
    fx.on()
    fx.run()
    page = fx.w.page("2027-04-01")
    assert [t.currency for t in page.totals] == ["EUR", "GBP", "USD"]
    converted = page.converted
    assert converted is not None
    assert (converted.currency, converted.assets, converted.liabilities, converted.net) == (
        "EUR",
        592593,
        58824,
        533769,
    )
    assert [(r.currency, str(r.rate), r.on, r.source) for r in converted.rates] == [
        ("GBP", "0.8500", date(2027, 3, 31), "ECB"),
        ("USD", "1.0800", date(2027, 3, 31), "ECB"),
    ]


@pytest.mark.spec("NW-009.b")
def test_a_currency_without_a_usable_rate(fx: Fx) -> None:
    _holdings(fx.w)
    fx.network.serve(csv([("USD", "2027-03-31", "1.0800"), ("GBP", "2027-03-20", "0.8500")]))
    fx.on()
    fx.run()
    page = fx.w.page("2027-04-01")
    assert page.converted is None
    assert page.unconverted == ("GBP has no exchange rate within 7 days of 2027-04-01",)
    assert len(page.totals) == 3
