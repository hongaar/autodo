"""The ``memory.update`` workload and its proposals (MEM-005, MEM-007, design D6)."""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from autodo.core.llm.workloads import (
    PER_MILLE,
    Workload,
    confidence_schema,
)
from autodo.core.memory.items import TEXT_MAX
from autodo.core.scopes.names import CHARTER_MAX
from autodo.ports.scopes import Episode, Outcome, Proposal

EPISODES_PER_RUN = 50
ADD_FACT, CHANGE_FACT, REMOVE_FACT = "add_fact", "change_fact", "remove_fact"
ADD_RULE, CHANGE_RULE, REMOVE_RULE = "add_rule", "change_rule", "remove_rule"
CHANGE_CHARTER = "change_charter"
OPS = (ADD_FACT, CHANGE_FACT, REMOVE_FACT, ADD_RULE, CHANGE_RULE, REMOVE_RULE, CHANGE_CHARTER)
FACT_OPS = (ADD_FACT, CHANGE_FACT, REMOVE_FACT)
RULE_OPS = (ADD_RULE, CHANGE_RULE, REMOVE_RULE)
TARGETED = (CHANGE_FACT, REMOVE_FACT, CHANGE_RULE, REMOVE_RULE)
PATTERNS = (ADD_RULE, CHANGE_RULE)
"""A standing rule needs a pattern: episodes about at least this many different things
(MEM-016)."""
PATTERN_THINGS = 2
AREA_QUESTION = "which area this mail is for: "
"""How an episode about an answered area question starts (MTR-035, MEM-017)."""
WITH_TEXT = (ADD_FACT, CHANGE_FACT, ADD_RULE, CHANGE_RULE, CHANGE_CHARTER)

_PROPOSAL: Final[dict[str, Any]] = {
    "op": {"enum": list(OPS)},
    "target_id": {"type": ["integer", "null"]},
    "text": {"type": ["string", "null"]},
    "reason": {"type": "string"},
    "episode_ids": {"type": "array", "items": {"type": "integer"}},
    "sure": {"type": "boolean"},
    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
}


def _answer(required: list[str]) -> dict[str, Any]:
    item = {"type": "object", "properties": _PROPOSAL, "required": required}
    return confidence_schema({"proposals": {"type": "array", "items": item}}, ["proposals"])


MEMORY_UPDATE = Workload(
    name="memory.update",
    description=(
        "Proposes changes to a scope's facts, rules and charter from what happened recently "
        "(corrections, approvals, rejections)."
    ),
    instructions=(
        "You keep a scope's memory current. Given its context, its facts and rules with their "
        "ids, and recent episodes, propose only changes the episodes support: add, change or "
        "remove a fact; add, change or remove a rule; or change the charter. Give each "
        "proposal a reason and the ids of the episodes it rests on. Propose nothing when "
        "nothing needs to change, and nothing that an episode says is already learned, unless "
        "several episodes together show something wider. A new or changed rule needs at least two "
        "episodes about different things that point the same way; an approval and a "
        "rejection do not. Ask the person nothing you doubt: when the episodes point different "
        "ways, or you would have to say that a change is not certain yet, leave the proposal out. "
        "`sure` says whether every episode of a proposal supports it and none speaks against it. "
        "The person reads each text and its reason on a card, without the episodes beside it. "
        "An answer to which area a mail is for says only where such mail belongs, never whether "
        "the person needs it or wants to read it: the only rule it supports names that area. "
        "Write a fact or rule as one short sentence in everyday words. Start a rule with what "
        "you, the assistant, do. Keep why out of the text; that is the "
        "reason. Name the sender or thing the way the person knows it. Write the "
        "reason to the person as `you`: what they did, and with which mail or paper, by its "
        "title. Never write an id, the name of a category, "
        "tool or workload, or a technical term "
        "without saying what it means."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "context": {"type": "string"},
            "charter": {"type": "string"},
            "facts": {"type": "array"},
            "rules": {"type": "array"},
            "episodes": {"type": "array"},
            "older_episodes": {"type": "integer"},
        },
        "required": ["context", "charter", "facts", "rules", "episodes", "older_episodes"],
        "additionalProperties": False,
    },
    output_schema=_answer(["op", "reason", "episode_ids", "sure", "confidence"]),
    accepts=_answer(["op", "reason", "episode_ids"]),
    examples={
        "en": (
            "Example of a rule: `I put newsletters from Example Shop away without showing them to "
            "you.` A rule from answers about the area: `I put receipts from Example Shop in "
            "Household.` A reason: `You put the mail “Spring sale” away.`"
        ),
        "nl": (
            "Example of a rule: `Ik berg nieuwsbrieven van Example Shop op zonder ze aan je te "
            "laten zien.` A rule from answers about the area: `Ik zet bonnen van Example Shop bij "
            "Huishouden.` A reason: `Je hebt de mail “Voorjaarsactie” opgeborgen.`"
        ),
    },
    context_tokens=6000,
    writes_for_people=True,
)


