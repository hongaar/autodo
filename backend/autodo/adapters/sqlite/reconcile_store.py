"""Pays links, candidates and dismissed pairs in the database (accounting/reconciliation)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date
from typing import TYPE_CHECKING, Any

from sqlalchemy import and_, delete, exists, insert, select
from sqlalchemy.orm import aliased

from autodo.adapters.sqlite import tables as t
from autodo.core.assistant.links import CONFIRMED
from autodo.core.reconciliation import PAYABLE, PAYS, Doc, Tx
from autodo.ports.statements import EVERYDAY
from autodo.ports.store import Attribution

if TYPE_CHECKING:
    from sqlalchemy import Connection


@dataclass(frozen=True, slots=True)
class PaysLink:
    id: int
    transaction: int
    document: int
    state: str
    matcher: str | None
    created_by: str


def _paying(transaction: Any) -> Any:
    """The transaction has a confirmed pays link to a live document (REC-003)."""
    other = aliased(t.item)
    k = t.link.c
    return exists(
        select(k.id)
        .join(other, other.c.id == k.to_item)
        .where(
            k.type == PAYS,
            k.state == CONFIRMED,
            k.from_item == transaction,
            other.c.deleted_at.is_(None),
        )
    )


def _paid(document: Any) -> Any:
    """The document has a confirmed pays link from a live transaction (REC-003)."""
    other = aliased(t.item)
    k = t.link.c
    return exists(
        select(k.id)
        .join(other, other.c.id == k.from_item)
        .where(
            k.type == PAYS,
            k.state == CONFIRMED,
            k.to_item == document,
            other.c.deleted_at.is_(None),
        )
    )


class ReconcileStoreMixin:
    c: Connection

    # ── candidates (REC-002, REC-003) ───────────────────────────────────────
    def unpaid_documents(self, scope_id: int) -> list[Doc]:
        d = t.document.c
        rows = self.c.execute(
            select(t.document, t.item.c.scope_id)
            .join(t.item, t.item.c.id == d.item_id)
            .where(
                t.item.c.deleted_at.is_(None),
                t.item.c.scope_id == scope_id,
                d.doc_type.in_(PAYABLE),
                d.amount_minor.is_not(None),
                d.currency.is_not(None),
                d.doc_date.is_not(None),
                d.review.is_(None),
                ~_paid(d.item_id),
            )
        )
        return [
            Doc(
                int(m["item_id"]),
                int(m["scope_id"]),
                date.fromisoformat(m["doc_date"]),
                int(m["amount_minor"]),
                str(m["currency"]),
                m["counterparty"],
            )
            for m in (r._mapping for r in rows)  # pyright: ignore[reportPrivateUsage]
        ]

    def unpaid_transactions(self, scope_id: int, amounts: set[int]) -> list[Tx]:
        x = t.bank_transaction.c
        if not amounts:
            return []
        signed = sorted(amounts | {-a for a in amounts})
        rows = self.c.execute(
            select(t.bank_transaction, t.item.c.scope_id)
            .join(t.item, t.item.c.id == x.item_id)
            .join(t.bank_account, t.bank_account.c.id == x.account_id)
            .where(
                t.item.c.deleted_at.is_(None),
                t.item.c.scope_id == scope_id,
                t.bank_account.c.kind == EVERYDAY,  # REC-010
                x.amount_minor.in_(signed),
                ~_paying(x.item_id),
            )
        )
        return [
            Tx(
                int(m["item_id"]),
                int(m["scope_id"]),
                date.fromisoformat(m["booked"]),
                int(m["amount_minor"]),
                str(m["currency"]),
                m["counterparty"],
            )
            for m in (r._mapping for r in rows)  # pyright: ignore[reportPrivateUsage]
        ]

    # ── pays links (REC-001 to REC-006) ─────────────────────────────────────
    def pays_links(
        self,
        transactions: list[int] | None = None,
        documents: list[int] | None = None,
        scope_id: int | None = None,
        state: str | None = None,
    ) -> list[PaysLink]:
        """Pays links whose both ends are live, narrowed by end, by the transaction's scope or
        by state."""
        k = t.link.c
        tx_item = aliased(t.item)
        doc_item = aliased(t.item)
        query = (
            select(t.link)
            .join(tx_item, tx_item.c.id == k.from_item)
            .join(doc_item, doc_item.c.id == k.to_item)
            .where(
                k.type == PAYS,
                tx_item.c.deleted_at.is_(None),
                doc_item.c.deleted_at.is_(None),
            )
        )
        if transactions is not None:
            query = query.where(k.from_item.in_(transactions))
        if documents is not None:
            query = query.where(k.to_item.in_(documents))
        if scope_id is not None:
            query = query.where(tx_item.c.scope_id == scope_id)
        if state is not None:
            query = query.where(k.state == state)
        rows = self.c.execute(query.order_by(k.id))
        return [
            PaysLink(
                int(m["id"]),
                int(m["from_item"]),
                int(m["to_item"]),
                str(m["state"]),
                m["matcher"],
                str(m["created_by"]),
            )
            for m in (r._mapping for r in rows)  # pyright: ignore[reportPrivateUsage]
        ]

    def paid_amounts(self, documents: list[int]) -> dict[int, list[int]]:
        """Per document, the amounts of the live transactions that pay it (REC-006)."""
        k = t.link.c
        x = t.bank_transaction.c
        rows = self.c.execute(
            select(k.to_item, x.amount_minor)
            .join(t.bank_transaction, x.item_id == k.from_item)
            .join(t.item, t.item.c.id == x.item_id)
            .where(
                and_(
                    k.type == PAYS,
                    k.state == CONFIRMED,
                    k.to_item.in_(documents),
                    t.item.c.deleted_at.is_(None),
                )
            )
        )
        found: dict[int, list[int]] = {}
        for doc, amount in rows:
            found.setdefault(int(doc), []).append(int(amount))
        return found

    def payable_documents(self, currency: str) -> list[int]:
        """Live invoices and receipts with an amount in ``currency``, in any scope (REC-009)."""
        d = t.document.c
        rows = self.c.execute(
            select(d.item_id)
            .join(t.item, t.item.c.id == d.item_id)
            .where(
                t.item.c.deleted_at.is_(None),
                d.doc_type.in_(PAYABLE),
                d.amount_minor.is_not(None),
                d.currency == currency,
            )
            .order_by(d.doc_date.desc(), d.item_id.desc())
        )
        return [int(r[0]) for r in rows]

    # ── dismissed pairs (REC-003) ───────────────────────────────────────────
    def dismissed_pairs(self, scope_id: int) -> set[tuple[int, int]]:
        r = t.reconciliation_dismissed.c
        rows = self.c.execute(
            select(r.transaction_item, r.document_item)
            .join(t.item, t.item.c.id == r.transaction_item)
            .where(t.item.c.scope_id == scope_id)
        )
        return {(int(a), int(b)) for a, b in rows}

    def add_dismissed(self, transaction: int, document: int, by: Attribution) -> bool:
        """Record a dismissed pair; ``False`` when it was dismissed already."""
        r = t.reconciliation_dismissed.c
        found = self.c.execute(
            select(r.transaction_item).where(
                r.transaction_item == transaction, r.document_item == document
            )
        ).first()
        if found is not None:
            return False
        self.c.execute(
            insert(t.reconciliation_dismissed).values(
                transaction_item=transaction,
                document_item=document,
                dismissed_at=by.at.astimezone(UTC).isoformat(),
                dismissed_by=by.actor,
            )
        )
        return True

    def remove_dismissed(self, transaction: int, document: int) -> None:
        r = t.reconciliation_dismissed.c
        self.c.execute(
            delete(t.reconciliation_dismissed).where(
                r.transaction_item == transaction, r.document_item == document
            )
        )


__all__ = ["PaysLink", "ReconcileStoreMixin"]
