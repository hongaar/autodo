"""Today's part of the world (change ``redesign-today``): each card of the world as the todo or
the question behind it, made once, the way the assistant makes them. A todo follows the mail and
papers the world gives its card, so the opened card links to them, and goes with its event; a
question asks about the payment of its card."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.assistant.links import CONFIRMED
from autodo.core.todos.rules import FOLLOWS_UP, LEAD_MAX
from autodo.events import TODO_LINK
from autodo.ports.assistant import ASSISTANT
from tools.world.parts import Place, made

if TYPE_CHECKING:
    from autodo.instance import Instance

REASON = "From the synthetic world."


def _details(card: dict[str, Any]) -> dict[str, Any]:
    draft = next((value for key, value in card["copy"] if key == "Draft"), None)
    found: dict[str, Any] = {
        "why": card["why"] or None,
        "explanation": card["body"] or None,
        "steps": card["steps"] or None,
        "link": card["go"],
        "copy": [{"label": k, "value": v} for k, v in card["copy"] if k != "Draft"] or None,
        "draft": draft,
        "draft_to": card.get("draftTo") if draft else None,
        "done_words": card["doneLabel"],
        "open_words": card["detailLabel"] if card["detailed"] else None,
    }
    return {k: v for k, v in found.items() if v}


def _of_card(world: dict[str, Any], card: str) -> list[int]:
    """The items the world gives a card: its mail, its papers and its payments."""
    found: list[int] = []
    places: tuple[tuple[str, Place], ...] = (
        ("mail", "mail"),
        ("papers", "papers"),
        ("payments", "money"),
    )
    for kind, place in places:
        ids = made(world, place)
        found += [ids[x["id"]] for x in world[kind] if x["card"] == card and x["id"] in ids]
    return found


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    areas = {a["key"]: a["name"] for a in world["areas"]}
    scopes = {s.name: s.id for s in instance.scopes.areas()}
    today = instance.clock().date()
    at = instance.attribution(f"user:{login}")
    for card in world["cards"]:
        if card["area"] is None:
            continue
        scope = scopes[areas[card["area"]]]
        items = _of_card(world, card["id"])
        if card["kind"] == "question":
            about = items[0] if items else None
            instance.chat.raise_question(scope, card["title"], about, answers=card["answers"])
            continue
        inputs: dict[str, Any] = {"title": card["title"], "details": _details(card)}
        if any(m["card"] == card["id"] for m in world["mail"]):
            inputs["source"] = "mail.extract_actions"
        if card["due"]:
            due = date.fromisoformat(card["due"])
            inputs["due"] = card["due"]
            inputs["lead_days"] = min(LEAD_MAX, max(7, (due - today).days))
            if card.get("later"):
                inputs["lead_days"] = (due - date.fromisoformat(card["later"])).days
        done = instance.assistant.request("todo.create", scope, inputs, REASON, actor=ASSISTANT)
        if done.result is None:
            raise RuntimeError(f"the world's card {card['title']} was not made: {done.error}")
        todo = int(done.result["todo_id"])
        with instance.store.session() as session:
            for item in items:
                session.add_link(todo, item, FOLLOWS_UP, 1000, CONFIRMED, at)
            for event in world.get("events", []):
                if event.get("card") == card["id"]:
                    item = made(world, "calendar")[event["id"]]
                    session.add_link(item, todo, TODO_LINK, 1000, CONFIRMED, at)
