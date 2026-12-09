"""The people and things of the world with what autodo knows about them (Find, SRH-015)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from autodo.instance import Instance


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    areas = {a.name: a.id for a in instance.scopes.areas()}
    names = {a["key"]: a["name"] for a in world["areas"]}
    for subject in world["subjects"]:
        made = instance.subjects.create(
            f"user:{login}", areas[names[subject["area"]]], subject["name"], subject["kind"]
        )
        if made is None:
            raise RuntimeError(f"the subject {subject['name']} was not made")
        for fact in subject["facts"]:
            instance.subjects.add_fact(login, made, fact["text"], sensitive=fact["sensitive"])
