"""Banks through Enable Banking (sources/enable-banking, SEB-001 to SEB-004).

The person registers their own Enable Banking application with a public key autodo made; the private
key stays in the vault. Every request is a JWT signed with it (RS256, ``kid`` = the application id).
Only the reads in :data:`ALLOWED` reach ``api.enablebanking.com``; the client refuses anything else
before sending (SEB-004). Amounts are read as text and turned into minor units, never floats (P10).
"""

from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass, replace
from datetime import date, datetime
from typing import Any, cast

import httpx2 as httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from autodo.adapters.banks.guard import Allowed, NotAllowed
from autodo.adapters.net.onehost import Refused
from autodo.core.ledger.money import MoneyRejected, to_minor
from autodo.ports.banks import BankAccount, BankError, BankRefused, BankUnreachable, Fetched
from autodo.ports.statements import EVERYDAY, SAVINGS, Balance, Entry

NAME = "enable-banking"
VERSION = "enable-banking-1"
HOST = "api.enablebanking.com"
BASE = f"https://{HOST}"
TIMEOUT_S = 30.0
ALLOWED: tuple[tuple[str, str], ...] = (
    ("GET", r"/aspsps"),
    ("POST", r"/auth"),
    ("POST", r"/sessions"),
    ("GET", r"/sessions/[A-Za-z0-9-]+"),
    ("DELETE", r"/sessions/[A-Za-z0-9-]+"),
    ("GET", r"/accounts/[A-Za-z0-9-]+/(details|balances|transactions)"),
)
_BOOKED_FIRST = ("CLBD", "ITBD", "XPCD", "OPBD", "CLAV", "ITAV")
MAX_PAGES = 200
INTEREST_IN_BALANCE = frozenset({"Wise"})
"""Banks that can add interest to the balance without a transaction (SEB-011), by the name Enable
Banking gives them."""


def make_key_pair() -> tuple[str, str]:
    """A new RSA key pair as ``(private PEM, public PEM)`` (SEB-001)."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    public = (
        key.public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode()
    )
    return private, public


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def signed_token(app_id: str, private_pem: str, now: float | None = None) -> str:
    """The JWT Enable Banking expects: RS256, ``kid`` = application id, valid one hour."""
    issued = int(now if now is not None else time.time())
    header = {"typ": "JWT", "alg": "RS256", "kid": app_id}
    body = {"iss": "enablebanking.com", "aud": HOST, "iat": issued, "exp": issued + 3600}
    signing = f"{_b64(json.dumps(header).encode())}.{_b64(json.dumps(body).encode())}"
    key = serialization.load_pem_private_key(private_pem.encode(), password=None)
    if not isinstance(key, rsa.RSAPrivateKey):
        raise BankError("the Enable Banking key is not an RSA key")
    signature = key.sign(signing.encode(), padding.PKCS1v15(), hashes.SHA256())
    return f"{signing}.{_b64(signature)}"


@dataclass(frozen=True, slots=True)
class Bank:
    name: str
    country: str


@dataclass(frozen=True, slots=True)
class Session:
    id: str
    bank: Bank
    valid_until: datetime
    accounts: tuple[BankAccount, ...]


def _obj(value: object) -> dict[str, Any]:
    return cast("dict[str, Any]", value) if isinstance(value, dict) else {}


def _list(value: object) -> list[Any]:
    return cast("list[Any]", value) if isinstance(value, list) else []


def _text(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def _day(value: object) -> date | None:
    text = _text(value)
    try:
        return date.fromisoformat(text[:10]) if text else None
    except ValueError:
        return None


def _moment(value: object) -> datetime:
    text = _text(value)
    if text is None:
        raise BankError("Enable Banking gave no end date for the permission")
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise BankError(f"Enable Banking gave “{text}” as the permission's end") from None


def account_of(raw: object) -> BankAccount | None:
    """An account from a ``POST /sessions`` answer. One without an IBAN is known by its
    ``identification_hash``, which stays the same between sessions while ``uid`` does not
    (SEB-009); one with neither can't be told apart later, so it is skipped."""
    a = _obj(raw)
    uid = _text(a.get("uid"))
    ids = _obj(a.get("account_id"))
    iban = (_text(ids.get("iban")) or "").replace(" ", "").upper()
    reference = "" if iban else _text(a.get("identification_hash")) or ""
    currency = _text(a.get("currency"))
    if uid is None or currency is None or not (iban or reference):
        return None
    name = _text(a.get("details")) or _text(a.get("product")) or _text(a.get("name")) or ""
    return BankAccount(
        uid=uid,
        iban=iban,
        currency=currency.upper(),
        name=name,
        business=a.get("usage") == "ORGA",
        reference=reference,
        number="" if iban else _text(_obj(ids.get("other")).get("identification")) or "",
        kind=SAVINGS if a.get("cash_account_type") == "SVGS" else EVERYDAY,
    )