@dataclass(frozen=True, slots=True)
class Proposed:
    op: str
    target_id: int | None
    text: str
    reason: str
    episode_ids: tuple[int, ...]
    confidence_pm: int


def episode_input(episodes: list[Episode]) -> tuple[list[dict[str, Any]], int]:
    """The newest :data:`EPISODES_PER_RUN` episodes as input, and how many older were left out."""
    newest = episodes[-EPISODES_PER_RUN:]
    rows = [{"id": e.id, "what": e.what, "why": e.why, "outcome": e.outcome.value} for e in newest]
    return rows, len(episodes) - len(newest)


def is_area_answer(episode: Episode) -> bool:
    return episode.what.startswith(AREA_QUESTION)


def to_learn_from(episodes: list[Episode]) -> list[Episode]:
    """The episodes that teach something: a dropped area question does not (MEM-017)."""
    return [e for e in episodes if not (is_area_answer(e) and e.outcome is Outcome.IGNORED)]


_OTHER_LANGUAGE: Final[dict[str, frozenset[str]]] = {
    "en": frozenset({"ik", "je", "jij", "jouw"}),
    "nl": frozenset({"i", "you", "your"}),
}
"""How a rule or reason starts when it was begun in the other language (LNG-015)."""


def begun_in_other_language(output: Mapping[str, Any], language: str) -> bool:
    """Whether a rule or a reason starts in the other language, whatever language the answer
    names: ``I put meldingen opgeborgen`` (LNG-015)."""
    other = _OTHER_LANGUAGE.get(language, frozenset())
    texts: list[str] = []
    for item in output.get("proposals", []):
        texts.append(str(item.get("reason") or ""))
        if item.get("op") in PATTERNS:
            texts.append(str(item.get("text") or ""))
    starts = (re.match(r"\W*(\w+)", text) for text in texts)
    return any(m is not None and m[1].casefold() in other for m in starts)


def _things(ids: Collection[int], episodes: Mapping[int, int | None]) -> int:
    """How many different things episodes are about; one without an item counts as its own."""
    return len({("item", item) if (item := episodes[i]) is not None else ("", i) for i in ids})


def parse_proposals(
    output: dict[str, Any],
    facts: Collection[int],
    rules: Collection[int],
    episodes: Mapping[int, int | None],
    area: str = "",
    area_answers: Collection[int] = (),
    threshold_pm: int = 0,
) -> tuple[list[Proposed], int]:
    """Valid proposals, and how many were dropped (design D6). ``episodes``: the item of each.

    ``area_answers`` are the episodes that answer which area a mail is for. They count only for a
    rule that names ``area`` (MEM-017). A proposal the model doubts, or is less sure of than
    ``threshold_pm``, is not asked (MEM-018).
    """
    kept: list[Proposed] = []
    dropped = 0
    overall = output.get("confidence", 0)
    for raw in output.get("proposals", []):
        item: dict[str, Any] = raw
        op = str(item.get("op"))
        target = item.get("target_id")
        text = " ".join(str(item.get("text") or "").split())
        if op == CHANGE_CHARTER:
            text = str(item.get("text") or "").strip()
        ids = tuple(int(i) for i in item.get("episode_ids", []))
        names_area = bool(area) and area.casefold() in text.casefold()
        support = ids if names_area else tuple(i for i in ids if i not in area_answers)
        confidence_pm = round(float(item.get("confidence", overall)) * PER_MILLE)
        targets = facts if op in FACT_OPS else rules
        valid = (
            op in OPS
            and item.get("sure") is not False
            and confidence_pm >= threshold_pm
            and bool(ids)
            and all(i in episodes for i in ids)
            and (op not in PATTERNS or _things(support, episodes) >= PATTERN_THINGS)
            and (op not in TARGETED or (isinstance(target, int) and target in targets))
            and (op not in WITH_TEXT or bool(text))
            and len(text) <= (CHARTER_MAX if op == CHANGE_CHARTER else TEXT_MAX)
        )
        if not valid:
            dropped += 1
            continue
        kept.append(
            Proposed(
                op,
                target if op in TARGETED else None,
                text,
                str(item.get("reason", "")).strip(),
                ids,
                confidence_pm,
            )
        )
    return kept, dropped


def stale(
    proposal: Proposal,
    changed_at: Mapping[int, datetime],
    charter_version: int,
) -> bool:
    """Whether the target was deleted or changed since the proposal was made (MEM-007.c).

    ``changed_at`` holds the last change of every live fact and rule of the scope.
    """
    if proposal.op == CHANGE_CHARTER:
        return charter_version != proposal.base_charter_version
    if proposal.target_item_id is None:
        return False
    at = changed_at.get(proposal.target_item_id)
    return at is None or at > proposal.created_at
