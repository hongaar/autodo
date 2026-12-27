"""VAT lines, filing periods, entries and unlinked payments in the database (vat-reporting)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import delete, insert, select, update

from autodo.adapters.sqlite import tables as t
from autodo.adapters.sqlite.ledger_store import (
    _transaction,  # pyright: ignore[reportPrivateUsage]
    own_account,
)
from autodo.adapters.sqlite.reconcile_store import (
    _paying,  # pyright: ignore[reportPrivateUsage]
)
from autodo.core.vat import Entry, Kind, Line, VatState
from autodo.ports.ledger import Transaction
from autodo.ports.store import Attribution

if TYPE_CHECKING:
    from sqlalchemy import Connection


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


class VatStoreMixin:
    c: Connection

    # ── VAT lines (VAT-003, VAT-004) ────────────────────────────────────────
    def vat_states(self, documents: list[int]) -> dict[int, VatState]:
        if not documents:
            return {}
        d, ln = t.vat_document.c, t.vat_line.c
        heads = self.c.execute(
            select(d.document_item, d.direction, d.review).where(d.document_item.in_(documents))
        ).all()
        rows = self.c.execute(
            select(t.vat_line)
            .where(ln.document_item.in_(documents))
            .order_by(ln.document_item, ln.position)
        )
        lines: dict[int, list[Line]] = {}
        for r in rows:
            m = r._mapping  # pyright: ignore[reportPrivateUsage]
            lines.setdefault(int(m["document_item"]), []).append(
                Line(int(m["rate_bp"]), Kind(m["kind"]), int(m["net_minor"]), int(m["vat_minor"]))
            )
        return {int(h[0]): VatState(h[1], tuple(lines.get(int(h[0]), ())), h[2]) for h in heads}

    def vat_state(self, document: int) -> VatState | None:
        return self.vat_states([document]).get(document)

    def set_vat_state(self, document: int, state: VatState | None, by: Attribution) -> None:
        """Replace a document's VAT; ``None`` removes it."""
        self.c.execute(delete(t.vat_line).where(t.vat_line.c.document_item == document))
        self.c.execute(delete(t.vat_document).where(t.vat_document.c.document_item == document))
        if state is None:
            return
        self.c.execute(
            insert(t.vat_document).values(
                document_item=document,
                direction=state.direction,
                review=state.review,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )
        for position, line in enumerate(state.lines):
            self.c.execute(
                insert(t.vat_line).values(
                    document_item=document,
                    position=position,
                    rate_bp=line.rate_bp,
                    kind=line.kind.value,
                    net_minor=line.net,
                    vat_minor=line.vat,
                )
            )

    # ── periods (VAT-002) ───────────────────────────────────────────────────
    def vat_period_length(self, scope_id: int) -> str | None:
        row = self.c.execute(
            select(t.vat_period.c.length).where(t.vat_period.c.scope_id == scope_id)
        ).first()
        return None if row is None else str(row[0])

    def set_vat_period_length(self, scope_id: int, length: str, by: Attribution) -> None:
        p = t.vat_period.c
        values = {"length": length, "updated_at": _ts(by.at), "updated_by": by.actor}
        done = self.c.execute(update(t.vat_period).where(p.scope_id == scope_id).values(**values))
        if not done.rowcount:
            self.c.execute(insert(t.vat_period).values(scope_id=scope_id, **values))

    # ── entries for 1d and 5d (VAT-017, VAT-018) ────────────────────────────
    def add_vat_entry(
        self, scope_id: int, period: str, box: str, net: int, vat: int, by: Attribution
    ) -> None:
        self.c.execute(
            insert(t.vat_entry).values(
                scope_id=scope_id,
                period=period,
                box=box,
                net_minor=net,
                vat_minor=vat,
                entered_at=_ts(by.at),
                entered_by=by.actor,
            )
        )

    def vat_entry(self, scope_id: int, period: str, box: str) -> Entry | None:
        """The latest entry for a box of a period."""
        e = t.vat_entry.c
        row = self.c.execute(
            select(t.vat_entry)
            .where(e.scope_id == scope_id, e.period == period, e.box == box)
            .order_by(e.id.desc())
            .limit(1)
        ).first()
        if row is None:
            return None
        m: Any = row._mapping  # pyright: ignore[reportPrivateUsage]
        return Entry(
            int(m["net_minor"]),
            int(m["vat_minor"]),
            str(m["entered_by"]).removeprefix("user:"),
            datetime.fromisoformat(str(m["entered_at"])),
        )

    # ── payments without a document (VAT-012) ───────────────────────────────
    def unlinked_transactions(
        self, scope_ids: list[int], start: date, end: date
    ) -> list[Transaction]:
        x = t.bank_transaction.c
        rows = self.c.execute(
            select(t.bank_transaction, t.item.c.scope_id, *own_account())
            .join(t.item, t.item.c.id == x.item_id)
            .where(
                t.item.c.deleted_at.is_(None),
                t.item.c.scope_id.in_(scope_ids),
                x.booked >= start.isoformat(),
                x.booked <= end.isoformat(),
                ~_paying(x.item_id),
            )
            .order_by(x.booked, x.item_id)
        )
        return [_transaction(r._mapping) for r in rows]  # pyright: ignore[reportPrivateUsage]


__all__ = ["VatStoreMixin"]
