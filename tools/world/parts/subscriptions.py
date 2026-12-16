"""What comes back in the world (finance/subscriptions): the Money part's import found the plans in
their payments. Here you already kept the ones that are not new, said who some are about, and set
the dates of the yearly car insurance. The energy, phone and internet plans carry the terms of
their contracts (SUB-011). Netflix's rise is asked on Today by the import itself."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from autodo.core.assistant.links import ABOUT
from autodo.ports.todos import TodoState
from autodo.subscriptions import DATES, TERMS

if TYPE_CHECKING:
    from autodo.instance import Instance


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    service = instance.subscriptions
    found = {s.name: s for s in service.listed()}
    with instance.store.session() as session:
        subjects = {s.name: s.item_id for s in session.subjects() if s.merged_into is None}
    for plan in world.get("subscriptions", []):
        sub = found.get(plan["who"])
        if sub is None:
            raise RuntimeError(f"the world's subscription {plan['who']} was not found")
        if not plan["isNew"]:
            for todo in instance.todos.following(sub.item_id):
                if not todo.closed:
                    instance.todos.set_state(login, todo.item_id, TodoState.DONE)
        for name in plan["about"]:
            instance.subjects.link(f"user:{login}", sub.item_id, subjects[name], ABOUT)
        dates = {
            k: plan[w] for k, w in (("renews_on", "renews"), ("cancel_by", "cancel")) if plan[w]
        }
        if dates:
            service.answer(login, DATES, sub.item_id, **dates)
        terms = plan.get("contract")
        if terms:
            service.answer(
                login,
                TERMS,
                sub.item_id,
                kind=terms["kind"],
                fixed_until=terms["fixedUntil"],
                notice=terms["notice"],
                after_term=terms["after"],
                **({"device_paid_off": terms["device"]} if terms["device"] else {}),
            )
