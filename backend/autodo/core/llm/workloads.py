"""Workload declarations (LLM-001) and the shared AI settings they run under (LLM-020)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Any

from autodo.core.tuning import Tunable


class Thinking(StrEnum):
    """Whether the model may think before it answers (LLM-017)."""

    OFF = "off"
    ON = "on"


PER_MILLE = 1000
DEFAULT_THRESHOLD_PM = 700
"""Below this confidence an answer is marked ``low confidence`` (LLM-015)."""


class SettingRejected(Exception):
    """An AI setting a user may not set. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class Workload:
    name: str
    description: str
    instructions: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    context_tokens: int
    tools: bool = False
    eval_fields: tuple[str, ...] = ()
    """The output fields an eval case compares (MSC-005)."""
    writes_for_people: bool = False
    """Its answer holds text people read, so it is told the instance language (LNG-003)."""
    examples: Mapping[str, str] = field(default_factory=dict[str, str])
    """Examples of such texts per instance language, so none is copied from another (LNG-015)."""
    embedding: bool = False
    """Its input is texts and its result one vector per text; no output schema (LLM-018)."""
    tuning: Tunable | None = None
    """How it can be tuned per area, if it sorts items (TUN-001)."""
    accepts: dict[str, Any] | None = None
    """A wider schema its answers are checked against, for a workload that checks each part itself
    and leaves out only the wrong one (MTR-049). ``None``: ``output_schema``."""
    output_tokens: int = 1024
    """How long an answer may be, thinking left out."""


LANGUAGE_SENTENCES: dict[str, str] = {
    "en": (
        "Write every text meant for the user in English, also when the input is in another "
        "language. Answer `language` first: the language you write those texts in, `en`."
    ),
    "nl": (
        "Write every text meant for the user in Dutch (nl-NL), also when these instructions, "
        "their examples or the input are in English. Answer `language` first: the language you "
        "write those texts in, `nl`."
    ),
}
"""The one fixed sentence that tells a workload the instance language (LNG-003)."""

LANGUAGE_FIELD = "language"
"""Where such a workload says which language it writes in (LNG-015)."""

MAIL_NAMES: dict[str, str] = {
    "en": (
        "In texts meant for the user, name mail the way their Mail page does. Mail of the "
        "category action is in “Needs you”, fyi and document are in “For reading”, and noise is "
        "“put away”. Never write noise, fyi, action, document, triage or review as the name of a "
        "kind of mail in such a text."
    ),
    "nl": (
        "In texts meant for the user, name mail the way their Mail page does. Mail of the "
        "category action is in “Heeft jou nodig”, fyi and document are in “Om te lezen”, and "
        "noise is “opgeborgen”. Never write noise, ruis, fyi, informatief, action, document, "
        "triage or review as the name of a kind of mail in such a text."
    ),
}
"""The names the Mail page gives its folders, in the instance language (LNG-013)."""


def instructions_for(workload: Workload, language: str) -> str:
    """The workload's instructions, with how to write when it writes for people."""
    if not workload.writes_for_people:
        return workload.instructions
    sentence = LANGUAGE_SENTENCES.get(language, LANGUAGE_SENTENCES["en"])
    names = MAIL_NAMES.get(language, MAIL_NAMES["en"])
    examples = workload.examples.get(language, workload.examples.get("en", ""))
    parts = [workload.instructions.rstrip(), examples, names, sentence]
    return "\n\n".join(p for p in parts if p)


def asked_schema(workload: Workload, schema: dict[str, Any]) -> dict[str, Any]:
    """The schema a model is asked to answer in: one that writes for people names its language
    first, so it settles on it before it writes (LNG-015)."""
    if not workload.writes_for_people:
        return schema
    language = {"type": "string", "enum": list(LANGUAGE_SENTENCES)}
    return {
        **schema,
        "properties": {LANGUAGE_FIELD: language, **schema.get("properties", {})},
        "required": [LANGUAGE_FIELD, *schema.get("required", [])],
    }


EMBED_INPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "texts": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 64}
    },
    "required": ["texts"],
    "additionalProperties": False,
}
"""The input of every embedding workload (LLM-018)."""


def confidence_schema(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    """An output schema with the ``confidence`` field every workload carries (LLM-001)."""
    return {
        "type": "object",
        "properties": {**properties, "confidence": {"type": "number", "minimum": 0, "maximum": 1}},
        "required": [*required, "confidence"],
    }


@dataclass
class Registry:
    workloads: dict[str, Workload] = field(default_factory=dict[str, Workload])

    def register(self, workload: Workload) -> None:
        if workload.name in self.workloads:
            raise ValueError(f"workload {workload.name!r} is declared twice")
        self.workloads[workload.name] = workload

    def get(self, name: str) -> Workload | None:
        return self.workloads.get(name)

    def all(self) -> list[Workload]:
        return sorted(self.workloads.values(), key=lambda w: w.name)


def parse_ratio(text: str, what: str) -> int:
    """A number between 0 and 1 as typed (``0.8``), in per-mille."""
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        raise SettingRejected(f"{what} must be a number between 0 and 1") from None
    if not value.is_finite() or not Decimal(0) <= value <= Decimal(1):
        raise SettingRejected(f"{what} must be a number between 0 and 1")
    return int((value * PER_MILLE).to_integral_value())


def ratio_text(value_pm: int) -> str:
    return f"{Decimal(value_pm) / PER_MILLE:.2f}"