def balance_of(answer: object, today: date) -> Balance:
    """The booked balance from ``GET /accounts/<uid>/balances``, booked kinds first."""
    balances = [_obj(b) for b in _list(_obj(answer).get("balances"))]
    if not balances:
        raise BankError("the bank gave no balance for the account")
    rank = {kind: i for i, kind in enumerate(_BOOKED_FIRST)}
    best = min(balances, key=lambda b: rank.get(str(b.get("balance_type")), len(rank)))
    amount = _obj(best.get("balance_amount"))
    currency = str(amount.get("currency", "")).upper()
    try:
        minor = to_minor(str(amount.get("amount", "")), currency)
    except MoneyRejected as exc:
        raise BankError(f"the bank's balance is not an amount: {exc}") from None
    return Balance(minor, currency, _day(best.get("reference_date")) or today)


def entry_of(raw: object, position: int) -> Entry | None:
    """A booked transaction as an :class:`Entry`; a pending one is ``None`` (SEB-003)."""
    t = _obj(raw)
    if t.get("status", "BOOK") != "BOOK":
        return None
    amount = _obj(t.get("transaction_amount"))
    currency = str(amount.get("currency", "")).upper()
    text = str(amount.get("amount", "")).lstrip("+")
    negative = text.startswith("-")
    try:
        minor = abs(to_minor(text.lstrip("-"), currency))
    except MoneyRejected as exc:
        raise BankError(f"the bank gave a transaction that is not an amount: {exc}") from None
    debit = t.get("credit_debit_indicator") == "DBIT" or negative
    booked = (
        _day(t.get("booking_date")) or _day(t.get("value_date")) or _day(t.get("transaction_date"))
    )
    if booked is None:
        raise BankError("the bank gave a booked transaction without a date")
    other, other_account = (
        ("creditor", "creditor_account") if debit else ("debtor", "debtor_account")
    )
    iban = _text(_obj(t.get(other_account)).get("iban"))
    remittance = [str(r) for r in _list(t.get("remittance_information")) if r]
    return Entry(
        position=position,
        booked=booked,
        value=_day(t.get("value_date")),
        amount_minor=-minor if debit else minor,
        currency=currency,
        counterparty=_text(_obj(t.get(other)).get("name")),
        counterparty_iban=iban.replace(" ", "").upper() if iban else None,
        description=" ".join(remittance).strip(),
        ref=_text(t.get("entry_reference")) or _text(t.get("transaction_id")),
    )


