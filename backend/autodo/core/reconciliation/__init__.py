"""Matching bank transactions to invoices and receipts (accounting/reconciliation).

Pure functions over small records: which transaction and document are candidates for each other
(REC-002), whether two counterparty names agree (REC-005), which candidate pairs are unique on
both ends, and an invoice's payment status (REC-006). Money is integer minor units (P10).
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

PAYS = "pays"
"""The link type from a transaction to the invoice or receipt it pays (REC-001)."""
MATCHER = "reconciliation.unique"
PAYABLE = ("invoice", "receipt")
BEFORE = timedelta(days=30)
AFTER = timedelta(days=120)
LEGAL_FORMS = frozenset(
    {
        "bv",
        "nv",
        "vof",
        "cv",
        "ltd",
        "llc",
        "plc",
        "inc",
        "gmbh",
        "ag",
        "sa",
        "sarl",
        "bvba",
        "ug",
        "kg",
        "co",
    }
)
_WORD = re.compile(r"[a-z0-9]+")


class Status(StrEnum):
    OPEN = "open"
    PARTLY_PAID = "partly paid"
    PAID = "paid"


@dataclass(frozen=True, slots=True)
class Tx:
    item_id: int
    scope_id: int
    booked: date
    amount_minor: int
    currency: str
    counterparty: str | None


@dataclass(frozen=True, slots=True)
class Doc:
    item_id: int
    scope_id: int
    doc_date: date
    amount_minor: int
    currency: str
    counterparty: str | None


@dataclass(frozen=True, slots=True)
class Pair:
    tx: Tx
    doc: Doc
    confirmed: bool
    """Unique on both ends with agreeing names: the matcher confirms it (REC-005)."""


def is_candidate(tx: Tx, doc: Doc) -> bool:
    """Same scope and currency, the same amount without its sign, booked in the window (REC-002)."""
    return (
        tx.scope_id == doc.scope_id
        and tx.currency == doc.currency
        and abs(tx.amount_minor) == doc.amount_minor
        and doc.doc_date - BEFORE <= tx.booked <= doc.doc_date + AFTER
    )


def normalise(name: str | None) -> str:
    """Case, accents, punctuation, spaces and legal-form words dropped; word order kept."""
    if not name:
        return ""
    folded = unicodedata.normalize("NFKD", name.casefold())
    plain = "".join(ch for ch in folded if not unicodedata.combining(ch))
    plain = plain.replace(".", "")
    words = [w for w in _WORD.findall(plain) if w not in LEGAL_FORMS]
    return "".join(words)


def _one_edit(a: str, b: str) -> bool:
    """Whether ``a`` and ``b`` differ in at most one added, dropped or replaced character."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    if len(a) == len(b):
        return a[i + 1 :] == b[i + 1 :]
    return a[i:] == b[i + 1 :]


def names_agree(a: str | None, b: str | None) -> bool:
    """Equal, or one letter apart, after :func:`normalise` (REC-005)."""
    left, right = normalise(a), normalise(b)
    if not left or not right:
        return False
    return left == right or _one_edit(left, right)


def pairs(
    txs: Sequence[Tx],
    docs: Sequence[Doc],
    skip: Iterable[tuple[int, int]] = (),
) -> list[Pair]:
    """Every candidate pair not in ``skip``, marked confirmed when the matcher accepts it.

    ``txs`` and ``docs`` are every unpaid transaction and document that can take part, so that
    uniqueness is judged against all of them (REC-003, REC-005).
    """
    skipped = set(skip)
    found = [
        (tx, doc)
        for doc in docs
        for tx in txs
        if (tx.item_id, doc.item_id) not in skipped and is_candidate(tx, doc)
    ]
    per_tx = Counter(tx.item_id for tx, _ in found)
    per_doc = Counter(doc.item_id for _, doc in found)
    return [
        Pair(
            tx,
            doc,
            per_tx[tx.item_id] == 1
            and per_doc[doc.item_id] == 1
            and names_agree(tx.counterparty, doc.counterparty),
        )
        for tx, doc in found
    ]


def status(amount_minor: int, paid: Iterable[int]) -> Status:
    """``open`` with nothing paid, ``partly paid`` below the amount, else ``paid`` (REC-006)."""
    amounts = list(paid)
    if not amounts:
        return Status.OPEN
    total = sum(abs(a) for a in amounts)
    return Status.PARTLY_PAID if total < amount_minor else Status.PAID


__all__ = [
    "AFTER",
    "BEFORE",
    "MATCHER",
    "PAYABLE",
    "PAYS",
    "Doc",
    "Pair",
    "Status",
    "Tx",
    "is_candidate",
    "names_agree",
    "normalise",
    "pairs",
    "status",
]
