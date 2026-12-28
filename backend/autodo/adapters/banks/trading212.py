"""Trading 212 through a read-only API key (sources/trading212, ST2-001 to ST2-004).

The person makes an API key and its secret in the Trading 212 app and pastes both; they are sent as
HTTP Basic to ``live.trading212.com`` and nowhere else. Only the three ``GET`` reads in
:data:`ALLOWED` go out: the account's summary, its transactions and its dividends. The client
refuses anything else before sending, so no order can be placed even with a key that allows it
(ST2-003).

Amounts are JSON numbers, read as :class:`~decimal.Decimal`, never floats, and rounded to the
currency's own decimals (P10). The API is in beta; what its documentation leaves open is handled
as the comments below say.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from typing import Any, cast
from urllib.parse import parse_qsl

import httpx2 as httpx

from autodo.adapters.banks.guard import Allowed, NotAllowed
from autodo.adapters.net.onehost import Refused
from autodo.core.ledger.money import MoneyRejected, exponent
from autodo.ports.banks import BankAccount, BankError, BankRefused, BankUnreachable, Fetched
from autodo.ports.statements import (
    DEPOSIT,
    DIVIDEND,
    INTEREST,
    INVESTMENTS,
    WITHDRAWAL,
    Balance,
    Entry,
)

NAME = "trading212"
VERSION = "trading212-1"
HOST = "live.trading212.com"
BASE = f"https://{HOST}"
SUMMARY = "/api/v0/equity/account/summary"
TRANSACTIONS = "/api/v0/equity/history/transactions"
DIVIDENDS = "/api/v0/equity/history/dividends"
ALLOWED: tuple[tuple[str, str], ...] = tuple(
    ("GET", path.replace(".", r"\.")) for path in (SUMMARY, TRANSACTIONS, DIVIDENDS)
)
PERMISSIONS = {SUMMARY: "account", TRANSACTIONS: "transactions", DIVIDENDS: "dividends"}
"""The permission of the key each read needs."""

TITLE = "Trading 212"
TIMEOUT_S = 30.0
PAGE = 50
MAX_PAGES = 2000
MAX_WAIT_S = 600.0
"""The longest one fetch waits for rate limits, all waits together."""
OVERLAP = timedelta(days=7)
"""How much further back a later fetch reads; the ledger keeps each entry once."""

FEE = "FEE"
TRANSFER = "TRANSFER"
KINDS: dict[str, tuple[str, str]] = {
    "DEPOSIT": (DEPOSIT, "Deposit"),
    "WITHDRAW": (WITHDRAWAL, "Withdrawal"),
    "INTEREST_ON_FREE_CASH": (INTEREST, "Interest on cash"),
    "LENDING_INTEREST": (INTEREST, "Interest on lent shares"),
}


class PermissionMissing(BankRefused):
    """The key works but lacks a permission: one of :data:`PERMISSIONS`' values."""

    def __init__(self, permission: str) -> None:
        self.permission = permission
        super().__init__(f"the Trading 212 key may not see: {permission}")


def _obj(value: object) -> dict[str, Any]:
    return cast("dict[str, Any]", value) if isinstance(value, dict) else {}


def _list(value: object) -> list[Any]:
    return cast("list[Any]", value) if isinstance(value, list) else []


def _amount(value: object) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, int | Decimal):
        raise BankError("Trading 212 gave something that is not an amount")
    return Decimal(value)


def _minor(value: Decimal, currency: str) -> int:
    try:
        scaled = value.scaleb(exponent(currency))
        return int(scaled.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))
    except (MoneyRejected, InvalidOperation) as exc:
        raise BankError(f"Trading 212 gave something that is not an amount: {exc}") from None


def _day(value: object) -> date:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        raise BankError("Trading 212 gave a transaction without a date") from None


