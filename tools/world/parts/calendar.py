"""The Calendar's part of the world (change ``calendar-events``): each event of the world, made
the way a workload makes it, following up its mail or paper, in the instance's time zone; a stay
with its last day and what to have at hand (change ``mail-cards``)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from autodo.ports.assistant import ASSISTANT
from autodo.settings.region import TIME_ZONE_SETTING
from tools.world.parts import made

if TYPE_CHECKING:
    from autodo.instance import Instance

REASON = "From the synthetic world."
ZONE = "Europe/Amsterdam"


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    instance.setting_store.set(login, TIME_ZONE_SETTING, ZONE)
    areas = {a["key"]: a["name"] for a in world["areas"]}
    scopes = {s.name: s.id for s in instance.scopes.areas()}
    mail, papers = made(world, "mail"), made(world, "papers")
    for event in world.get("events", []):
        inputs: dict[str, Any] = {
            "title": event["title"],
            "day": event["day"],
            "state": event["state"],
            "source": "mail.extract_actions" if event["mail"] else "user",
        }
        if event["start"]:
            inputs |= {"start": event["start"], "end": event["end"]}
        if event["place"]:
            inputs["place"] = event["place"]
        if event.get("last_day"):
            inputs["last_day"] = event["last_day"]
        at_hand: dict[str, Any] = event.get("at_hand") or {}
        given: dict[str, Any] = {
            "note": at_hand.get("note"),
            "copy": at_hand.get("copy_values"),
            "link": at_hand.get("link"),
            "link_label": at_hand.get("link_label"),
        }
        inputs |= {k: v for k, v in given.items() if v}
        source = mail.get(event["mail"] or "") or papers.get(event["paper"] or "")
        if source is not None:
            inputs["follows_up"] = source
        scope = scopes[areas[event["area"]]]
        done = instance.assistant.request("event.create", scope, inputs, REASON, actor=ASSISTANT)
        if done.result is None:
            raise RuntimeError(f"the world's event {event['title']} was not made: {done.error}")
        made(world, "calendar")[event["id"]] = int(done.result["event_id"])
