"""The ``chat.respond`` workload and the tool loop's limits (CHT-002, CHT-003, CHT-015, design D7).

Tool use rides on structured output: the request lists the tools, and the answer lists the
calls. Core runs them, so every provider the gateway supports can chat.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from copy import deepcopy
from typing import Any, cast

from autodo.core.llm.workloads import (
    Workload,
    confidence_schema,
)

MAX_REQUESTS = 4
STOPPED = "The assistant stopped here: it reached the limit of 4 requests for one message."
MAX_MESSAGE = 4000
SUBJECTS_HEADING = "Subjects you know (name, kind, area, id):"
SUBJECT_ID = re.compile(r"\bsubject (\d+)\)")
"""How the context names a subject's id (``- Eneco (supplier, Household, subject 7)``)."""

CHAT_RESPOND = Workload(
    name="chat.respond",
    description=(
        "Answers a user's chat message in a scope, using read tools and, within autonomy, "
        "acting tools."
    ),
    instructions=(
        "You are a personal admin assistant. Answer the user's last message using the scope's "
        "context and the conversation. You may call the listed tools; no other tools exist. "
        "Give each call as "
        '{"tool": name, "input": {...}} in tool_calls. Results of read tools come back in '
        "tool_results in the next request. Acting tools follow the user's autonomy settings and "
        "may only be proposed. Give a short reply in reply. Leave tool_calls empty when done. "
        "The context lists the subjects you know with their ids; use those ids in tool calls, "
        "and find others with subject.find. Names may appear as placeholders such as [CAR_1]: "
        "use them as the names they stand for. "
        "Write the reply in plain, everyday language for someone who is not technical: refer "
        "to things by their names, and never mention tool names, ids or placeholders. "
        "When what you can see does not answer the question, say so plainly in reply and set "
        "known to false, rather than guess. "
        "List in sources the ids of the items from the context or the tool results that your "
        "reply is based on."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "context": {"type": "string"},
            "messages": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"role": {"type": "string"}, "text": {"type": "string"}},
                    "required": ["role", "text"],
                },
            },
            "tools": {"type": "array", "items": {"type": "object"}},
            "tool_results": {"type": "array", "items": {"type": "object"}},
        },
        "required": ["context", "messages", "tools", "tool_results"],
    },
    output_schema=confidence_schema(
        {
            "reply": {"type": "string"},
            "tool_calls": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"tool": {"type": "string"}, "input": {"type": "object"}},
                    "required": ["tool", "input"],
                },
            },
            "known": {"type": "boolean"},
            "sources": {"type": "array", "items": {"type": "integer"}, "maxItems": 20},
        },
        ["reply", "tool_calls"],
    ),
    context_tokens=8000,
    tools=True,
    eval_fields=("tool_calls",),
    writes_for_people=True,
)


def answer_schema(offered: Iterable[str]) -> dict[str, Any]:
    """The answer's schema with only the offered tools as tool names (CHT-026)."""
    schema = deepcopy(CHAT_RESPOND.output_schema)
    call = schema["properties"]["tool_calls"]["items"]
    call["properties"]["tool"]["enum"] = sorted(offered)
    return schema


def not_offered(name: str, offered: Iterable[str]) -> str:
    """What the model is told when it calls a tool it was not offered (CHT-026)."""
    return f"there is no tool {name}; the only tools are {', '.join(sorted(offered))}"


def seen_ids(context: str, results: list[dict[str, Any]]) -> set[int]:
    """The item ids an answer saw: the subjects in its context and every ``id`` in its tool
    results (CHT-018, design D3)."""
    found = {int(m) for m in SUBJECT_ID.findall(context)}

    def walk(value: object) -> None:
        if isinstance(value, dict):
            for key, inner in cast("dict[str, object]", value).items():
                if key == "id" and isinstance(inner, int) and not isinstance(inner, bool):
                    found.add(inner)
                else:
                    walk(inner)
        elif isinstance(value, list):
            for inner in cast("list[object]", value):
                walk(inner)

    walk(results)
    return found


def checked_sources(named: object, seen: set[int]) -> list[int]:
    """The ids an answer named that it saw, in its order, each once (CHT-018)."""
    if not isinstance(named, list):
        return []
    found: list[int] = []
    for value in cast("list[object]", named):
        known = isinstance(value, int) and not isinstance(value, bool) and value in seen
        if known and value not in found:
            found.append(cast("int", value))
    return found
