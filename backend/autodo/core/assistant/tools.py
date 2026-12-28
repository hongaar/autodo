"""Tools, effect classes and autonomy levels (AUT, ADR 0010, assistant-core design D1/D2).

A tool is a typed operation that a module registers. Read tools change nothing. Acting tools
declare an effect class and, unless irreversible, an inverse. The levels and the hard limits
live here so that every caller resolves them the same way.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError


class Kind(StrEnum):
    READ = "read"
    ACT = "act"


class Effect(StrEnum):
    """The closed set of effect classes. No class exists for moving money (P3)."""

    INTERNAL = "internal"
    EXTERNAL_REVERSIBLE = "external_reversible"
    EXTERNAL_IRREVERSIBLE = "external_irreversible"


class Level(StrEnum):
    OFF = "off"
    SUGGEST = "suggest"
    ACT_WITH_UNDO = "act_with_undo"
    ACT = "act"


class Place(StrEnum):
    """Where a kind of action is shown in What I may do (AUT-008)."""

    MAIL = "mail"
    PAPERS = "papers"
    MONEY = "money"


class Sureness(StrEnum):
    """How sure autodo is in a kind of action (AUT-008)."""

    SURE = "sure"
    LESS_SURE = "less_sure"


class Trust(StrEnum):
    """How much I do on my own (AUT-009)."""

    ASK_FIRST = "ask_first"
    WHEN_SURE = "when_sure"
    WHENEVER_CAN = "whenever_can"


class KindLevel(StrEnum):
    """The two visible levels of a kind (AUT-010): ``ask`` acts as ``suggest``, ``do`` as
    ``act_with_undo``."""

    ASK = "ask"
    DO = "do"


LEVEL_ORDER: tuple[Level, ...] = (Level.OFF, Level.SUGGEST, Level.ACT_WITH_UNDO, Level.ACT)
IRREVERSIBLE_LEVELS: tuple[Level, ...] = (Level.OFF, Level.SUGGEST)
NAME = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


class DeclarationRejected(Exception):
    """A tool declaration that breaks AUT-001. The message names the tool and the problem."""


class InvalidInput(Exception):
    """Input that does not match a tool's schema (AUT-001.c)."""

    def __init__(self, detail: str) -> None:
        super().__init__(f"invalid input: {detail}")
        self.detail = detail


@dataclass(frozen=True, slots=True)
class Call:
    """One run of a tool: its inputs, the scope, who and when, and the store session."""

    tool: str
    inputs: Mapping[str, Any]
    scope_id: int
    actor: str
    session: Any
    """The store session the run writes through; the composition root knows its type."""
    at: Any
    """The :class:`~autodo.ports.store.Attribution` of the run."""
    context: Mapping[str, Any] = field(default_factory=lambda: {})
    """Where a read tool is called from: in chat, the ``user`` and the ``conversation`` id
    (SRH-010)."""


Run = Callable[[Call], dict[str, Any]]
"""Runs a tool; returns its JSON result. ``item_id`` in the result names the item acted on."""
Inverse = Callable[[Call, Mapping[str, Any]], None]
"""Undoes a run, given the run's call and result (ACT-005)."""
StillApplies = Callable[[Call], str | None]
"""``None`` when the proposal still applies, else the reason it no longer does (ACT-003.d)."""
Rejected = Callable[[Call], None]
"""Called when a user rejects a proposal of the tool."""
Dismissed = Callable[[Call], None]
"""Called when a user says not now to a proposal of the tool (ACT-023)."""
Reopened = Callable[[Call], None]
"""Called when a user takes back a rejection or a not now: the proposal waits again."""
Describe = Callable[[Call], Mapping[str, str | int | None]]
"""What a call is about, as facts (``{"title": ...}``): the frontend writes the sentence from the
tool's name code and these (BRF-018); ``None`` values are left out. A fact ``case`` picks one of the
tool's sentences."""
After = Callable[[Call, Mapping[str, Any]], None]
"""Runs once an applied run is committed, outside its session, with the run's result: a tool
asks for follow-up actions here, each under its own autonomy (ARC-004)."""

