"""Revolut Business through a read-only API key (sources/revolut-business, SRB-001 to SRB-003).

The person makes an API key with read permissions in Revolut Business and pastes it; it is sent as
``Authorization: Bearer`` to ``b2b.revolut.com`` and nowhere else. Only the ``GET`` reads in
:data:`ALLOWED` go out; the client refuses anything else before sending (SRB-003). Revolut gives
amounts as JSON numbers, so they are read as :class:`~decimal.Decimal`, never floats (P10).
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any, cast

import httpx2 as httpx

from autodo.adapters.banks.guard import Allowed, NotAllowed
from autodo.adapters.net.onehost import Refused
from autodo.core.ledger.money import MoneyRejected, to_minor
from autodo.ports.banks import BankAccount, BankError, BankRefused, BankUnreachable, Fetched
from autodo.ports.statements import Balance, Entry

NAME = "revolut-business"
VERSION = "revolut-business-1"
HOST = "b2b.revolut.com"
BASE = f"https://{HOST}/api/1.0"
TIMEOUT_S = 30.0
PAGE = 1000
MAX_PAGES = 200
ALLOWED: tuple[tuple[str, str], ...] = (
    ("GET", r"/api/1\.0/accounts"),
    ("GET", r"/api/1\.0/accounts/[A-Za-z0-9-]+/bank-details"),
    ("GET", r"/api/1\.0/transactions"),
)


def _obj(value: object) -> dict[str, Any]:
    return cast("dict[str, Any]", value) if isinstance(value, dict) else {}


def _list(value: object) -> list[Any]:
    return cast("list[Any]", value) if isinstance(value, list) else []


def _text(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def _minor(value: object, currency: str) -> int:
    text = format(value, "f") if isinstance(value, Decimal) else str(value)
    negative = text.startswith("-")
    try:
        minor = to_minor(text.lstrip("-+"), currency)
    except MoneyRejected as exc:
        raise BankError(f"Revolut gave something that is not an amount: {exc}") from None
    return -minor if negative else minor


def _day(value: object) -> date | None:
    text = _text(value)
    try:
        return date.fromisoformat(text[:10]) if text else None
    except ValueError:
        return None


class RevolutBusiness:
    """Revolut Business for one API key. ``inner`` stands in for the network in tests."""

    name = NAME
    version = VERSION
    host = HOST

    def __init__(
        self, key: str, inner: httpx.BaseTransport | None = None, today: date | None = None
    ) -> None:
        self._key = key
        self._inner = inner
        self._today = today

    def _get(self, path: str, params: dict[str, str] | None = None) -> object:
        try:
            with httpx.Client(
                base_url=BASE,
                transport=Allowed(HOST, ALLOWED, self._inner),
                follow_redirects=False,
                timeout=TIMEOUT_S,
                trust_env=False,
                headers={"Authorization": f"Bearer {self._key}", "Accept": "application/json"},
            ) as http:
                response = http.get(path, params=params)
        except (NotAllowed, Refused):
            raise
        except httpx.TimeoutException:
            raise BankUnreachable("Revolut did not answer in time") from None
        except httpx.HTTPError as exc:
            raise BankUnreachable(f"Revolut could not be reached: {type(exc).__name__}") from None
        if response.status_code in (401, 403):
            raise BankRefused("Revolut refused the key; make a new read-only key")
        if response.status_code >= 400:
            raise BankError(f"Revolut answered with HTTP status {response.status_code}")
        try:
            return json.loads(response.content, parse_float=Decimal)
        except ValueError:
            raise BankError("Revolut's answer is not JSON") from None

    def accounts(self) -> list[BankAccount]:
        """The active accounts that have an IBAN; also proves the key works (SRB-001)."""
        found: list[BankAccount] = []
        for raw in _list(self._get("/accounts")):
            a = _obj(raw)
            uid, currency = _text(a.get("id")), _text(a.get("currency"))
            if uid is None or currency is None or a.get("state", "active") != "active":
                continue
            ibans = [
                _text(_obj(d).get("iban"))
                for d in _list(self._get(f"/accounts/{uid}/bank-details"))
            ]
            iban = next((i for i in ibans if i), None)
            if iban is None:
                continue
            found.append(
                BankAccount(
                    uid=uid,
                    iban=iban.replace(" ", "").upper(),
                    currency=currency.upper(),
                    name=_text(a.get("name")) or currency.upper(),
                    business=True,
                )
            )
        return found

    def fetch(self, account: BankAccount, since: date | None) -> Fetched:
        """The account's balance now and its completed transactions since ``since`` (SRB-002)."""
        today = self._today or datetime.now(UTC).date()
        listed = [
            _obj(a) for a in _list(self._get("/accounts")) if _obj(a).get("id") == account.uid
        ]
        if not listed:
            raise BankRefused("Revolut no longer lists the account; connect it again")
        balance = Balance(
            _minor(listed[0].get("balance", "0"), account.currency), account.currency, today
        )
        start = datetime.combine(since or date(2015, 1, 1), time.min, UTC).isoformat()
        end = datetime.combine(today + timedelta(days=1), time.min, UTC).isoformat()
        pages: list[object] = []
        transactions: list[dict[str, Any]] = []
        for _ in range(MAX_PAGES):
            params = {"account": account.uid, "from": start, "to": end, "count": str(PAGE)}
            page = _list(self._get("/transactions", params))
            pages.append(page)
            transactions.extend(_obj(t) for t in page)
            if len(page) < PAGE:
                break
            oldest = min((str(_obj(t).get("created_at", "")) for t in page), default="")
            if not oldest or oldest >= end:
                break
            end = oldest
        else:
            raise BankError("Revolut kept sending more pages of transactions")
        entries: list[Entry] = []
        seen: set[str] = set()
        for t in transactions:
            tid = _text(t.get("id"))
            if t.get("state") != "completed" or tid is None or tid in seen:
                continue
            seen.add(tid)
            for leg in (_obj(x) for x in _list(t.get("legs"))):
                if leg.get("account_id") != account.uid:
                    continue
                booked = _day(t.get("completed_at")) or _day(t.get("created_at"))
                if booked is None:
                    raise BankError("Revolut gave a completed transaction without a date")
                currency = str(leg.get("currency", account.currency)).upper()
                merchant = _text(_obj(t.get("merchant")).get("name"))
                description = " ".join(
                    x for x in (_text(leg.get("description")), _text(t.get("reference"))) if x
                )
                entries.append(
                    Entry(
                        position=0,
                        booked=booked,
                        value=None,
                        amount_minor=_minor(leg.get("amount", "0"), currency),
                        currency=currency,
                        counterparty=merchant,
                        counterparty_iban=None,
                        description=description,
                        ref=f"{tid}:{_text(leg.get('leg_id')) or ''}".rstrip(":"),
                    )
                )
        entries.sort(key=lambda e: (e.booked, e.ref or ""))
        numbered = tuple(replace(e, position=i) for i, e in enumerate(entries, 1))
        raw = json.dumps({"accounts": listed, "transactions": pages}, default=str, sort_keys=True)
        return Fetched(balance=balance, entries=numbered, raw=raw.encode())
