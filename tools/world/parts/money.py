"""Money's part of the world: the bank accounts and their payments as imported statements, each
matched to the paper the Papers part filed for it, an open invoice to a client, and Business
filing VAT returns (redesign-money). Synthetic only: IBANs are made at runtime with the bank code
``FAKE``. The question a payment's card asks is raised by the Today part.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from autodo.core.archive.fields import FILE
from autodo.core.assistant.links import CONFIRMED
from autodo.core.objects import ObjectStore
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tests.fixtures.synthetic.pdf import pdf
from tools.world.parts import made

if TYPE_CHECKING:
    from autodo.instance import Instance

START = "2026-11-01"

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


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    areas = {a.name: a.id for a in instance.scopes.areas()}
    area_of = {a["key"]: areas[a["name"]] for a in world["areas"]}
    instance.assistant  # noqa: B018 -- declares the modules, vat among them
    instance.scopes.set_modules(login, area_of["business"], ["vat"])

    papers = made(world, "papers")
    file_paper(instance, login, area_of["business"], OWED["title"], OWED)

    payments = made(world, "money")
    for account in world["accounts"]:
        mine = sorted(
            (p for p in world["payments"] if p["account"] == account["id"]),
            key=lambda p: p["day"],
        )
        entries = [
            Entry(
                _decimal(p["amount"]),
                booked=p["day"],
                counterparty=p["who"],
                description=p["says"],
                ref=f"W-{p['id']}",
            )
            for p in mine
        ]
        opening = account["balance"] - sum(p["amount"] for p in mine)
        statement = Statement(
            iban=fake_iban(int(account["last4"])),
            id=f"W-{account['id']}",
            start=START,
            end=world["today"],
            opening=_decimal(opening),
            entries=entries,
        )
        done = instance.ledger.upload(
            login, area_of[account["area"]], f"{account['id']}.xml", camt053(statement)
        )
        result = instance.assistant.action(done.action_id).result if done.action_id else None
        found: list[Any] = list((result or {}).get("added") or [])
        added = [int(i) for i in found]
        payments.update({p["id"]: item for p, item in zip(mine, added, strict=True)})

    for p in world["payments"]:
        item = payments[p["id"]]
        if p["paper"] in papers:
            paid = instance.reconciliation.paid_by(item)
            if not any(link.state == CONFIRMED for link, _ in paid.confirmed):
                instance.reconciliation.link(login, item, papers[p["paper"]])
