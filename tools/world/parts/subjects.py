"""The people and things of the world with what autodo knows about them, and the mail, papers and
payments about them (Find, SRH-015). Runs after the parts that make those items."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from autodo.core.assistant.links import ABOUT, CONFIRMED

if TYPE_CHECKING:
    from autodo.instance import Instance

LINKED = ("mail", "document", "transaction")


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    areas = {a.name: a.id for a in instance.scopes.areas()}
    names = {a["key"]: a["name"] for a in world["areas"]}
    by = instance.attribution(f"user:{login}")
    for subject in world["subjects"]:
        made = instance.subjects.create(
            f"user:{login}", areas[names[subject["area"]]], subject["name"], subject["kind"]
        )
        if made is None:
            raise RuntimeError(f"the subject {subject['name']} was not made")
        for fact in subject["facts"]:
            instance.subjects.add_fact(login, made, fact["text"], sensitive=fact["sensitive"])
        about = {
            hit.item_id
            for kind in LINKED
            for hit in instance.search.search(f'"{subject["name"]}"', kind=kind, limit=50).hits
        }
        with instance.store.session() as session:
            for item_id in sorted(about):
                session.add_link(item_id, made, ABOUT, 1000, CONFIRMED, by)
