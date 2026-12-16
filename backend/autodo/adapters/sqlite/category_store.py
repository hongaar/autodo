"""Categories, a transaction's category, remembered choices and monthly limits in the instance
database (finance/categorisation CAT-001 to CAT-004, finance/budgeting BUD-002)."""

from __future__ import annotations

from datetime import UTC, date
from typing import TYPE_CHECKING, Any

from sqlalchemy import delete, insert, select, update

from autodo.adapters.sqlite import tables as t
from autodo.ports.categories import Category, Limit, Placed

if TYPE_CHECKING:
    from sqlalchemy import Connection

    from autodo.ports.store import Attribution


def _stamp(by: Attribution) -> dict[str, str]:
    return {"updated_at": by.at.astimezone(UTC).isoformat(), "updated_by": by.actor}


def _category(m: Any) -> Category:
    return Category(
        int(m["id"]),
        str(m["key"]),
        str(m["name"]),
        str(m["origin"]),
        bool(m["spending"]),
        date.fromisoformat(str(m["made_on"])),
    )


class CategoryStoreMixin:
    c: Connection

    # ── categories (CAT-001) ────────────────────────────────────────────────
    def categories(self) -> list[Category]:
        rows = self.c.execute(select(t.category).order_by(t.category.c.id))
        return [_category(r._mapping) for r in rows]  # pyright: ignore[reportPrivateUsage]

    def category(self, category_id: int) -> Category | None:
        row = self.c.execute(select(t.category).where(t.category.c.id == category_id)).first()
        return None if row is None else _category(row._mapping)  # pyright: ignore[reportPrivateUsage]

    def category_by_key(self, key: str) -> Category | None:
        row = self.c.execute(select(t.category).where(t.category.c.key == key)).first()
        return None if row is None else _category(row._mapping)  # pyright: ignore[reportPrivateUsage]

    def add_category(self, key: str, name: str, origin: str, by: Attribution) -> int:
        done = self.c.execute(
            insert(t.category).values(
                key=key,
                name=name,
                origin=origin,
                spending=1,
                made_on=by.at.date().isoformat(),
                made_by=by.actor,
            )
        )
        return int(done.inserted_primary_key[0])  # pyright: ignore[reportOptionalSubscript, reportUnknownArgumentType]

    def remove_category(self, category_id: int) -> None:
        self.c.execute(delete(t.category).where(t.category.c.id == category_id))

    def category_in_use(self, category_id: int) -> bool:
        tc, cr, bl = t.transaction_category.c, t.category_rule.c, t.budget_limit.c
        return any(
            self.c.execute(select(col).where(col == category_id).limit(1)).first() is not None
            for col in (tc.category_id, cr.category_id, bl.category_id)
        )

    # ── a transaction's category (CAT-002, CAT-003, CAT-004) ────────────────
    def placed(self, item_ids: list[int] | None = None) -> dict[int, Placed]:
        query = select(t.transaction_category)
        if item_ids is not None:
            query = query.where(t.transaction_category.c.item_id.in_(item_ids))
        return {
            int(r.item_id): Placed(int(r.item_id), int(r.category_id), str(r.source), r.reason)
            for r in self.c.execute(query)
        }

    def place(self, placed: Placed, by: Attribution) -> None:
        tc = t.transaction_category
        self.c.execute(delete(tc).where(tc.c.item_id == placed.item_id))
        self.c.execute(
            insert(tc).values(
                item_id=placed.item_id,
                category_id=placed.category_id,
                source=placed.source,
                reason=placed.reason,
                **_stamp(by),
            )
        )

    def unplace(self, item_id: int) -> None:
        tc = t.transaction_category
        self.c.execute(delete(tc).where(tc.c.item_id == item_id))

    # ── remembered choices (CAT-004) ────────────────────────────────────────
    def category_rules(self) -> dict[str, int]:
        return {
            str(r.rule_key): int(r.category_id) for r in self.c.execute(select(t.category_rule))
        }

    def put_category_rule(self, rule_key: str, category_id: int | None, by: Attribution) -> None:
        cr = t.category_rule
        self.c.execute(delete(cr).where(cr.c.rule_key == rule_key))
        if category_id is not None:
            self.c.execute(
                insert(cr).values(rule_key=rule_key, category_id=category_id, **_stamp(by))
            )

    # ── monthly limits (BUD-002) ────────────────────────────────────────────
    def limits(self, scope_ids: list[int] | None = None) -> list[Limit]:
        query = select(t.budget_limit)
        if scope_ids is not None:
            query = query.where(t.budget_limit.c.scope_id.in_(scope_ids))
        return [
            Limit(int(r.scope_id), int(r.category_id), int(r.amount_minor), str(r.currency))
            for r in self.c.execute(query)
        ]

    def put_limit(
        self, scope_id: int, category_id: int, limit: Limit | None, by: Attribution
    ) -> None:
        bl = t.budget_limit
        where = (bl.c.scope_id == scope_id, bl.c.category_id == category_id)
        if limit is None:
            self.c.execute(delete(bl).where(*where))
            return
        found = self.c.execute(select(bl.c.scope_id).where(*where)).first()
        values = {"amount_minor": limit.minor, "currency": limit.currency, **_stamp(by)}
        if found is None:
            self.c.execute(insert(bl).values(scope_id=scope_id, category_id=category_id, **values))
        else:
            self.c.execute(update(bl).where(*where).values(**values))
