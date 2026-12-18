"""Tuning how a sorting or extracting workload decides (TUN).

A workload opts in by declaring a :class:`Tunable`: a sort, which picks one value of a field, or
an extraction, which returns a list (TUN-001, TUN-019). This module holds what does not need a
store: the declared stops and their bars (TUN-003), the fixed sentence of each stop and choice
option (TUN-012, TUN-018), settling an answer against its bar, and choosing the examples a request
carries (TUN-005). No workload name is special-cased here.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from email.utils import parseaddr
from enum import StrEnum
from typing import Any, cast

from autodo.core.scopes.context import tokens


class Stop(StrEnum):
    EAGER = "eager"
    BALANCED = "balanced"
    STRICT = "strict"


BARS_PM: Mapping[Stop, int] = {Stop.EAGER: 0, Stop.BALANCED: 800, Stop.STRICT: 900}
"""The bar of each stop in per mille; never lower than the workload's threshold (TUN-003)."""
MAX_EXAMPLES = 8
EXAMPLE_DAYS = 180

SENTENCES: Mapping[Stop, tuple[str, str]] = {
    Stop.EAGER: (
        "Answer {value} whenever it may apply.",
        "Antwoord {value} zodra het van toepassing kan zijn.",
    ),
    Stop.BALANCED: (
        "Answer {value} only when it clearly applies; when in doubt, answer {fallback}.",
        "Antwoord {value} alleen als het duidelijk van toepassing is; bij twijfel {fallback}.",
    ),
    Stop.STRICT: (
        "Answer {value} only when you are sure; otherwise answer {fallback}.",
        "Antwoord {value} alleen als je het zeker weet; anders {fallback}.",
    ),
}
"""One fixed guidance sentence per stop, in English and Dutch (TUN-012, LNG)."""


@dataclass(frozen=True, slots=True)
class Bar:
    """A value with a confidence bar: the stop its workload declares and what it falls back to
    (TUN-003)."""

    value: str
    stop: Stop
    fallback: str
    doubt: tuple[str, str] | None = None
    """The reason an item gets when this bar replaced its answer, in English and Dutch; without
    one, :data:`NOT_SURE`."""


NOT_SURE = ("Not sure enough for {value}", "Niet zeker genoeg voor {value}")
"""The reason of a bar that declares none (TUN-003)."""

SORT, EXTRACTION = "sort", "extraction"
NONE = "None"
"""An extraction example's value when no entry stands (TUN-019)."""
JOIN = "; "
"""How an extraction example joins the entries that stand."""


@dataclass(frozen=True, slots=True)
class Option:
    """One option of a choice setting, with the sentence it adds to requests, if any."""

    value: str
    name: str
    sentence: tuple[str, str] | None = None
    """English and Dutch."""


@dataclass(frozen=True, slots=True)
class Choice:
    """A setting with a fixed list of options (TUN-018)."""

    key: str
    name: str
    options: tuple[Option, ...]
    default: str

    def option(self, value: str) -> Option | None:
        return next((o for o in self.options if o.value == value), None)


@dataclass(frozen=True, slots=True)
class Tunable:
    """What a workload declares to opt in to tuning (TUN-001)."""

    field: str
    """The output field it sorts."""
    names: Mapping[str, str]
    """A plain name for each value, in the order they are shown."""
    bars: tuple[Bar, ...]
    example_fields: tuple[str, ...]
    """Input paths an example carries, like ``mail.from``; the last part names the field."""
    sender_field: str | None = None
    """The input path that identifies an item's sender, if any."""
    kind: str = SORT
    """``sort`` or ``extraction``; for an extraction, ``names`` names the field only."""
    choices: tuple[Choice, ...] = ()

    def bar(self, value: str) -> Bar | None:
        return next((b for b in self.bars if b.value == value), None)

    def choice(self, key: str) -> Choice | None:
        return next((c for c in self.choices if c.key == key), None)

    @property
    def extraction(self) -> bool:
        return self.kind == EXTRACTION

    def options(self, chosen: Mapping[str, str]) -> dict[str, str]:
        """Every choice's option: ``chosen`` where it names a valid one, else the default."""
        found: dict[str, str] = {}
        for c in self.choices:
            value = chosen.get(c.key, c.default)
            found[c.key] = value if c.option(value) is not None else c.default
        return found


def bar_pm(stop: Stop, threshold_pm: int) -> int:
    return max(threshold_pm, BARS_PM[stop])


def sentences(
    tunable: Tunable, language: str, options: Mapping[str, str] | None = None
) -> list[str]:
    """The fixed sentence of each bar's stop and each chosen option that has one, in the
    instance language (TUN-012, TUN-018)."""
    index = 1 if language == "nl" else 0
    found: list[str] = []
    for b in tunable.bars:
        found.append(SENTENCES[b.stop][index].format(value=b.value, fallback=b.fallback))
    for key, value in tunable.options(options or {}).items():
        choice = tunable.choice(key)
        option = choice.option(value) if choice is not None else None
        if option is not None and option.sentence is not None:
            found.append(option.sentence[index])
    return found


