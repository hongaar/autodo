"""Money's part of the world: the bank accounts and their payments as imported statements, the
papers they pay, an open bill, an open invoice to a client, and Business filing VAT returns
(redesign-money). Synthetic only: IBANs are made at runtime with the bank code ``FAKE``.

The papers filed here are the ones Money needs to show a match; joining them with the Papers
part of the world is wave 2's work (docs/redesign/push.md, section 2).
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from autodo.core.archive.fields import FILE
from autodo.core.assistant.links import CONFIRMED
from autodo.core.objects import ObjectStore
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban

if TYPE_CHECKING:
    from autodo.instance import Instance

START = "2026-11-01"

PAPERS: dict[str, dict[str, Any]] = {
    "eneco": {"type": "invoice", "day": "2026-12-01", "who": "Eneco", "amount": "142.10"},
    "linde": {
        "type": "invoice",
        "day": "2026-11-12",
        "who": "Tandartspraktijk Linde",
        "amount": "86.40",
    },
    "vos": {
        "type": "invoice",
        "day": "2026-12-01",
        "who": "Studio Vos",
        "amount": "1210.00",
        "vat": ("sales", 100000, 21000),
    },
    "kantoor": {
        "type": "receipt",
        "day": "2026-12-08",
        "who": "Kantoorhal",
        "amount": "64.90",
        "vat": ("purchase", 5364, 1126),
    },
}
"""The papers the payments pay, and the open bill ``linde``, by the world's paper ids."""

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


def _file(instance: Instance, login: str, scope_id: int, title: str, paper: dict[str, Any]) -> int:
    """File a synthetic PDF as ``login`` through ``archive.file``; its item id."""
    source = instance.scopes.add_item(f"user:{login}", scope_id, "note", title, "user")
    data = f"%PDF-1.4 synthetic world paper: {title}".encode()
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
    instance.scopes.set_modules(login, area_of["business"], False, ["vat"])

    titles = {p["id"]: p["title"] for p in world["papers"]}
    papers: dict[str, int] = {}
    for key, paper in PAPERS.items():
        scope = area_of["business"] if "vat" in paper else area_of["household"]
        papers[key] = _file(instance, login, scope, titles.get(key, key), paper)
    _file(instance, login, area_of["business"], OWED["title"], OWED)

    payments: dict[str, int] = {}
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
        if p["card"] is not None:
            instance.chat.raise_question(
                area_of["household"],
                f"Was {p['who']}, {p['says']}, for home or for the business?",
                item,
            )
