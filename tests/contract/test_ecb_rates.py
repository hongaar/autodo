"""The ECB rate source reaches only its declared host and sends no instance data
(finance/fx-rates): FX-002.a/b/c, and reading its CSV exactly (FX-005.a)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import httpx2
import pytest

from autodo.adapters.fx.ecb import HOST, OneHost, Refused, client, parse
from autodo.ports.fx_rates import FetchFailed
from tests.fixtures.fx import MARCH, Network, csv, ecb


@pytest.mark.spec("FX-002.a")
def test_another_host_is_refused() -> None:
    network = Network().serve(MARCH)
    with client(network) as http:
        with pytest.raises(Refused, match=r"other\.example\.net"):
            http.get("https://other.example.net/service/data")
        with pytest.raises(Refused):
            http.get(f"http://{HOST}/service/data")  # not HTTPS
    assert network.requests == []
    with client(network) as http:
        assert http.get(f"https://{HOST}/service/data").status_code == 200
    assert [r.url.host for r in network.requests] == [HOST]


@pytest.mark.spec("FX-002.b")
def test_a_redirect_is_refused() -> None:
    network = Network().serve(
        httpx2.Response(302, headers={"location": "https://other.example.net/rates.csv"})
    )
    with pytest.raises(FetchFailed, match=r"other\.example\.net"):
        ecb(network).fetch(None)
    assert [r.url.host for r in network.requests] == [HOST]


def test_a_redirect_on_the_same_host_is_not_followed() -> None:
    network = Network().serve(httpx2.Response(301, headers={"location": "/elsewhere"}))
    with pytest.raises(FetchFailed, match="301"):
        ecb(network).fetch(None)
    assert len(network.requests) == 1


@pytest.mark.spec("FX-002.c")
def test_a_request_asks_for_every_currency_and_a_start_date_only() -> None:
    network = Network().serve(MARCH)
    ecb(network).fetch(date(2027, 3, 24))
    (sent,) = network.requests
    assert sent.method == "GET"
    assert sent.url.path == "/service/data/EXR/D..EUR.SP00.A"
    assert dict(sent.url.params) == {
        "startPeriod": "2027-03-24",
        "format": "csvdata",
        "detail": "dataonly",
    }
    assert sent.content == b""
    assert "cookie" not in sent.headers and "authorization" not in sent.headers
    assert sent.headers["user-agent"] == "autodo"


def test_the_first_fetch_asks_for_the_whole_history() -> None:
    network = Network().serve(MARCH)
    ecb(network).fetch(None)
    assert network.requests[0].url.params["startPeriod"] == "1999-01-04"


@pytest.mark.spec("FX-005.a")
def test_rates_are_read_exactly() -> None:
    body = csv([("USD", "2027-03-31", "1.0832"), ("JPY", "2027-03-31", "162.47")])
    assert parse(body) == (
        ("USD", date(2027, 3, 31), Decimal("1.0832")),
        ("JPY", date(2027, 3, 31), Decimal("162.47")),
    )
    assert str(parse(body)[1][2]) == "162.47"


def test_a_day_without_a_rate_is_skipped() -> None:
    assert parse(csv([("USD", "2027-03-31", ""), ("GBP", "2027-03-31", "NaN")])) == ()


@pytest.mark.parametrize(
    "body",
    [
        b"<html>maintenance</html>",
        b"\xff\xfe\x00",
        csv([("USD", "2027-03-31", "-1.0")]),
        csv([("USD", "31-03-2027", "1.08")]),
        csv([("usd", "2027-03-31", "1.08")]),
    ],
)
def test_an_unreadable_answer_fails(body: bytes) -> None:
    with pytest.raises(FetchFailed, match="could not be read"):
        parse(body)


def test_a_server_error_fails_the_fetch() -> None:
    network = Network().serve(httpx2.Response(503))
    with pytest.raises(FetchFailed, match="503"):
        ecb(network).fetch(None)


def test_an_unreachable_server_fails_the_fetch() -> None:
    class Down(httpx2.BaseTransport):
        def handle_request(self, request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ConnectError("down", request=request)

    with pytest.raises(FetchFailed, match="could not be reached"):
        ecb(Down()).fetch(None)  # type: ignore[arg-type]


def test_the_guard_wraps_the_real_transport_by_default() -> None:
    assert isinstance(OneHost().inner, httpx2.HTTPTransport)
