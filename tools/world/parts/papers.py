"""The world's papers: its folders in each area, and each paper filed through ``archive.file`` with
what the prototype says was read in it and why it was put there (ARC-017 to ARC-021).

The files are one-page synthetic PDFs built here (constitution P2). Filing runs the archive's own
tool with the world's fields, so no model is asked.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from autodo.core.archive.fields import FILE, fields_dict
from autodo.ports.archive import DocumentFields

if TYPE_CHECKING:
    from autodo.instance import Instance

PDF = "application/pdf"
SOURCE_KIND = "file"


def _pdf(*lines: str) -> bytes:
    from tests.fixtures.synthetic.pdf import pdf

    return pdf(*(line.replace("€", "EUR") for line in lines))


def _amount(text: str) -> str:
    """``€ 1.210,00`` → ``1210.00``; empty when it is not an amount."""
    found = re.search(r"(\d[\d.]*,\d\d)", text)
    return found[1].replace(".", "").replace(",", ".") if found else ""


def _folder(instance: Instance, login: str, area: int, names: list[str]) -> None:
    archive = instance.archive
    parent: int | None = None
    for name in names:
        found = archive.tree(area).sibling(parent, name)
        parent = found if found is not None else archive.create_folder(login, area, parent, name)


def seed(instance: Instance, world: dict[str, Any]) -> None:
    from datetime import date

    from autodo.core.objects import ObjectStore

    login = world["user"]["login"]
    areas = {a.name: a.id for a in instance.scopes.areas()}
    by_key = {a["key"]: areas[a["name"]] for a in world["areas"] if a["name"] in areas}
    for folder in world["folders"]:
        for key in by_key.values():
            _folder(instance, login, key, [folder["name"]])
    objects = ObjectStore(instance.backend, instance.keys)
    for paper in world["papers"]:
        area = by_key[paper["area"]]
        _folder(instance, login, area, [paper["folder"], paper["sub"]])
        facts = dict(paper["facts"])
        name = f"{paper['id']}.pdf"
        data = _pdf(paper["title"], *(f"{k}: {v}" for k, v in paper["facts"]))
        at = instance.attribution(f"user:{login}")
        with instance.store.session() as session:
            source = session.add_item(area, SOURCE_KIND, name, "upload", f"user:{login}", at)
        amount = _amount(facts.get("Amount", ""))
        fields = DocumentFields(
            "invoice" if amount else "letter",
            paper["title"],
            date.fromisoformat(paper["day"]),
            facts.get("Who") or facts.get("To"),
        )
        inputs = {
            "source_item": source,
            "file_key": "file",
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
        instance.assistant.request(FILE, area, inputs, paper["why"], actor=f"user:{login}")
