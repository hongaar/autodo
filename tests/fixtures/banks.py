"""Stand-ins for Enable Banking, Revolut Business and Trading 212 (the sources of the same names).

Each is an ``httpx2`` transport that answers like the real API, records every request that reaches
it, and checks what a real one would refuse: a bad signature or key. Every IBAN is made at runtime
with the fictional bank code ``FAKE``; every name and amount is synthetic (constitution P2).
"""

from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from itertools import count
from typing import Any
from urllib.parse import urlencode

import httpx2
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from tests.fixtures.synthetic.camt import fake_iban

_ids = count(1)


def _pad(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


@dataclass
class Tx:
    amount: str
    """Signed decimal text, negative for money going out."""
    booked: str | None = "2026-12-10"
    status: str = "BOOK"
    counterparty: str | None = "Example Grocer"
    counterparty_iban: str | None = None
    text: str = "Groceries"
    ref: str | None = None


@dataclass
class Account:
    name: str
    iban: str = field(default_factory=fake_iban)
    currency: str = "EUR"
    usage: str = "PRIV"
    opening: str = "1000.00"
    """The balance before the first transaction the fake holds."""
    uid: str = field(default_factory=lambda: f"acc-{next(_ids)}")
    transactions: list[Tx] = field(default_factory=lambda: [])
    balance: str | None = None
    """A balance to report instead of the one the transactions add up to."""
    kind: str = "CACC"
    """Enable Banking's ``cash_account_type``."""
    hash: str = field(default_factory=lambda: f"hash-{next(_ids)}")
    """The identification that stays the same between sessions."""
    linked: bool = True
    """Whether it is linked to the application at Enable Banking, which leaves out the rest."""

    def booked_balance(self) -> str:
        if self.balance is not None:
            return self.balance
        total = Decimal(self.opening) + sum(
            (Decimal(t.amount) for t in self.transactions if t.status == "BOOK"), Decimal(0)
        )
        return f"{total:.2f}"


@dataclass
class FakeEnableBanking(httpx2.BaseTransport):
    """``api.enablebanking.com`` for tests. ``public_pem`` checks each request's signature."""

    today: date = date(2026, 12, 16)
    banks: dict[str, list[str]] = field(
        default_factory=lambda: {"NL": ["Fakebank", "Testbank", "Wise"]}
    )
    accounts: dict[str, list[Account]] = field(default_factory=lambda: {})
    public_pem: str | None = None
    app_id: str | None = None
    page_size: int = 50
    valid_until: str = "2027-06-14T00:00:00+00:00"
    requests: list[httpx2.Request] = field(default_factory=lambda: [])
    auths: list[dict[str, Any]] = field(default_factory=lambda: [])
    sessions: dict[str, str] = field(default_factory=lambda: {})
    closed: list[str] = field(default_factory=lambda: [])
    _codes: dict[str, str] = field(default_factory=lambda: {})
    down: bool = False
    new_ids: bool = False
    """Whether every sign-in gives the accounts new ids, as the real one does."""

    def with_bank(self, name: str, *accounts: Account) -> FakeEnableBanking:
        self.accounts[name] = list(accounts)
        return self

    def sign_in(self, auth_url: str) -> str:
        """The person signs in at the bank: the address the browser lands on comes back."""
        query = httpx2.URL(auth_url).params
        state, back = query["state"], query["back"]
        code = f"code-{next(_ids)}"
        self._codes[code] = query["bank"]
        return f"{back}?{urlencode({'state': state, 'code': code})}"

    def _check_signature(self, request: httpx2.Request) -> bool:
        if self.public_pem is None:
            return True
        token = request.headers.get("authorization", "").removeprefix("Bearer ")
        try:
            head, body, sig = token.split(".")
            header = json.loads(_pad(head))
            claims = json.loads(_pad(body))
            key = serialization.load_pem_public_key(self.public_pem.encode())
            assert isinstance(key, rsa.RSAPublicKey)
            key.verify(_pad(sig), f"{head}.{body}".encode(), padding.PKCS1v15(), hashes.SHA256())
        except (ValueError, InvalidSignature, AssertionError):
            return False
        return header.get("kid") == self.app_id and claims.get("aud") == "api.enablebanking.com"

    def _account(self, uid: str) -> Account | None:
        for accounts in self.accounts.values():
            for a in accounts:
                if a.uid == uid:
                    return a
        return None

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if self.down:
            raise httpx2.ConnectError("down", request=request)
        if not self._check_signature(request):
            return httpx2.Response(401, json={"message": "bad signature"})
        path, method = request.url.path, request.method
        if method == "GET" and path == "/aspsps":
            wanted = request.url.params.get("country")
            listed = [
                {"name": n, "country": c}
                for c, names in self.banks.items()
                if wanted in (None, c)
                for n in names
            ]
            return httpx2.Response(200, json={"aspsps": listed})
        if method == "POST" and path == "/auth":
            body = json.loads(request.content)
            self.auths.append(body)
            bank = body["aspsp"]["name"]
            query = urlencode({"state": body["state"], "back": body["redirect_url"], "bank": bank})
            return httpx2.Response(200, json={"url": f"https://bank.example.net/sign-in?{query}"})
        if method == "POST" and path == "/sessions":
            code = json.loads(request.content).get("code")
            bank = self._codes.pop(code, None)
            if bank is None:
                return httpx2.Response(422, json={"message": "WRONG_AUTHORIZATION_CODE"})
            if self.new_ids:
                for a in self.accounts.get(bank, []):
                    a.uid = f"acc-{next(_ids)}"
            sid = f"00000000-0000-4000-8000-{next(_ids):012d}"
            self.sessions[sid] = bank
            accounts = [
                {
                    "uid": a.uid,
                    "account_id": {"iban": a.iban}
                    if a.iban
                    else {"other": {"identification": f"FAKE{a.hash[-4:]:0>8}"}},
                    "identification_hash": a.hash,
                    "cash_account_type": a.kind,
                    "currency": a.currency,
                    "name": a.name,
                    "usage": a.usage,
                }
                for a in self.accounts.get(bank, [])
                if a.linked
            ]
            return httpx2.Response(
                200,
                json={
                    "session_id": sid,
                    "accounts": accounts,
                    "aspsp": {"name": bank, "country": "NL"},
                    "access": {"valid_until": self.valid_until},
                },
            )
        if path.startswith("/sessions/"):
            sid = path.rsplit("/", 1)[1]
            if method == "DELETE":
                self.closed.append(sid)
                self.sessions.pop(sid, None)
                return httpx2.Response(200, json={"message": "OK"})
            return httpx2.Response(200, json={"status": "AUTHORIZED"})
        if path.startswith("/accounts/"):
            _, _, uid, what = path.split("/")
            account = self._account(uid)
            if account is None:
                return httpx2.Response(404, json={"message": "no such account"})
            if what == "balances":
                return httpx2.Response(
                    200,
                    json={
                        "balances": [
                            {
                                "name": "Booked",
                                "balance_amount": {
                                    "currency": account.currency,
                                    "amount": account.booked_balance(),
                                },
                                "balance_type": "CLBD",
                                "reference_date": self.today.isoformat(),
                            }
                        ]
                    },
                )
            if what == "transactions":
                return self._transactions(request, account)
        return httpx2.Response(404, json={"message": "not here"})

    def _transactions(self, request: httpx2.Request, account: Account) -> httpx2.Response:
        params = request.url.params
        start = params.get("date_from", "0000")
        end = params.get("date_to", "9999")
        listed = [
            (i, t)
            for i, t in enumerate(account.transactions)
            if t.booked is None or t.status != "BOOK" or start <= t.booked <= end
        ]
        offset = int(params.get("continuation_key", "0") or 0)
        page = listed[offset : offset + self.page_size]
        more = offset + self.page_size < len(listed)
        out: list[dict[str, Any]] = []
        for i, t in page:
            debit = t.amount.startswith("-")
            other = {"name": t.counterparty} if t.counterparty else None
            other_account = {"iban": t.counterparty_iban} if t.counterparty_iban else None
            out.append(
                {
                    "entry_reference": t.ref,
                    "transaction_id": f"{account.uid}-tx-{i}"
                    if t.ref is None and t.status == "BOOK"
                    else None,
                    "transaction_amount": {
                        "currency": account.currency,
                        "amount": t.amount.lstrip("-"),
                    },
                    "credit_debit_indicator": "DBIT" if debit else "CRDT",
                    "status": t.status,
                    "booking_date": t.booked if t.status == "BOOK" else None,
                    "transaction_date": t.booked,
                    "creditor": other if debit else None,
                    "creditor_account": other_account if debit else None,
                    "debtor": None if debit else other,
                    "debtor_account": None if debit else other_account,
                    "remittance_information": [t.text],
                }
            )
        answer: dict[str, Any] = {"transactions": out}
        if more:
            answer["continuation_key"] = str(offset + self.page_size)
        return httpx2.Response(200, json=answer)


@dataclass
class FakeRevolut(httpx2.BaseTransport):
    """``b2b.revolut.com`` for tests: answers only to ``key``."""

    key: str = "fake-revolut-read-key-0001"
    accounts: list[Account] = field(default_factory=lambda: [])
    requests: list[httpx2.Request] = field(default_factory=lambda: [])

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if request.headers.get("authorization") != f"Bearer {self.key}":
            return httpx2.Response(401, json={"message": "The request should be authorized."})
        path = request.url.path.removeprefix("/api/1.0")
        if path == "/accounts":
            return httpx2.Response(
                200,
                content=json.dumps(
                    [
                        {
                            "id": a.uid,
                            "name": a.name,
                            "balance": "__" + a.booked_balance() + "__",
                            "currency": a.currency,
                            "state": "active",
                            "public": False,
                        }
                        for a in self.accounts
                    ]
                )
                .replace('"__', "")
                .replace('__"', "")
                .encode(),
            )
        if path.startswith("/accounts/") and path.endswith("/bank-details"):
            uid = path.split("/")[2]
            found = [a for a in self.accounts if a.uid == uid]
            return httpx2.Response(
                200, json=[{"iban": found[0].iban, "bic": "FAKENL2A"}] if found else []
            )
        if path == "/transactions":
            uid = request.url.params.get("account")
            out: list[dict[str, Any]] = []
            for a in self.accounts:
                if a.uid != uid:
                    continue
                for i, t in enumerate(a.transactions):
                    state = "completed" if t.status == "BOOK" else "pending"
                    out.append(
                        {
                            "id": f"{a.uid}-rt-{i}",
                            "type": "card_payment",
                            "state": state,
                            "created_at": f"{t.booked}T10:00:00.000000Z",
                            "completed_at": f"{t.booked}T11:00:00.000000Z"
                            if state == "completed"
                            else None,
                            "reference": t.text,
                            "merchant": {"name": t.counterparty} if t.counterparty else None,
                            "legs": [
                                {
                                    "leg_id": f"leg-{i}",
                                    "account_id": a.uid,
                                    "amount": "__" + t.amount + "__",
                                    "currency": a.currency,
                                    "description": t.counterparty or t.text,
                                }
                            ],
                        }
                    )
            out.reverse()  # Revolut lists the newest first
            body = json.dumps(out).replace('"__', "").replace('__"', "")
            return httpx2.Response(200, content=body.encode())
        return httpx2.Response(404, json={"message": "not here"})


@dataclass
class FakeTrading212(httpx2.BaseTransport):
    """``live.trading212.com`` for tests: one account, for ``key`` with ``secret``. ``moves`` and
    ``payouts`` are the rows of its two histories, oldest first; it lists the newest first."""

    key: str = "fake-t212-read-key-0001"
    secret: str = "fake-t212-secret-0001"  # noqa: S105 (synthetic)
    number: int = 90000468
    currency: str = "EUR"
    invested: str = "0"
    cash: dict[str, str] = field(default_factory=lambda: {"availableToTrade": "0"})
    moves: list[dict[str, Any]] = field(default_factory=lambda: [])
    payouts: list[dict[str, Any]] = field(default_factory=lambda: [])
    denied: set[str] = field(default_factory=lambda: set[str]())
    """Paths the key has no permission for."""
    limited: set[int] = field(default_factory=lambda: set[int]())
    """Which requests, counted from 1, are answered with ``429``."""
    requests: list[httpx2.Request] = field(default_factory=lambda: [])

    def move(self, kind: str, amount: str, day: str, currency: str | None = None) -> None:
        self.moves.append(
            {
                "type": kind,
                "amount": f"__{amount}__",
                "currency": currency or self.currency,
                "dateTime": f"{day}T10:00:00.000Z",
                "reference": f"move-{len(self.moves)}",
            }
        )

    def payout(self, amount: str, day: str, name: str = "Example Corp") -> None:
        self.payouts.append(
            {
                "type": "ORDINARY",
                "amount": f"__{amount}__",
                "currency": self.currency,
                "paidOn": f"{day}T10:00:00.000Z",
                "reference": f"payout-{len(self.payouts)}",
                "ticker": "EXMPL_US_EQ",
                "instrument": {"ticker": "EXMPL_US_EQ", "name": name},
            }
        )

    @staticmethod
    def _json(body: object) -> httpx2.Response:
        """Amounts as plain JSON numbers, digit for digit."""
        text = json.dumps(body).replace('"__', "").replace('__"', "")
        return httpx2.Response(200, content=text.encode())

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        basic = base64.b64encode(f"{self.key}:{self.secret}".encode()).decode()
        if request.headers.get("authorization") != f"Basic {basic}":
            return httpx2.Response(401)
        path = request.url.path.removeprefix("/api/v0/equity")
        if path in self.denied:
            return httpx2.Response(403)
        if len(self.requests) in self.limited:
            return httpx2.Response(429, headers={"x-ratelimit-reset": str(int(time.time()) + 20)})
        if path == "/account/summary":
            return self._json(
                {
                    "id": self.number,
                    "currency": self.currency,
                    "totalValue": f"__{self.invested}__",
                    "cash": {k: f"__{v}__" for k, v in self.cash.items()},
                    "investments": {"currentValue": f"__{self.invested}__"},
                }
            )
        rows = {"/history/transactions": self.moves, "/history/dividends": self.payouts}.get(path)
        if rows is None:
            return httpx2.Response(404)
        size = min(int(request.url.params.get("limit", "20")), 50)
        start = int(request.url.params.get("cursor", "0"))
        page = rows[::-1][start : start + size]
        more = start + size < len(rows)
        following = f"{request.url.path}?limit={size}&cursor={start + size}" if more else None
        return self._json({"items": page, "nextPagePath": following})
