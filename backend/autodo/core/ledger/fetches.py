"""A bank fetch as statements (LED-027, LED-029).

A fetch of a bank connection is kept as one JSON document: per account the booked entries and the
booked balance the bank reported, and the bank's own answers as they came (P4). It is imported
through the same tool as a statement file, so idempotency, the batch, the trace and undo are the
ledger's own. Each account becomes one :class:`Statement` whose opening balance is the closing
balance less its entries; whether it adds up to the fetches before it is worked out afterwards
(:mod:`autodo.core.ledger.interest`).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, cast

from autodo.core.ledger.entries import LedgerRejected
from autodo.ports.banks import BankAccount, BankConnection
from autodo.ports.statements import EVERYDAY, Balance, Entry, Statement

KIND = "autodo-bank-fetch"
SOURCE_PREFIX = "bank:"
"""Import batches of fetches name their source ``bank:<adapter>``, files their format."""


FETCHED = ", fetched "
"""Between the bank's name and the moment in a fetch's label."""


@dataclass(frozen=True, slots=True)
class Fetch:
    connection_id: int
    connection: str
    adapter: str
    version: str
    fetched_at: datetime
    statements: tuple[Statement, ...]

    @property
    def label(self) -> str:
        """How the fetch is named in traces and the import result (LED-027.b)."""
        return f"{self.connection}{FETCHED}{self.fetched_at.strftime('%Y-%m-%d %H:%M')}"


def bank_of(label: str) -> str:
    """The bank a fetch's label names."""
    return label.rpartition(FETCHED)[0] or label


def _entry(e: Entry) -> dict[str, Any]:
    return {
        "position": e.position,
        "booked": e.booked.isoformat(),
        "value": e.value.isoformat() if e.value else None,
        "amount_minor": e.amount_minor,
        "currency": e.currency,
        "counterparty": e.counterparty,
        "counterparty_iban": e.counterparty_iban,
        "description": e.description,
        "ref": e.ref,
        "type": e.type,
    }


def document(
    connection_id: int,
    connection: str,
    adapter: str,
    version: str,
    fetched_at: datetime,
    accounts: Sequence[tuple[BankAccount, date | None, Balance, Sequence[Entry], bytes]],
) -> bytes:
    """The fetch document: per account ``(account, since, balance, entries, raw)``."""
    listed: list[dict[str, Any]] = []
    for account, since, balance, entries, raw in accounts:
        listed.append(
            {
                "iban": account.iban,
                "reference": account.reference,
                "number": account.number,
                "name": account.name,
                "account_kind": account.kind,
                "currency": account.currency,
                "since": None if since is None else since.isoformat(),
                "closing": {"amount_minor": balance.amount_minor, "on": balance.on.isoformat()},
                "entries": [_entry(e) for e in entries],
                "bank_answer": json.loads(raw),
            }
        )
    body = {
        "kind": KIND,
        "connection_id": connection_id,
        "connection": connection,
        "adapter": adapter,
        "version": version,
        "fetched_at": fetched_at.isoformat(),
        "accounts": listed,
    }
    return json.dumps(body, indent=1, sort_keys=True).encode()


def _day(value: object) -> date | None:
    return date.fromisoformat(value) if isinstance(value, str) else None


def read(data: bytes) -> Fetch:
    """The statements of a fetch document; anything else is refused."""
    try:
        body = json.loads(data)
    except ValueError:
        raise LedgerRejected("the fetch is not a fetch document") from None
    if not isinstance(body, dict) or cast("dict[str, Any]", body).get("kind") != KIND:
        raise LedgerRejected("the fetch is not a fetch document")
    b = cast("dict[str, Any]", body)
    fetched_at = datetime.fromisoformat(str(b["fetched_at"]))
    statements: list[Statement] = []
    for a in cast("list[dict[str, Any]]", b.get("accounts") or []):
        closing = cast("dict[str, Any]", a["closing"])
        on = date.fromisoformat(str(closing["on"]))
        currency = str(a["currency"])
        entries = tuple(
            Entry(
                int(e["position"]),
                date.fromisoformat(str(e["booked"])),
                _day(e.get("value")),
                int(e["amount_minor"]),
                str(e["currency"]),
                e.get("counterparty"),
                e.get("counterparty_iban"),
                str(e.get("description") or ""),
                e.get("ref"),
                e.get("type"),
            )
            for e in cast("list[dict[str, Any]]", a.get("entries") or [])
        )
        total = sum(e.amount_minor for e in entries)
        closing_minor = int(closing["amount_minor"])
        statements.append(
            Statement(
                iban=str(a["iban"]),
                currency=currency,
                statement_id=f"fetch {fetched_at.isoformat()}",
                start=_day(a.get("since")),
                end=on,
                opening=Balance(closing_minor - total, currency, _day(a.get("since")) or on),
                closing=Balance(closing_minor, currency, on),
                entries=entries,
                reference=str(a.get("reference") or ""),
                number=str(a.get("number") or ""),
                name=str(a.get("name") or ""),
                kind=str(a.get("account_kind") or EVERYDAY),
            )
        )
    return Fetch(
        int(b["connection_id"]),
        str(b["connection"]),
        str(b["adapter"]),
        str(b["version"]),
        fetched_at,
        tuple(statements),
    )


class FetchCurrency(LedgerRejected):
    """A fetch that holds an entry in another currency than the account's (LED-035.b)."""

    def __init__(self, account: str, currency: str) -> None:
        self.account = account
        self.currency = currency
        super().__init__(
            f"the fetch of {account} holds a payment in {currency}, which is not its currency"
        )


def start_after(balance: Balance, entries: Sequence[Entry]) -> int:
    """The balance everything after a fetch is counted from: ``balance`` less the entries booked on
    or after its day, since the next fetch asks for that day again."""
    return balance.amount_minor - sum(e.amount_minor for e in entries if e.booked >= balance.on)


def check_currency(account: str, balance: Balance, entries: Sequence[Entry]) -> None:
    """An investment account's fetch is in one currency (LED-035.b)."""
    for e in entries:
        if e.currency != balance.currency:
            raise FetchCurrency(account, e.currency)


def links_by_account(
    connections: Sequence[BankConnection],
) -> dict[tuple[str, str], BankConnection]:
    """Which connection reads each account, by what tells it apart and its currency (LED-030)."""
    found: dict[tuple[str, str], BankConnection] = {}
    for c in connections:
        for link in c.links:
            if link.scope_id is not None:
                found[(link.key, link.currency)] = c
    return found
