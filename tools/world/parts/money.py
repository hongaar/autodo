"""Money's part of the world: the bank accounts and their payments as imported statements, each
matched to the paper the Papers part filed for it, an open invoice to a client, and Business
filing VAT returns (redesign-money). Synthetic only: IBANs are made at runtime with the bank code
``FAKE``. The question a payment's card asks is raised by the Today part.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from autodo.core.archive.fields import FILE
from autodo.core.assistant.links import CONFIRMED
from autodo.core.categories import rule_keys
from autodo.core.objects import ObjectStore
from autodo.ports.net_worth import Payee
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tests.fixtures.synthetic.pdf import pdf
from tools.world.parts import made

if TYPE_CHECKING:
    from autodo.instance import Instance

START = "2026-11-01"
ADDED = "2026-09-21"
"""The day the accounts were added: Spotify first pays after it, so it is new (SUB-005)."""

OWED: dict[str, Any] = {
    "type": "invoice",
    "title": "Invoice 2026-031 to Studio Vos",
    "day": "2026-12-01",
    "who": "Studio Vos",
    "amount": "2420.00",
    "vat": ("sales", 200000, 42000),
}
"""An invoice to a client that is not paid yet: what is owed to you."""


def _decimal(minor: int) -> str:
    return f"{Decimal(minor) / 100:.2f}"


def file_paper(
    instance: Instance, login: str, scope_id: int, title: str, paper: dict[str, Any]
) -> int:
    """File a synthetic PDF as ``login`` through ``archive.file``; its item id."""
    source = instance.scopes.add_item(f"user:{login}", scope_id, "note", title, "user")
    data = pdf(title.replace("€", "EUR"))
    sha = ObjectStore(instance.backend, instance.keys).put(data)
    inputs: dict[str, Any] = {
        "source_item": source,
        "file_key": "file",
        "filename": f"{title}.pdf",
        "mime": "application/pdf",
        "object_sha": sha,
        "size": len(data),
        "fields": {
            "type": paper["type"],
            "title": title,
            "date": paper["day"],
            "counterparty": paper["who"],
            "amount": paper["amount"],
            "currency": "EUR",
            "end_date": "",
        },
    }
    if "vat" in paper:
        direction, net, vat = paper["vat"]
        inputs["vat"] = {
            "direction": direction,
            "lines": [{"rate_bp": 2100, "kind": "domestic", "net": net, "vat": vat}],
        }
    done = instance.assistant.request(FILE, scope_id, inputs, actor=f"user:{login}")
    if done.result is None:
        raise RuntimeError(f"the world's paper {title} was not filed: {done.error}")
    return int(done.result["document_id"])


def _minor(amount: str) -> int:
    return int((Decimal(amount) * 100).to_integral_value())


def _day_before(day: str) -> str:
    return (date.fromisoformat(day) - timedelta(days=1)).isoformat()


@contextmanager
def _on(instance: Instance, day: str) -> Generator[None]:
    """The instance's clock on an earlier ``day``."""
    clock = instance.clock
    instance.clock = lambda: datetime.combine(date.fromisoformat(day), time(9), UTC)
    try:
        yield
    finally:
        instance.clock = clock


def _import(
    instance: Instance, login: str, scope_id: int, statement: Statement, filename: str
) -> list[int]:
    """Import one statement as ``login``; the new transactions' item ids, in order."""
    done = instance.ledger.upload(login, scope_id, filename, camt053(statement))
    result = instance.assistant.action(done.action_id).result if done.action_id else None
    found: list[Any] = list((result or {}).get("added") or [])
    return [int(i) for i in found]


def _call_it(instance: Instance, login: str, iban: str, account: dict[str, Any]) -> None:
    """Say what a savings account is, as a statement file does not (LED-033)."""
    (found,) = [a for a in instance.ledger.accounts() if a.iban == iban]
    instance.ledger.change_account(login, found.id, account["name"], account["kind"])


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    areas = {a.name: a.id for a in instance.scopes.areas()}
    area_of = {a["key"]: areas[a["name"]] for a in world["areas"]}
    instance.assistant  # noqa: B018 -- declares the modules, vat among them
    instance.scopes.set_modules(login, area_of["business"], ["vat"])

    papers = made(world, "papers")
    file_paper(instance, login, area_of["business"], OWED["title"], OWED)

    payments = made(world, "money")
    paid_days = [day for s in world.get("subscriptions", []) for day, _ in s["paid"]]
    first_paid = min((d for d in paid_days if d < START), default=None)
    for account in world["accounts"]:
        mine = sorted(
            (p for p in world["payments"] if p["account"] == account["id"]),
            key=lambda p: p["day"],
        )
        plans = [
            Entry(
                _decimal(-amount), booked=day, counterparty=s["who"], description=f"{s['who']} plan"
            )
            for s in world.get("subscriptions", [])
            if s["account"] == account["id"]
            for day, amount in s["paid"]
        ]
        recent = [e for e in plans if e.booked >= START]
        earlier = sorted((e for e in plans if e.booked < START), key=lambda e: e.booked)
        entries = sorted(
            [
                *(
                    Entry(
                        _decimal(p["amount"]),
                        booked=p["day"],
                        counterparty=p["who"],
                        description=p["says"],
                        ref=f"W-{p['id']}",
                    )
                    for p in mine
                ),
                *recent,
            ],
            key=lambda e: e.booked,
        )
        iban = fake_iban(int(account["last4"]))
        opening = account["balance"] - sum(_minor(e.amount) for e in entries)
        if first_paid is not None:
            # Every account gets the earlier statement, so a balance a month ago is known for all.
            with _on(instance, ADDED):
                _import(
                    instance,
                    login,
                    area_of[account["area"]],
                    Statement(
                        iban=iban,
                        id=f"W-{account['id']}-earlier",
                        start=first_paid,
                        end=_day_before(START),
                        opening=_decimal(opening - sum(_minor(e.amount) for e in earlier)),
                        entries=earlier,
                    ),
                    f"{account['id']}-earlier.xml",
                )
        statement = Statement(
            iban=iban,
            id=f"W-{account['id']}",
            start=START,
            end=world["today"],
            opening=_decimal(opening),
            entries=entries,
        )
        added = _import(
            instance, login, area_of[account["area"]], statement, f"{account['id']}.xml"
        )
        if account["kind"] != "everyday":
            with _on(instance, ADDED):
                _call_it(instance, login, iban, account)
        by_ref = dict(zip([e.ref for e in entries], added, strict=True))
        payments.update({p["id"]: by_ref[f"W-{p['id']}"] for p in mine})

    for hand in world["handAccounts"]:
        with _on(instance, hand["on"]):
            action = instance.net_worth.by_hand.add(
                login,
                area_of[hand["area"]],
                hand["name"],
                hand["kind"],
                "EUR",
                hand["value"],
                date.fromisoformat(hand["on"]),
                hand["put"],
                [Payee(rule_keys(hand["payee"], None)[0], hand["payee"])],
            )
            made_it = instance.assistant.action(action).result or {}
            instance.net_worth.record(
                login, int(made_it["item_id"]), ADDED, "EUR", _decimal(hand["put"])
            )

    for p in world["payments"]:
        item = payments[p["id"]]
        if p["paper"] in papers:
            paid = instance.reconciliation.paid_by(item)
            if not any(link.state == CONFIRMED for link, _ in paid.confirmed):
                instance.reconciliation.link(login, item, papers[p["paper"]])
