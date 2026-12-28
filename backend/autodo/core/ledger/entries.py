"""Which entries are new, and whether a statement adds up (LED-010, LED-012).

An entry is known by the bank's own reference when the file gives one, else by a deterministic
fingerprint of what it says, with its occurrence among identical entries on that day in that file:
two identical coffees on one day stay two, and overlapping files agree on the count because bank
statements cut on day boundaries (ledger-camt053 design D3).
"""

from __future__ import annotations

import hashlib
from collections import Counter
from collections.abc import Sequence

from autodo.core.ledger.money import to_text
from autodo.ports.statements import Entry, Statement


class LedgerRejected(Exception):
    """An import the ledger refuses. The message is user-facing."""


def entry_keys(statement: Statement, seen: Counter[str] | None = None) -> list[str]:
    """The identity of each entry of ``statement``; pass one ``seen`` for a whole file."""
    seen = Counter[str]() if seen is None else seen
    keys: list[str] = []
    for e in statement.entries:
        if e.ref:
            keys.append(f"ref:{e.ref}")
            continue
        base = _fingerprint(statement, e)
        seen[base] += 1
        keys.append(f"fp:{base}#{seen[base]}")
    return keys


def _fingerprint(statement: Statement, e: Entry) -> str:
    parts = (
        statement.iban or statement.reference,
        statement.currency,
        e.booked.isoformat(),
        str(e.amount_minor),
        e.counterparty_iban or "",
        e.counterparty or "",
        e.description,
    )
    return hashlib.sha256("\x1f".join(parts).encode()).hexdigest()


def check_balances(statements: Sequence[Statement]) -> None:
    """Opening plus booked entries equals closing, for every statement (LED-012)."""
    for s in statements:
        total = s.opening.amount_minor + sum(e.amount_minor for e in s.entries)
        difference = s.closing.amount_minor - total
        if difference:
            raise LedgerRejected(
                f"statement {s.statement_id} of {s.label} does not add up: the closing balance "
                f"differs by {to_text(abs(difference), s.currency)} {s.currency} from the opening "
                "balance plus its entries"
            )