def _currency(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise BankError("Trading 212 gave an amount without a currency")
    return value.upper()


class Trading212:
    """One Trading 212 account, for one key and its secret. ``inner`` stands in for the network and
    ``wait`` for the clock in tests."""

    name = NAME
    version = VERSION
    host = HOST

    def __init__(
        self,
        key: str,
        secret: str,
        inner: httpx.BaseTransport | None = None,
        today: date | None = None,
        wait: Callable[[float], None] = time.sleep,
    ) -> None:
        self._auth = httpx.BasicAuth(key, secret)
        self._inner = inner
        self._today = today
        self._wait = wait
        self._waited = 0.0

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=BASE,
            transport=Allowed(HOST, ALLOWED, self._inner),
            follow_redirects=False,
            timeout=TIMEOUT_S,
            trust_env=False,
            auth=self._auth,
            headers={"Accept": "application/json"},
        )

    def _pause(self, response: httpx.Response) -> None:
        """Wait until Trading 212 lets us go on: ``x-ratelimit-reset`` is a Unix time, and
        ``x-ratelimit-period`` the length of the period in seconds (ST2-004)."""
        headers = response.headers
        try:
            seconds = float(headers["x-ratelimit-reset"]) - time.time()
        except (KeyError, ValueError):
            try:
                seconds = float(headers["x-ratelimit-period"])
            except (KeyError, ValueError):
                seconds = 60.0
        seconds = max(seconds, 0.0) + 1.0
        self._waited += seconds
        if not self._waited <= MAX_WAIT_S:
            raise BankUnreachable("Trading 212 asks to wait too long; the next fetch tries again")
        self._wait(seconds)

    def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        while True:
            try:
                with self._client() as http:
                    response = http.get(path, params=params)
            except (NotAllowed, Refused):
                raise
            except httpx.TimeoutException:
                raise BankUnreachable("Trading 212 did not answer in time") from None
            except httpx.HTTPError as exc:
                raise BankUnreachable(
                    f"Trading 212 could not be reached: {type(exc).__name__}"
                ) from None
            if response.status_code != 429:
                break
            self._pause(response)
        if response.status_code == 401:
            raise BankRefused("Trading 212 refused the key; make a new read-only key")
        if response.status_code == 403:
            raise PermissionMissing(PERMISSIONS[path])
        if response.status_code == 408 or response.status_code >= 500:
            raise BankUnreachable(f"Trading 212 answered with HTTP status {response.status_code}")
        if response.status_code >= 300:
            raise BankError(f"Trading 212 answered with HTTP status {response.status_code}")
        try:
            return _obj(json.loads(response.content, parse_float=Decimal))
        except ValueError:
            raise BankError("Trading 212's answer is not JSON") from None

    def accounts(self) -> list[BankAccount]:
        """The key's one account; also proves the key works and has every permission (ST2-001)."""
        summary = self._get(SUMMARY)
        for history in (TRANSACTIONS, DIVIDENDS):
            self._get(history, {"limit": "1"})
        number = summary.get("id")
        if number is None:
            raise BankError("Trading 212 gave an account without a number")
        return [
            BankAccount(
                uid=str(number),
                iban="",
                currency=_currency(summary.get("currency")),
                name=TITLE,
                reference=str(number),
                number=str(number),
                kind=INVESTMENTS,
            )
        ]

    def fetch(self, account: BankAccount, since: date | None) -> Fetched:
        """The account's value now, and its deposits, withdrawals, dividends and interest: all of
        them, or since ``since`` (ST2-002)."""
        self._waited = 0.0
        summary = self._get(SUMMARY)
        if str(summary.get("id")) != account.uid:
            raise BankRefused("the key belongs to another Trading 212 account")
        currency = _currency(summary.get("currency"))
        today = self._today or datetime.now(UTC).date()
        moves = self._history(TRANSACTIONS, "dateTime", since)
        payouts = self._history(DIVIDENDS, "paidOn", since)
        entries = [e for e in (*map(_move, moves), *map(_payout, payouts)) if e is not None]
        entries.sort(key=lambda e: (e.booked, e.ref or ""))
        raw = {"summary": summary, "transactions": moves, "dividends": payouts}
        return Fetched(
            balance=Balance(_minor(_value(summary), currency), currency, today),
            entries=tuple(replace(e, position=i) for i, e in enumerate(entries, 1)),
            raw=json.dumps(raw, default=str, sort_keys=True).encode(),
        )

    def _history(self, path: str, dated: str, since: date | None) -> list[dict[str, Any]]:
        """Every row of a history, page by page. The order is not documented, so reading stops
        early only on a page that runs back in time and ends before ``since``."""
        oldest = None if since is None else since - OVERLAP
        rows: list[dict[str, Any]] = []
        params = {"limit": str(PAGE)}
        for _ in range(MAX_PAGES):
            answer = self._get(path, params)
            page = [_obj(item) for item in _list(answer.get("items"))]
            before = rows[-PAGE:]  # a new row can push one we had onto the next page
            rows.extend([row for row in page if row not in before])
            following = answer.get("nextPagePath")
            if not following or not page:
                break
            days = [_day(row.get(dated)) for row in page]
            back = days[-1] < days[0] and days == sorted(days, reverse=True)
            if oldest is not None and back and days[-1] < oldest:
                break
            # Only the next page's query is used, always on the declared path.
            asked = dict(parse_qsl(str(following).rpartition("?")[2]))
            if not asked or asked == params:
                raise BankError("Trading 212 gave a next page that leads nowhere")
            params = asked
        else:
            raise BankError("Trading 212 kept sending more pages")
        if oldest is None:
            return rows
        return [row for row in rows if _day(row.get(dated)) >= oldest]


