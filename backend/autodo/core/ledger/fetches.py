"""A bank fetch as statements (LED-027, LED-029).

A fetch of a bank connection is kept as one JSON document: per account the booked entries and the
booked balance the bank reported, and the bank's own answers as they came (P4). It is imported
through the same tool as a statement file, so idempotency, the batch, the trace and undo are the
ledger's own. Each account becomes one :class:`Statement` whose opening balance is the closing
balance less its entries; whether the fetch adds up to the last one is checked before it is kept
(:func:`check_fetch`), since a fetch asks again for the day the last one ended on.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, cast

from autodo.core.ledger.entries import LedgerRejected
from autodo.core.ledger.money import to_text
from autodo.ports.statements import Balance, Entry, Statement

KIND = "autodo-bank-fetch"
SOURCE_PREFIX = "bank:"
"""Import batches of fetches name their source ``bank:<adapter>``, files their format."""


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
        return f"{self.connection}, fetched {self.fetched_at.strftime('%Y-%m-%d %H:%M')}"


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
    }


def document(
    connection_id: int,
    connection: str,
    adapter: str,
    version: str,
    fetched_at: datetime,
    accounts: Sequence[tuple[str, str, date, Balance, Sequence[Entry], bytes]],
) -> bytes:
    """The fetch document: per account ``(iban, currency, since, balance, entries, raw)``."""
    listed: list[dict[str, Any]] = []
    for iban, currency, since, balance, entries, raw in accounts:
        listed.append(
            {
                "iban": iban,
                "currency": currency,
                "since": since.isoformat(),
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


class FetchOff(LedgerRejected):
    """A fetch that does not add up to the last one (LED-029.b)."""

    def __init__(self, account: str, minor: int, currency: str) -> None:
        self.minor = minor
        self.currency = currency
        shown = to_text(minor, currency)
        super().__init__(
            f"the fetch of {account} does not add up: it is {shown} {currency} off the balance "
            "the bank gives"
        )


def base_after(balance: Balance, entries: Sequence[Entry]) -> int:
    """The balance the next fetch starts from: ``balance`` less the entries booked on or after
    its day, since the next fetch asks for that day again."""
    return balance.amount_minor - sum(e.amount_minor for e in entries if e.booked >= balance.on)


def check_fetch(
    account: str,
    base_minor: int | None,
    since: date | None,
    balance: Balance,
    entries: Sequence[Entry],
) -> None:
    """The fetch adds up to the last one (LED-029); the first fetch sets the start."""
    if base_minor is None or since is None:
        return
    counted = sum(e.amount_minor for e in entries if e.booked >= since)
    difference = base_minor + counted - balance.amount_minor
    if difference:
        raise FetchOff(account, abs(difference), balance.currency)
