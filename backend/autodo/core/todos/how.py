"""The ``todo.how`` workload: steps for a todo that has none, written when its card is opened
(TDO-012). Nothing here calls a model or a store; the Today service does."""

from __future__ import annotations

from datetime import date
from typing import Any

from autodo.core.llm.workloads import Workload, confidence_schema
from autodo.core.todos.rules import ACTION_INSTRUCTIONS, STEPS_SCHEMA, WRITTEN_ACTIONS_SCHEMA

TODO_HOW = Workload(
    name="todo.how",
    description="Writes 1 to 5 steps that say how to get a todo done.",
    instructions=(
        "Someone has this todo. Write 1 to 5 short, concrete steps that say how to get it done: "
        "where to go, what to open, fill in or bring, and by when. Use what the mail it follows "
        "up says (links, dates, references, who to answer) and the area's facts and rules in "
        "scope_context; a rule about how this person does such things comes first. Never tell "
        "them to let someone else pay, sign or send on their behalf. Do not invent facts the "
        "input does not give: where something is unknown, say where to look it up. "
        + ACTION_INSTRUCTIONS.strip()
    ),
    input_schema={
        "type": "object",
        "properties": {
            "todo": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "due": {"type": "string"},
                    "explanation": {"type": "string"},
                },
                "required": ["title", "due", "explanation"],
            },
            "mail": {"type": ["object", "null"]},
            "scope_context": {"type": "string"},
        },
        "required": ["todo", "mail", "scope_context"],
    },
    output_schema=confidence_schema(
        {"steps": STEPS_SCHEMA, "actions": WRITTEN_ACTIONS_SCHEMA}, ["steps"]
    ),
    context_tokens=2000,
    writes_for_people=True,
)


def how_input(
    title: str,
    due: date | None,
    explanation: str | None,
    mail: dict[str, Any] | None,
    scope_context: str,
) -> dict[str, Any]:
    """What ``todo.how`` is told: the todo, the mail with its links by number if any (MTR-046),
    the area."""
    return {
        "todo": {
            "title": title,
            "due": due.isoformat() if due else "",
            "explanation": explanation or "",
        },
        "mail": mail,
        "scope_context": scope_context,
    }
