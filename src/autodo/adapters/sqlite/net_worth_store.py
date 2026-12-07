"""Holdings, valuations and bank balances on a date in the instance database (finance/net-worth)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import func, insert, select, update

from autodo.adapters.sqlite import tables as t
from autodo.ports.net_worth import Balance, Holding, Valuation

if TYPE_CHECKING:
    from sqlalchemy import Connection


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _day(value: str | None) -> date | None:
    return None if value is None else date.fromisoformat(value)


def _holding(m: Any) -> Holding:
    return Holding(
        int(m["item_id"]),
        int(m["scope_id"]),
        str(m["title"]),
        str(m["kind"]),
        str(m["currency"]),
        str(m["created_by"]),
        datetime.fromisoformat(str(m["created_at"])),
    )


def _valuation(m: Any) -> Valuation:
    on = _day(m["on_date"])
    assert on is not None  # noqa: S101 - the column is NOT NULL
    return Valuation(
        int(m["id"]),
        int(m["holding_id"]),
        on,
        m["amount_minor"],
        m["payout_minor"],
        _day(m["payout_from"]),
        str(m["note"]),
        m["document_id"],
        str(m["recorded_by"]),
        datetime.fromisoformat(str(m["recorded_at"])),
    )


class NetWorthStoreMixin:
    c: Connection

    # ── holdings (NW-001) ───────────────────────────────────────────────────
    def add_holding(self, item_id: int, kind: str, currency: str) -> None:
        self.c.execute(insert(t.holding).values(item_id=item_id, kind=kind, currency=currency))

    def _holdings(self) -> Any:
        i = t.item.c
        return (
            select(
                t.holding.c.item_id,
                t.holding.c.kind,
                t.holding.c.currency,
                i.scope_id,
                i.title,
                i.created_by,
                i.created_at,
            )
            .join(t.item, i.id == t.holding.c.item_id)
            .where(i.deleted_at.is_(None))
        )

    def holdings(self, scope_ids: list[int] | None = None) -> list[Holding]:
        query = self._holdings()
        if scope_ids is not None:
            query = query.where(t.item.c.scope_id.in_(scope_ids))
        rows = self.c.execute(query.order_by(t.item.c.title, t.holding.c.item_id))
        return [_holding(r._mapping) for r in rows]  # pyright: ignore[reportPrivateUsage]

    def holding(self, item_id: int) -> Holding | None:
        row = self.c.execute(self._holdings().where(t.holding.c.item_id == item_id)).first()
        return None if row is None else _holding(row._mapping)  # pyright: ignore[reportPrivateUsage]

    # ── valuations (NW-002, NW-006) ─────────────────────────────────────────
    def add_valuation(
        self,
        holding_id: int,
        on: date,
        amount_minor: int | None,
        payout_minor: int | None,
        payout_from: date | None,
        note: str,
        document_id: int | None,
        by: str,
        at: datetime,
    ) -> int:
        result = self.c.execute(
            insert(t.valuation).values(
                holding_id=holding_id,
                on_date=on.isoformat(),
                amount_minor=amount_minor,
                payout_minor=payout_minor,
                payout_from=None if payout_from is None else payout_from.isoformat(),
                note=note,
                document_id=document_id,
                recorded_at=_ts(at),
                recorded_by=by,
            )
        )
        key = result.inserted_primary_key
        assert key is not None  # noqa: S101 - an insert always has one
        return int(key[0])

    def delete_valuation(self, valuation_id: int, at: datetime) -> None:
        self.c.execute(
            update(t.valuation).where(t.valuation.c.id == valuation_id).values(deleted_at=_ts(at))
        )

    def valuations(self, holding_ids: list[int]) -> list[Valuation]:
        """The live valuations of the holdings, newest date first, then newest recorded."""
        v = t.valuation.c
        rows = self.c.execute(
            select(t.valuation)
            .where(v.holding_id.in_(holding_ids), v.deleted_at.is_(None))
            .order_by(v.on_date.desc(), v.id.desc())
        )
        return [_valuation(r._mapping) for r in rows]  # pyright: ignore[reportPrivateUsage]

    def live_valuations(self, holding_id: int) -> int:
        v = t.valuation.c
        return int(
            self.c.execute(
                select(func.count()).where(v.holding_id == holding_id, v.deleted_at.is_(None))
            ).scalar_one()
        )

    # ── bank balances on a date (NW-003) ────────────────────────────────────
    def bank_balances_on(self, scope_ids: list[int] | None, day: date) -> list[Balance]:
        """Each live account with the closing balance of its latest statement, not from an undone
        import, that closes on or before ``day``."""
        a = t.bank_account.c
        query = select(t.bank_account).where(a.deleted_at.is_(None))
        if scope_ids is not None:
            query = query.where(a.scope_id.in_(scope_ids))
        found: list[Balance] = []
        s = t.bank_statement.c
        for row in self.c.execute(query.order_by(a.iban, a.currency)):
            m = row._mapping  # pyright: ignore[reportPrivateUsage]
            latest = self.c.execute(
                select(s.id, s.closing_minor, s.closing_date, s.filename)
                .where(
                    s.account_id == m["id"],
                    s.deleted_at.is_(None),
                    s.closing_date <= day.isoformat(),
                )
                .order_by(s.closing_date.desc(), s.id.desc())
                .limit(1)
            ).first()
            found.append(
                Balance(
                    int(m["id"]),
                    int(m["scope_id"]),
                    str(m["iban"]),
                    str(m["currency"]),
                    None if latest is None else int(latest[1]),
                    None if latest is None else _day(latest[2]),
                    None if latest is None else int(latest[0]),
                    None if latest is None else str(latest[3]),
                )
            )
        return found

    def bank_statement_file(self, row: int) -> tuple[str, str] | None:
        """A live statement's file name and the raw object of its file (NW-008.a, LED-011)."""
        s = t.bank_statement.c
        found = self.c.execute(
            select(s.filename, s.object_sha).where(s.id == row, s.deleted_at.is_(None))
        ).first()
        return None if found is None else (str(found[0]), str(found[1]))
