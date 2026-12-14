"""Euro reference rates from the ECB data API (finance/fx-rates, FX-002, FX-003).

One host, ``data-api.ecb.europa.eu``, over HTTPS. Every request goes through :class:`OneHost`
(:mod:`autodo.adapters.net.onehost`),
which refuses any other host and any redirect away from it before a byte is sent (constitution
P1). A request asks for every currency (``D..EUR``) and a start date, nothing else: no amount, no
currency taken from the instance, no cookie or credential (FX-002.c, P2). Rates are read from the
CSV as decimal text, never through a float (P10).
"""

from __future__ import annotations

import csv
import io
import re
from datetime import date
from decimal import Decimal, InvalidOperation

import httpx2 as httpx

from autodo.adapters.net.onehost import OneHost as _OneHost
from autodo.adapters.net.onehost import Refused
from autodo.ports.fx_rates import Fetched, FetchFailed

HOST = "data-api.ecb.europa.eu"
BASE = f"https://{HOST}"
PATH = "/service/data/EXR/D..EUR.SP00.A"
FIRST_DAY = date(1999, 1, 4)
"""The first reference date the ECB publishes: the whole history starts here (FX-003)."""
NAME = "ECB"
VERSION = "ecb-csv-1"
CODE = re.compile(r"^[A-Z]{3}$")


class OneHost(_OneHost):
    """The shared one-host transport, declaring the ECB's host."""

    def __init__(self, inner: httpx.BaseTransport | None = None, host: str = HOST) -> None:
        super().__init__(host, inner)


def client(inner: httpx.BaseTransport | None = None, timeout_s: float = 120) -> httpx.Client:
    return httpx.Client(
        transport=OneHost(inner),
        follow_redirects=False,
        timeout=timeout_s,
        trust_env=False,
        headers={"User-Agent": "autodo", "Accept": "text/csv"},
    )


def parse(body: bytes) -> tuple[tuple[str, date, Decimal], ...]:
    """The rates in an ECB ``csvdata`` answer; anything else fails the fetch (FX-004)."""
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise FetchFailed("the ECB's answer could not be read: it is not text") from None
    reader = csv.DictReader(io.StringIO(text))
    needed = {"CURRENCY", "TIME_PERIOD", "OBS_VALUE"}
    if reader.fieldnames is None or not needed <= set(reader.fieldnames):
        raise FetchFailed("the ECB's answer could not be read: it is not the expected CSV")
    rates: list[tuple[str, date, Decimal]] = []
    for row in reader:
        raw = (row.get("OBS_VALUE") or "").strip()
        if not raw or raw.upper() == "NAN":
            continue  # no rate that day
        currency = (row.get("CURRENCY") or "").strip()
        try:
            on = date.fromisoformat((row.get("TIME_PERIOD") or "").strip())
            rate = Decimal(raw)
        except (ValueError, InvalidOperation):
            raise FetchFailed(f"the ECB's answer could not be read: “{raw}”") from None
        if not CODE.match(currency) or not rate.is_finite() or rate <= 0:
            raise FetchFailed(f"the ECB's answer could not be read: {currency} {raw}")
        rates.append((currency, on, rate))
    return tuple(rates)


class EcbRates:
    """The ECB as a rate source. ``inner`` stands in for the network in tests."""

    name = NAME
    host = HOST
    version = VERSION

    def __init__(self, inner: httpx.BaseTransport | None = None, timeout_s: float = 120) -> None:
        self.inner = inner
        self.timeout_s = timeout_s

    def fetch(self, since: date | None) -> Fetched:
        start = max(since or FIRST_DAY, FIRST_DAY)
        params = {"startPeriod": start.isoformat(), "format": "csvdata", "detail": "dataonly"}
        try:
            with client(self.inner, self.timeout_s) as http:
                response = http.get(BASE + PATH, params=params)
        except Refused as exc:
            raise FetchFailed(str(exc)) from None
        except httpx.HTTPError as exc:
            raise FetchFailed(f"the ECB could not be reached: {type(exc).__name__}") from None
        if response.status_code != 200:
            raise FetchFailed(f"the ECB answered with HTTP status {response.status_code}")
        body = response.content
        return Fetched(body, start, parse(body))


__all__ = ["HOST", "EcbRates", "OneHost", "Refused", "client", "parse"]
