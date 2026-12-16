"""The ``memory.summarise`` workload: an area's facts and rules in short (MEM-015, SCP-018).

Pure: which items a summary is made from, when one is needed, whether one is still current,
and how a long answer is cut. The scope service loads, calls the gateway and stores.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from autodo.core.llm.workloads import Workload, confidence_schema
from autodo.core.scopes.context import tokens

SUMMARY_MAX = 2000
"""The most characters a summary holds."""
SUMMARY_FROM_TOKENS = 1000
"""Above this many tokens of facts and rules, an area gets a summary."""

MEMORY_SUMMARISE = Workload(
    name="memory.summarise",
    description=(
        "Writes a short summary of an area's facts and rules, used when they no longer all fit "
        "what may be sent to a model."
    ),
    instructions=(
        "Summarise what is known about this area in at most 2000 characters: its facts and its "
        "rules, as plain sentences. Keep names, dates, amounts and standing instructions that "
        "matter for handling mail, papers and payments; drop repetition. Add nothing that is not "
        "in the facts and rules."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "charter": {"type": "string"},
            "facts": {"type": "array", "items": {"type": "string"}},
            "rules": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["charter", "facts", "rules"],
        "additionalProperties": False,
    },
    output_schema=confidence_schema({"summary": {"type": "string"}}, ["summary"]),
    context_tokens=8000,
    writes_for_people=True,
)


@dataclass(frozen=True, slots=True)
class Known:
    """A fact or rule a summary may be made from: non-sensitive, of the area, for every workload."""

    item_id: int
    text: str
    is_rule: bool
    updated_at: datetime


def needed(items: Iterable[Known]) -> bool:
    """Whether these items take more than :data:`SUMMARY_FROM_TOKENS` (MEM-015)."""
    return tokens("\n".join(f"- {k.text}" for k in items)) > SUMMARY_FROM_TOKENS


def current(item_ids: tuple[int, ...], made_at: datetime, items: Iterable[Known]) -> bool:
    """A summary is current while each of its items is still there, unchanged (SCP-018)."""
    by_id = {k.item_id: k for k in items}
    return all(i in by_id and by_id[i].updated_at <= made_at for i in item_ids)


def same_items(item_ids: tuple[int, ...], items: Iterable[Known]) -> bool:
    """Whether a summary was made from exactly these items (MEM-015.c)."""
    return set(item_ids) == {k.item_id for k in items}


def cut(text: str) -> str:
    """At most :data:`SUMMARY_MAX` characters, ending at the last full sentence within it."""
    text = " ".join(text.split())
    if len(text) <= SUMMARY_MAX:
        return text
    head = text[:SUMMARY_MAX]
    end = max(head.rfind(". "), head.rfind("! "), head.rfind("? "))
    return head[: end + 1] if end > 0 else head.rstrip()