ScopeOf = Callable[[Any, Mapping[str, Any], int], int]
"""The scope a call acts in, from its inputs, the store session and the asking scope: its
autonomy level and its action are that scope's (MEM-012). Raises ``ActionRefused`` when the
inputs name nothing that exists."""


@dataclass(frozen=True, slots=True)
class Tool:
    name: str
    description: str
    input_schema: dict[str, Any]
    kind: Kind
    run: Run
    module: str = "core"
    effect: Effect | None = None
    default_level: Level | None = None
    inverse: Inverse | None = None
    still_applies: StillApplies | None = None
    rejected: Rejected | None = None
    dismissed: Dismissed | None = None
    reopened: Reopened | None = None
    describe: Describe | None = None
    always_ask: bool = False
    """Never applied without a user's approval, whatever the level (``autonomy.raise``)."""
    after: After | None = None
    scope_of: ScopeOf | None = None
    """When set, the call acts in the scope it gives instead of the asking scope (MEM-012)."""
    place: Place | None = None
    """Set for a kind of action the person sees in What I may do (AUT-008)."""
    code: str | None = None
    """The kind's stable name code for the frontend's words; the name with ``_`` by default."""
    sureness: Sureness = Sureness.SURE

    @property
    def kind_of_action(self) -> bool:
        return self.acting and self.place is not None

    @property
    def name_code(self) -> str:
        return self.code or self.name.replace(".", "_")

    @property
    def locked(self) -> bool:
        """A kind that always asks, whatever the setting or a level set by hand (AUT-010)."""
        return self.effect is Effect.EXTERNAL_IRREVERSIBLE or self.always_ask

    @property
    def acting(self) -> bool:
        return self.kind is Kind.ACT

    @property
    def undoable(self) -> bool:
        return self.acting and self.effect is not Effect.EXTERNAL_IRREVERSIBLE

    def check(self, inputs: Mapping[str, Any]) -> None:
        errors = sorted(
            Draft202012Validator(self.input_schema).iter_errors(dict(inputs)),  # pyright: ignore[reportUnknownMemberType]
            key=lambda e: list(e.path),
        )
        if errors:
            where = ".".join(str(p) for p in errors[0].path)
            raise InvalidInput(f"{where}: {errors[0].message}" if where else errors[0].message)


def check_declaration(tool: Tool) -> None:
    """Refuse a declaration that breaks AUT-001; the message names the tool and the problem."""

    def refuse(problem: str) -> DeclarationRejected:
        return DeclarationRejected(f"the tool {tool.name} {problem}")

    if not NAME.match(tool.name):
        raise refuse("needs a lowercase dotted name such as module.verb")
    if not tool.description.strip():
        raise refuse("needs a description")
    try:
        Draft202012Validator.check_schema(tool.input_schema)
    except SchemaError as exc:
        raise refuse(f"has an invalid input schema: {exc.message}") from None
    if tool.kind is Kind.READ:
        if tool.effect is not None or tool.default_level is not None or tool.inverse is not None:
            raise refuse("reads, so it cannot declare an effect class, a level or an inverse")
        if tool.place is not None:
            raise refuse("reads, so it cannot declare a place")
        return
    if tool.place is not None and tool.place not in tuple(Place):
        raise refuse(f"declares the unknown place {tool.place}")
    effect: object = tool.effect
    if not isinstance(effect, Effect):
        raise refuse(f"declares the unknown effect class {effect}")
    level: object = tool.default_level
    if not isinstance(level, Level):
        raise refuse("needs a default autonomy level")
    if effect is not Effect.EXTERNAL_IRREVERSIBLE and tool.inverse is None:
        raise refuse(f"is {effect.value}, so it needs an inverse")
    if effect is Effect.EXTERNAL_IRREVERSIBLE and level not in IRREVERSIBLE_LEVELS:
        raise refuse("is external_irreversible, so its default level is off or suggest")


