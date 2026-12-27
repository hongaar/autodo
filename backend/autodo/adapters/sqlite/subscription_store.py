"""Subscriptions in the instance database (finance/subscriptions SUB-001)."""

from __future__ import annotations

from datetime import UTC, date
from typing import TYPE_CHECKING, Any

from sqlalchemy import insert, select, update

from autodo.adapters.sqlite import tables as t
from autodo.ports.subscriptions import Subscription

if TYPE_CHECKING:
    from sqlalchemy import Connection

    from autodo.ports.store import Attribution


def _day(value: str | None) -> date | None:
    return None if value is None else date.fromisoformat(value)


def _iso(value: date | None) -> str | None:
    return None if value is None else value.isoformat()


def _subscription(m: Any) -> Subscription:
    return Subscription(
        int(m["item_id"]),
        int(m["scope_id"]),
        str(m["name"] or m["title"]),
        m["account_id"],
        str(m["group_key"]),
        str(m["cadence"]),
        int(m["amount_minor"]),
        str(m["currency"]),
        m["previous_minor"],
        _day(m["first_paid"]),
        _day(m["last_paid"]),
        str(m["state"]),
        _day(m["renews_on"]),
        m["renews_from"],
        _day(m["cancel_by"]),
        m["cancel_from"],
        bool(m["todo_asked"]),
        m["rise_asked"],
        m["fact_item"],
        m["kind"],
        _day(m["fixed_until"]),
        m["fixed_from"],
        m["notice"],
        m["after_term"],
        _day(m["device_paid_off"]),
        m["device_from"],
        m["compare_fact"],
        m["device_fact"],
        m["given_name"],
    )


def _values(sub: Subscription, by: Attribution) -> dict[str, Any]:
    return {
        "name": sub.name,
        "account_id": sub.account_id,
        "group_key": sub.key,
        "cadence": sub.cadence,
        "amount_minor": sub.minor,
        "currency": sub.currency,
        "previous_minor": sub.previous,
        "first_paid": _iso(sub.first_paid),
        "last_paid": _iso(sub.last_paid),
        "state": sub.state,
        "renews_on": _iso(sub.renews_on),
        "renews_from": sub.renews_from,
        "cancel_by": _iso(sub.cancel_by),
        "cancel_from": sub.cancel_from,
        "todo_asked": int(sub.todo_asked),
        "rise_asked": sub.rise_asked,
        "fact_item": sub.fact_item,
        "kind": sub.kind,
        "fixed_until": _iso(sub.fixed_until),
        "fixed_from": sub.fixed_from,
        "notice": sub.notice,
        "after_term": sub.after_term,
        "device_paid_off": _iso(sub.device_paid_off),
        "device_from": sub.device_from,
        "compare_fact": sub.compare_fact,
        "device_fact": sub.device_fact,
        "given_name": sub.given,
        "updated_at": by.at.astimezone(UTC).isoformat(),
        "updated_by": by.actor,
    }


class SubscriptionStoreMixin:
    c: Connection

    def add_subscription(self, sub: Subscription, by: Attribution) -> None:
        self.c.execute(insert(t.subscription).values(item_id=sub.item_id, **_values(sub, by)))

    def put_subscription(self, sub: Subscription, title: str, by: Attribution) -> None:
        """Store every field of a subscription, and ``title`` as the title of the item and of the
        date facts it keeps, which name the todos they bring."""
        self.c.execute(
            update(t.subscription)
            .where(t.subscription.c.item_id == sub.item_id)
            .values(**_values(sub, by))
        )
        items = [sub.item_id, sub.fact_item, sub.compare_fact, sub.device_fact]
        self.c.execute(
            update(t.item).where(t.item.c.id.in_([i for i in items if i])).values(title=title)
        )

    def _subscriptions(self) -> Any:
        i = t.item.c
        return (
            select(t.subscription, i.scope_id, i.title)
            .join(t.item, i.id == t.subscription.c.item_id)
            .where(i.deleted_at.is_(None))
        )

    def subscriptions(
        self, scope_ids: list[int] | None = None, account_ids: list[int] | None = None
    ) -> list[Subscription]:
        query = self._subscriptions()
        if scope_ids is not None:
            query = query.where(t.item.c.scope_id.in_(scope_ids))
        if account_ids is not None:
            query = query.where(t.subscription.c.account_id.in_(account_ids))
        rows = self.c.execute(query.order_by(t.item.c.title, t.subscription.c.item_id))
        return [_subscription(r._mapping) for r in rows]  # pyright: ignore[reportPrivateUsage]

    def subscription(self, item_id: int) -> Subscription | None:
        row = self.c.execute(
            self._subscriptions().where(t.subscription.c.item_id == item_id)
        ).first()
        return None if row is None else _subscription(row._mapping)  # pyright: ignore[reportPrivateUsage]

    def subscription_by_key(self, account_id: int, key: str) -> Subscription | None:
        """The live subscription of a group, whatever its state (a dismissed one never returns)."""
        row = self.c.execute(
            self._subscriptions().where(
                t.subscription.c.account_id == account_id, t.subscription.c.group_key == key
            )
        ).first()
        return None if row is None else _subscription(row._mapping)  # pyright: ignore[reportPrivateUsage]

    def remove_subscription(self, item_id: int) -> None:
        """Forget a subscription's row, when the find that made it is undone."""
        self.c.execute(t.subscription.delete().where(t.subscription.c.item_id == item_id))