class EnableBanking:
    """Enable Banking for one application. ``inner`` stands in for the network in tests."""

    name = NAME
    version = VERSION
    host = HOST

    def __init__(
        self,
        app_id: str,
        private_pem: str,
        inner: httpx.BaseTransport | None = None,
        today: date | None = None,
    ) -> None:
        self.app_id = app_id
        self._pem = private_pem
        self._inner = inner
        self._today = today

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=BASE,
            transport=Allowed(HOST, ALLOWED, self._inner),
            follow_redirects=False,
            timeout=TIMEOUT_S,
            trust_env=False,
            headers={
                "Authorization": f"Bearer {signed_token(self.app_id, self._pem)}",
                "Accept": "application/json",
            },
        )

    def _call(self, method: str, path: str, **kwargs: Any) -> object:
        try:
            with self._client() as http:
                response = http.request(method, path, **kwargs)
        except (NotAllowed, Refused):
            raise
        except httpx.TimeoutException:
            raise BankUnreachable("Enable Banking did not answer in time") from None
        except httpx.HTTPError as exc:
            raise BankUnreachable(
                f"Enable Banking could not be reached: {type(exc).__name__}"
            ) from None
        if response.status_code in (401, 403):
            raise BankRefused("the bank or Enable Banking refused the permission; renew it")
        if response.status_code == 422 and "EXPIRED" in response.text.upper():
            raise BankRefused("the permission at the bank has ended; renew it")
        if response.status_code >= 400:
            raise BankError(f"Enable Banking answered with HTTP status {response.status_code}")
        if method == "DELETE" or not response.content:
            return {}
        try:
            return json.loads(response.content)
        except ValueError:
            raise BankError("Enable Banking's answer is not JSON") from None

    def banks(self, country: str | None = None) -> list[Bank]:
        """The banks that give account information, in ``country`` or everywhere."""
        params = {"service": "AIS"} | ({"country": country} if country else {})
        answer = self._call("GET", "/aspsps", params=params)
        found = [
            Bank(str(_obj(a).get("name")), str(_obj(a).get("country", country or "")))
            for a in _list(_obj(answer).get("aspsps"))
            if _text(_obj(a).get("name"))
        ]
        return sorted(found, key=lambda b: b.name.casefold())

    def start(self, bank: Bank, valid_until: datetime, state: str, redirect_url: str) -> str:
        """Ask for account information only, until ``valid_until`` (SEB-002); the bank's
        sign-in address comes back."""
        body = {
            "access": {"valid_until": valid_until.isoformat()},
            "aspsp": {"name": bank.name, "country": bank.country},
            "state": state,
            "redirect_url": redirect_url,
            "psu_type": "personal",
        }
        url = _text(_obj(self._call("POST", "/auth", json=body)).get("url"))
        if url is None:
            raise BankError("Enable Banking gave no address to sign in at the bank")
        return url

    def open_session(self, code: str) -> Session:
        answer = _obj(self._call("POST", "/sessions", json={"code": code}))
        sid = _text(answer.get("session_id"))
        if sid is None:
            raise BankError("Enable Banking opened no session")
        aspsp = _obj(answer.get("aspsp"))
        accounts = tuple(a for a in map(account_of, _list(answer.get("accounts"))) if a)
        return Session(
            id=sid,
            bank=Bank(str(aspsp.get("name", "")), str(aspsp.get("country", ""))),
            valid_until=_moment(_obj(answer.get("access")).get("valid_until")),
            accounts=accounts,
        )

    def close_session(self, session_id: str) -> None:
        self._call("DELETE", f"/sessions/{session_id}")

    def fetch(self, account: BankAccount, since: date | None) -> Fetched:
        """The booked balance and booked transactions from ``since`` to the balance's date."""
        today = self._today or date.today()
        balances = self._call("GET", f"/accounts/{account.uid}/balances")
        balance = balance_of(balances, today)
        pages: list[object] = []
        raw_transactions: list[object] = []
        params = {"date_to": balance.on.isoformat()}
        if since is not None:
            params["date_from"] = since.isoformat()
        for _ in range(MAX_PAGES):
            page = _obj(self._call("GET", f"/accounts/{account.uid}/transactions", params=params))
            pages.append(page)
            raw_transactions.extend(_list(page.get("transactions")))
            key = _text(page.get("continuation_key"))
            if key is None:
                break
            params = {**params, "continuation_key": key}
        else:
            raise BankError("the bank kept sending more pages of transactions")
        booked = [e for e in (entry_of(t, 0) for t in raw_transactions) if e]
        booked.sort(key=lambda e: e.booked)
        entries = tuple(replace(e, position=i) for i, e in enumerate(booked, 1))
        raw = json.dumps({"balances": balances, "transactions": pages}, sort_keys=True).encode()
        return Fetched(balance=balance, entries=entries, raw=raw)
