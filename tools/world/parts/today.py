"""Today's part of the world (change ``redesign-today``): each card of the world as the todo or
the question behind it, made the way the assistant makes them. A card with a problem needs a
real failing connection and is left to the mocks."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.todos.rules import LEAD_MAX
from autodo.ports.assistant import ASSISTANT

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


def seed(instance: Instance, world: dict[str, Any]) -> None:
    areas = {a["key"]: a["name"] for a in world["areas"]}
    scopes = {s.name: s.id for s in instance.scopes.areas()}
    today = instance.clock().date()
    for card in world["cards"]:
        if card["area"] is None or card["kind"] == "failure":
            continue
        scope = scopes[areas[card["area"]]]
        if card["kind"] == "question":
            instance.chat.raise_question(scope, card["title"], answers=card["answers"])
            continue
        inputs: dict[str, Any] = {"title": card["title"], "details": _details(card)}
        if card["due"]:
            due = date.fromisoformat(card["due"])
            inputs["due"] = card["due"]
            inputs["lead_days"] = min(LEAD_MAX, max(7, (due - today).days))
        instance.assistant.request("todo.create", scope, inputs, REASON, actor=ASSISTANT)
