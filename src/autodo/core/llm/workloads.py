"""Workload declarations and their policies (LLM-001, LLM-002, LLM-016, RED-004)."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Any

from autodo.core.llm.costs import parse_money
from autodo.core.tuning import Tunable
from autodo.ports.llm import CLASS_ORDER, CLOUD_CLASSES, ModelClass


class Mode(StrEnum):
    LOCAL_ONLY = "local_only"
    LOCAL_FIRST = "local_first"
    CLOUD_ONLY = "cloud_only"


class Profile(StrEnum):
    IDENTIFIERS = "identifiers"
    IDENTIFIERS_AND_ENTITIES = "identifiers_and_entities"


class WithoutLocalRedaction(StrEnum):
    SEND = "send"
    WAIT = "wait"


class Thinking(StrEnum):
    """Whether models may think before they answer (LLM-017)."""

    OFF = "off"
    ON = "on"


ALLOWED_CLASSES: dict[Mode, tuple[ModelClass, ...]] = {
    Mode.LOCAL_ONLY: (ModelClass.LOCAL,),
    Mode.LOCAL_FIRST: CLASS_ORDER,
    Mode.CLOUD_ONLY: CLOUD_CLASSES,
}
PER_MILLE = 1000
DEFAULT_JUDGE_RATE_PM = 50


class PolicyRejected(Exception):
    """A policy a user may not set. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class Policy:
    mode: Mode
    threshold_pm: int
    without_local_redaction: WithoutLocalRedaction = WithoutLocalRedaction.SEND
    cloud_start: ModelClass | None = None
    """Only under ``cloud_only`` (ADR 0008 amendment, constitution-local-first)."""
    budget_micro: int | None = None
    judge_rate_pm: int = DEFAULT_JUDGE_RATE_PM
    profile: Profile | None = None
    """The redaction profile a user set (RED-004); ``None`` means the declared one."""
    budget_shared: bool = False
    """The budget is the one for all tasks, shared with every workload without its own (LLM-008)."""
    thinking: Thinking = Thinking.OFF
    """Whether the model may think before it answers (LLM-017)."""

    @property
    def classes(self) -> tuple[ModelClass, ...]:
        """The classes to try, in cascade order (LLM-003)."""
        allowed = ALLOWED_CLASSES[self.mode]
        start = self.cloud_start if self.mode is Mode.CLOUD_ONLY else ModelClass.LOCAL
        if start is None:
            return allowed
        return tuple(c for c in allowed if CLASS_ORDER.index(c) >= CLASS_ORDER.index(start))

    @property
    def judged(self) -> bool:
        return self.mode is not Mode.LOCAL_ONLY


@dataclass(frozen=True, slots=True)
class Workload:
    name: str
    description: str
    instructions: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    profile: Profile
    default_policy: Policy
    context_tokens: int
    min_quality_pm: int
    tools: bool = False
    locked: bool = False
    """The policy is fixed and not editable (RED-003.b)."""
    eval_fields: tuple[str, ...] = ()
    """The output fields an eval case compares (MSC-002)."""
    correction_fields: tuple[str, ...] = ()
    """The output fields a user's correction sets; their calls keep their input (MSC-007)."""
    writes_for_people: bool = False
    """Its answer holds text people read, so it is told the instance language (LNG-003)."""
    embedding: bool = False
    """Its input is texts and its result one vector per text; no output schema (LLM-018)."""
    tuning: Tunable | None = None
    """How it can be tuned per area, if it sorts items (TUN-001)."""


LANGUAGE_SENTENCES: dict[str, str] = {
    "en": "Write every text meant for the user in English.",
    "nl": "Write every text meant for the user in Dutch (nl-NL).",
}
"""The one fixed sentence that tells a workload the instance language (LNG-003)."""


def instructions_for(workload: Workload, language: str) -> str:
    """The workload's instructions, with the language sentence when it writes for people."""
    if not workload.writes_for_people:
        return workload.instructions
    sentence = LANGUAGE_SENTENCES.get(language, LANGUAGE_SENTENCES["en"])
    return f"{workload.instructions.rstrip()}\n\n{sentence}"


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
        raise PolicyRejected(f"{what} must be a number between 0 and 1") from None
    if not value.is_finite() or not Decimal(0) <= value <= Decimal(1):
        raise PolicyRejected(f"{what} must be a number between 0 and 1")
    return int((value * PER_MILLE).to_integral_value())


def ratio_text(value_pm: int) -> str:
    return f"{Decimal(value_pm) / PER_MILLE:.2f}"


ALL_TASKS = "*"
"""The name the defaults are stored under (LLM-016)."""


@dataclass(frozen=True, slots=True)
class Settings:
    """The policy fields a user set, for one workload or for all tasks (LLM-016).

    ``None`` is not set: a workload then takes the value for all tasks, and that the declaration.
    """

    mode: Mode | None = None
    cloud_start: ModelClass | None = None
    """Set together with ``mode``; only under ``cloud_only``."""
    threshold_pm: int | None = None
    without_local_redaction: WithoutLocalRedaction | None = None
    budget_micro: int | None = None
    judge_rate_pm: int | None = None
    profile: Profile | None = None
    thinking: Thinking | None = None

    @property
    def empty(self) -> bool:
        return self == Settings()


