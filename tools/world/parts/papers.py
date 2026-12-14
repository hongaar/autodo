"""The world's papers: its folders in each area, and each paper filed once through ``archive.file``
with what the prototype says was read in it and why it was put there (ARC-017 to ARC-021).

A paper that came as a mail's attachment is filed from that mail, so the mail shows it. A paper the
receipt says autodo filed on its own is filed by the assistant with the receipt's reason; the rest
are filed by the user. The files are one-page synthetic PDFs built here (constitution P2). Filing
runs the archive's own tool with the world's fields, so no model is asked.
"""

from __future__ import annotations

import re
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.archive.fields import FILE, fields_dict
from autodo.core.archive.folders import Tree
from autodo.core.objects import ObjectStore
from autodo.ports.archive import DocumentFields
from autodo.ports.assistant import ASSISTANT
from autodo.ports.inbox import InboxState
from tools.world.parts import inbox, made

if TYPE_CHECKING:
    from autodo.instance import Instance

PDF = "application/pdf"
SOURCE_KIND = "file"
BOOKS: dict[str, dict[str, Any]] = {
    "vos": {"type": "invoice", "vat": ("sales", 100000, 21000)},
    "kantoor": {"type": "receipt", "vat": ("purchase", 5364, 1126)},
}
"""What Money reads in a paper beyond the prototype's facts: its type and its VAT lines."""


def _pdf(*lines: str) -> bytes:
    from tests.fixtures.synthetic.pdf import pdf

    return pdf(*(line.replace("€", "EUR") for line in lines))


def _amount(text: str) -> str:
    """``€ 1.210,00`` → ``1210.00``; empty when it is not an amount."""
    found = re.search(r"(\d[\d.]*,\d\d)", text)
    return found[1].replace(".", "").replace(",", ".") if found else ""


def _folder(instance: Instance, login: str, area: int, names: list[str]) -> None:
    """The world's folders, as filing would have made them over the years (ARC-023)."""
    at = instance.attribution(f"user:{login}")
    with instance.store.session() as session:
        parent: int | None = None
        for name in names:
            found = Tree(session.folders(area), {}).sibling(parent, name)
            parent = (
                found if found is not None else session.add_folder(area, parent, name, None, at)
            )


def _vat(found: tuple[str, int, int]) -> dict[str, Any]:
    direction, net, vat = found
    return {
        "direction": direction,
        "lines": [{"rate_bp": 2100, "kind": "domestic", "net": net, "vat": vat}],
    }


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    areas = {a.name: a.id for a in instance.scopes.areas()}
    by_key = {a["key"]: areas[a["name"]] for a in world["areas"] if a["name"] in areas}
    mails = made(world, "mail")
    papers = made(world, "papers")
    attached = {
        a["paper"]: (mails[m["id"]], a["name"])
        for m in world["mail"]
        for a in m["attachments"]
        if a["paper"] is not None
    }
    own = {
        line["paper"]: line["reason"]
        for line in world["receipt"]
        if line.get("paper") and line["how"] == "own"
    }
    unsure = inbox.checks(world)
    for folder in world["folders"]:
        for key in by_key.values():
            _folder(instance, login, key, [folder["name"]])
    objects = ObjectStore(instance.backend, instance.keys)
    for paper in world["papers"]:
        area = by_key[paper["area"]]
        _folder(instance, login, area, [paper["folder"], paper["sub"]])
        facts = dict(paper["facts"])
        data = _pdf(paper["title"], *(f"{k}: {v}" for k, v in paper["facts"]))
        if paper["id"] in attached:
            source, name = attached[paper["id"]]
        elif paper["id"] in unsure:
            source, name = (
                inbox.record(instance, area, unsure[paper["id"]]),
                unsure[paper["id"]]["name"],
            )
        else:
            name = f"{paper['id']}.pdf"
            at = instance.attribution(f"user:{login}")
            with instance.store.session() as session:
                source = session.add_item(area, SOURCE_KIND, name, "upload", f"user:{login}", at)
        amount = _amount(facts.get("Amount", ""))
        books = BOOKS.get(paper["id"], {})
        fields = DocumentFields(
            books.get("type", "invoice" if amount else "letter"),
            paper["title"],
            date.fromisoformat(paper["day"]),
            facts.get("Who") or facts.get("To"),
        )
        inputs: dict[str, Any] = {
            "source_item": source,
            "file_key": name,
            "filename": name,
            "mime": PDF,
            "object_sha": objects.put(data),
            "size": len(data),
            "fields": {
                **fields_dict(fields),
                "amount": amount,
                "currency": "EUR" if amount else "",
            },
            "folder": f"{paper['folder']} / {paper['sub']}",
        }
        if "vat" in books:
            inputs["vat"] = _vat(books["vat"])
        if paper["id"] in own:
            reason, actor = own[paper["id"]], ASSISTANT
        else:
            reason, actor = paper["why"], f"user:{login}"
        done = instance.assistant.request(FILE, area, inputs, reason, actor=actor)
        if done.result is None:
            raise RuntimeError(f"the world's paper {paper['title']} was not filed: {done.error}")
        papers[paper["id"]] = int(done.result["document_id"])
        if paper["id"] in unsure:
            with instance.store.session() as session:
                session.set_inbox_state(source, InboxState.FILED, None, done.action_id)