def joined(entries: Sequence[str]) -> str:
    """An extraction's entries as an example's value, or ``None`` (TUN-019)."""
    return JOIN.join(entries) if entries else NONE


@dataclass(frozen=True, slots=True)
class Settled:
    value: str
    reason: str | None = None
    """Why the fallback replaced the answer, in the instance language."""
    replaced: str | None = None
    """The answer the fallback replaced."""


def not_sure(bar: Bar, language: str) -> str:
    """The reason of an item whose answer ``bar`` replaced, in ``language`` (TUN-003)."""
    index = 1 if language == "nl" else 0
    return (bar.doubt or NOT_SURE)[index].format(value=bar.value)


def settle(
    tunable: Tunable, value: str, confidence_pm: int, threshold_pm: int, language: str = "en"
) -> Settled:
    """An answer at or above the workload's threshold, checked against its value's bar."""
    bar = tunable.bar(value)
    if bar is None:
        return Settled(value)
    if confidence_pm >= bar_pm(bar.stop, threshold_pm):
        return Settled(value)
    return Settled(bar.fallback, not_sure(bar, language), value)


# ── examples (TUN-004, TUN-005) ──────────────────────────────────────────────
def pick(data: Mapping[str, Any], path: str) -> object:
    found: object = data
    for part in path.split("."):
        if not isinstance(found, Mapping):
            return None
        found = cast("Mapping[str, object]", found).get(part)
    return found


def address(sender: str) -> str:
    return parseaddr(sender)[1].casefold() or sender.strip().casefold()


def domain(sender: str) -> str:
    found = address(sender)
    return found.rpartition("@")[2] if "@" in found else ""


def example_fields(tunable: Tunable, data: Mapping[str, Any]) -> dict[str, str]:
    """The declared fields of an item's request input, by their last name."""
    return {p.rsplit(".", 1)[-1]: str(pick(data, p) or "") for p in tunable.example_fields}


def sender_of(tunable: Tunable, data: Mapping[str, Any]) -> str:
    if tunable.sender_field is None:
        return ""
    return str(pick(data, tunable.sender_field) or "")


@dataclass(frozen=True, slots=True)
class Example:
    id: int
    scope_id: int
    workload: str
    item_id: int
    sender: str
    """The sender's address, lower case, or empty."""
    domain: str
    fields: Mapping[str, str]
    value: str
    created_at: datetime
    created_by: str

    def line(self, field: str) -> dict[str, str]:
        """The example as a request carries it: its fields and its value."""
        return {**self.fields, field: self.value}


def choose(
    examples: Iterable[Example], sender: str, now: datetime, limit: int = MAX_EXAMPLES
) -> list[Example]:
    """Same sender, then same domain, then newest, from the last 180 days (TUN-005)."""
    since = now - timedelta(days=EXAMPLE_DAYS)
    recent = sorted(
        (e for e in examples if e.created_at >= since),
        key=lambda e: (e.created_at, e.id),
        reverse=True,
    )
    who, where = address(sender) if sender else "", domain(sender) if sender else ""

    def rank(e: Example) -> int:
        if who and e.sender == who:
            return 0
        if where and e.domain == where:
            return 1
        return 2

    return sorted(recent, key=rank)[:limit]


def fit(examples: Sequence[Example], field: str, budget: int) -> list[Example]:
    """Leave out examples from the end of the order until they fit ``budget`` tokens."""
    chosen = list(examples)
    while chosen and tokens(str([e.line(field) for e in chosen])) > budget:
        chosen.pop()
    return chosen


def examples_before(
    tunable: Tunable, sequence: Sequence[tuple[Mapping[str, Any], str]], index: int, now: datetime
) -> list[dict[str, str]]:
    """The examples a request for ``sequence[index]`` carries when every earlier item, in order,
    was labelled with its value (MSC-009): chosen as in the app (TUN-005)."""
    earlier: list[Example] = []
    for n, (data, value) in enumerate(sequence[:index]):
        sender = sender_of(tunable, data)
        earlier.append(
            Example(
                n + 1,
                0,
                "",
                n + 1,
                address(sender) if sender else "",
                domain(sender) if sender else "",
                example_fields(tunable, data),
                value,
                now - timedelta(minutes=index - n),
                "eval",
            )
        )
    found = choose(earlier, sender_of(tunable, sequence[index][0]), now)
    return [e.line(tunable.field) for e in found]


TUNING_INPUT: dict[str, Any] = {
    "examples": {
        "type": "array",
        "maxItems": MAX_EXAMPLES,
        "items": {"type": "object", "additionalProperties": {"type": "string"}},
    },
    "guidance": {"type": "array", "items": {"type": "string"}},
}
"""The optional input properties of a tuned workload's request (TUN-005, TUN-012)."""


def tunable_schema(schema: Mapping[str, Any]) -> dict[str, Any]:
    """``schema`` with the optional ``examples`` and ``guidance`` properties."""
    return {**schema, "properties": {**schema["properties"], **TUNING_INPUT}}