RECOMMENDED = Settings(
    mode=Mode.LOCAL_FIRST,
    threshold_pm=700,
    without_local_redaction=WithoutLocalRedaction.WAIT,
    judge_rate_pm=DEFAULT_JUDGE_RATE_PM,
    profile=Profile.IDENTIFIERS_AND_ENTITIES,
    thinking=Thinking.OFF,
)
"""The defaults until a user saves them (LLM-016.c)."""


def defaults_of(saved: Settings | None) -> Settings:
    """The defaults in effect: what a user saved, the recommended values for the rest (LLM-016)."""
    if saved is None:
        return RECOMMENDED
    return Settings(
        mode=saved.mode or RECOMMENDED.mode,
        cloud_start=saved.cloud_start,
        threshold_pm=RECOMMENDED.threshold_pm if saved.threshold_pm is None else saved.threshold_pm,
        without_local_redaction=saved.without_local_redaction
        or RECOMMENDED.without_local_redaction,
        budget_micro=saved.budget_micro,
        judge_rate_pm=RECOMMENDED.judge_rate_pm
        if saved.judge_rate_pm is None
        else saved.judge_rate_pm,
        profile=saved.profile or RECOMMENDED.profile,
        thinking=saved.thinking or RECOMMENDED.thinking,
    )


def resolve(workload: Workload, own: Settings | None, saved: Settings | None) -> Policy:
    """A workload's policy: its own mode if a user set one, everything else from the defaults
    (LLM-002, LLM-016). A locked workload keeps its declaration."""
    if workload.locked:
        return replace(workload.default_policy, profile=workload.profile)
    d = defaults_of(saved)
    # An embedding workload keeps its declared mode until a user sets one (LLM-018).
    fallback = workload.default_policy.mode if workload.embedding else d.mode
    mode = (own.mode if own is not None else None) or fallback or Mode.LOCAL_FIRST
    start = (d.cloud_start or ModelClass.CLOUD_SMALL) if mode is Mode.CLOUD_ONLY else None
    policy = Policy(
        mode,
        d.threshold_pm if d.threshold_pm is not None else 0,
        d.without_local_redaction or WithoutLocalRedaction.WAIT,
        start,
        d.budget_micro,
        d.judge_rate_pm if d.judge_rate_pm is not None else 0,
        d.profile,
        d.budget_micro is not None,
        d.thinking or Thinking.OFF,
    )
    if workload.embedding:
        return replace(policy, judge_rate_pm=0, threshold_pm=0)
    return policy if policy.judged else replace(policy, judge_rate_pm=0)


def check_mode(workload: Workload, mode: str) -> Settings:
    """A workload's own mode, or empty for the defaults (LLM-002.c)."""
    if workload.locked:
        raise PolicyRejected(f"the policy of {workload.name} is fixed")
    if not mode:
        return Settings()
    try:
        return Settings(mode=Mode(mode))
    except ValueError:
        raise PolicyRejected("choose local_only, local_first or cloud_only") from None


def check_defaults(
    mode: str,
    cloud_start: str,
    threshold: str,
    without_local_redaction: str,
    budget: str,
    judge_rate: str,
    profile: str,
    thinking: str = "",
) -> Settings:
    """The defaults form; every field is needed but the budget (no limit) and the cloud start
    (choose for me) (LLM-002.c, LLM-016.d)."""
    try:
        chosen = Mode(mode)
    except ValueError:
        raise PolicyRejected("choose local_only, local_first or cloud_only") from None
    start: ModelClass | None = None
    if cloud_start:
        if cloud_start not in CLOUD_CLASSES:
            raise PolicyRejected("the cloud start class is cloud_small or cloud_large")
        start = ModelClass(cloud_start)
    threshold_pm = parse_ratio(threshold, "the escalation threshold")
    try:
        without = WithoutLocalRedaction(without_local_redaction)
    except ValueError:
        raise PolicyRejected("without local redaction must be send or wait") from None
    budget_micro: int | None = None
    if budget.strip():
        try:
            budget_micro = parse_money(budget)
        except ValueError:
            raise PolicyRejected("the monthly budget must be a number of 0 or more") from None
    rate = parse_ratio(judge_rate, "the judge sample rate")
    hide = {"on": Profile.IDENTIFIERS_AND_ENTITIES, "off": Profile.IDENTIFIERS}.get(profile)
    if hide is None:
        raise PolicyRejected("hide names first must be on or off")
    try:
        think = Thinking(thinking or "off")
    except ValueError:
        raise PolicyRejected("thinking must be on or off") from None
    return Settings(chosen, start, threshold_pm, without, budget_micro, rate, hide, think)