@dataclass
class ToolRegistry:
    tools: dict[str, Tool] = field(default_factory=dict[str, Tool])

    def register(self, tool: Tool) -> None:
        check_declaration(tool)
        if tool.name in self.tools:
            raise DeclarationRejected(f"the tool {tool.name} is registered twice")
        self.tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self.tools.get(name)

    def all(self) -> list[Tool]:
        return sorted(self.tools.values(), key=lambda t: t.name)

    def acting(self) -> list[Tool]:
        return [t for t in self.all() if t.acting]


# ── levels (AUT-004 to AUT-007, AUT-013) ─────────────────────────────────────────────
def allowed_levels(tool: Tool) -> tuple[Level, ...]:
    if tool.effect is Effect.EXTERNAL_IRREVERSIBLE or tool.always_ask:
        return IRREVERSIBLE_LEVELS
    return LEVEL_ORDER


def clamp(tool: Tool, level: Level) -> Level:
    """The hard limit of AUT-005: an irreversible tool never acts without an approval."""
    if level in (Level.ACT_WITH_UNDO, Level.ACT) and level not in allowed_levels(tool):
        return Level.SUGGEST
    return level


@dataclass(frozen=True, slots=True)
class EffectiveLevel:
    level: Level
    set_here: bool
    """Whether the area's own setting applies; else the tool's default (AUT-013)."""


def effective_level(
    tool: Tool,
    scope_id: int,
    settings: Mapping[int, Level],
    fallback: Level | None = None,
) -> EffectiveLevel:
    """The area's own setting, else ``fallback`` (a kind's level, AUT-010), else the
    default, clamped (AUT-013)."""
    found = settings.get(scope_id)
    if found is not None:
        return EffectiveLevel(clamp(tool, found), True)
    return EffectiveLevel(clamp(tool, fallback or tool.default_level or Level.OFF), False)


def kind_level(tool: Tool, trust: Trust, by_hand: KindLevel | None) -> KindLevel:
    """The level of a kind: locked kinds ask, else set by hand, else the setting (AUT-010)."""
    if tool.locked:
        return KindLevel.ASK
    if by_hand is not None:
        return by_hand
    if trust is Trust.WHENEVER_CAN:
        return KindLevel.DO
    if trust is Trust.WHEN_SURE and tool.sureness is Sureness.SURE:
        return KindLevel.DO
    return KindLevel.ASK


def as_level(level: KindLevel) -> Level:
    """``ask`` acts as ``suggest`` and ``do`` as ``act_with_undo`` (AUT-010, design D1)."""
    return Level.SUGGEST if level is KindLevel.ASK else Level.ACT_WITH_UNDO


def raised(tool: Tool, level: Level) -> Level | None:
    """The level one step up that AUT-006 may propose, or ``None``."""
    if level not in (Level.SUGGEST, Level.ACT_WITH_UNDO):
        return None
    up = LEVEL_ORDER[LEVEL_ORDER.index(level) + 1]
    return up if up in allowed_levels(tool) else None


def lowered(level: Level) -> Level | None:
    """The level one step down that AUT-007 sets, never below ``suggest``, or ``None``."""
    if level in (Level.ACT, Level.ACT_WITH_UNDO):
        return LEVEL_ORDER[LEVEL_ORDER.index(level) - 1]
    return None


def all_kept(kept: Sequence[bool], n: int) -> bool:
    """Whether the newest ``n`` outcomes (newest first) are all kept (AUT-006)."""
    return n > 0 and len(kept) >= n and all(kept[:n])


def too_many_undos(undone: Sequence[bool], undos: int, window: int) -> bool:
    """Whether ``undos`` of the newest ``window`` applied actions were undone (AUT-007)."""
    return undos > 0 and sum(undone[:window]) >= undos