def _value(summary: dict[str, Any]) -> Decimal:
    """Investments plus all cash. ``totalValue`` is left alone: the documentation describes it both
    as the value of the investments and as the total account value."""
    cash = _obj(summary.get("cash"))
    parts = [_obj(summary.get("investments")).get("currentValue")]
    parts += [cash.get(k) for k in ("availableToTrade", "inPies", "reservedForOrders")]
    if parts[0] is None or parts[1] is None:
        raise BankError("Trading 212 gave no value for the account")
    return sum((_amount(p) for p in parts if p is not None), Decimal(0))


def _entry(
    row: dict[str, Any], day: date, minor: int, currency: str, type_: str, who: str, text: str
) -> Entry | None:
    if minor == 0:  # less than half a cent
        return None
    reference = row.get("reference")
    kind = str(row.get("type"))
    return Entry(
        position=0,
        booked=day,
        value=None,
        amount_minor=minor,
        currency=currency,
        counterparty=who,
        counterparty_iban=None,
        description=text,
        ref=f"{type_}:{kind}:{reference}" if reference else None,
        type=type_,
    )


def _move(row: dict[str, Any]) -> Entry | None:
    """A row of the transactions. A fee is no entry, since it is already in the value; a kind
    autodo doesn't know refuses the fetch, so that no money is missed (ST2-004)."""
    kind = row.get("type")
    if kind == FEE:
        return None
    currency = _currency(row.get("currency"))
    minor = _minor(_amount(row.get("amount")), currency)
    if kind == TRANSFER:
        type_, text = (WITHDRAWAL if minor < 0 else DEPOSIT), "Transfer"
    elif isinstance(kind, str) and kind in KINDS:
        type_, text = KINDS[kind]
        # Whether a withdrawal is given as a negative amount is not documented; its type says it.
        if type_ == DEPOSIT:
            minor = abs(minor)
        elif type_ == WITHDRAWAL:
            minor = -abs(minor)
    else:
        raise BankError(f"Trading 212 gave a kind of transaction autodo does not know: {kind}")
    return _entry(row, _day(row.get("dateTime")), minor, currency, type_, TITLE, text)


def _payout(row: dict[str, Any]) -> Entry | None:
    """A row of the dividends, a correction too."""
    instrument = _obj(row.get("instrument"))
    who = instrument.get("name") or row.get("ticker") or TITLE
    currency = _currency(row.get("currency"))
    minor = _minor(_amount(row.get("amount")), currency)
    return _entry(row, _day(row.get("paidOn")), minor, currency, DIVIDEND, str(who), "Dividend")
