"""Test workloads that opt in to tuning, and their sorters (TUN tests).

``example.sort`` sorts: values ``urgent``, ``normal`` and ``junk``; ``urgent`` and ``junk`` have
sliders and fall back to ``normal``. ``example.extract`` extracts a list of entries, with the
choice ``Entries`` (``Few`` or ``Many``). Items are synthetic: a subject and an example.com
sender. The fake model answers each subject as a test scripts it.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from autodo.core.llm.router import Answered
from autodo.core.llm.workloads import (
    PER_MILLE,
    Mode,
    Policy,
    Profile,
    Workload,
    confidence_schema,
)
from autodo.core.tuning import (
    EXTRACTION,
    NONE,
    Choice,
    Option,
    Slider,
    Stop,
    Tunable,
    tunable_schema,
)
from autodo.instance import Instance
from autodo.ports.llm import ModelRequest
from autodo.ports.scopes import Outcome
from autodo.tuning import Entry, Sorted
from tests.fixtures.llm import Rig, make_rig

SORT = "example.sort"
URGENT, NORMAL, JUNK = "urgent", "normal", "junk"

EXAMPLE_SORT = Workload(
    name=SORT,
    description="Sorts a synthetic item into urgent, normal or junk (tests only).",
    instructions="Choose urgent, normal or junk for the item.",
    input_schema=tunable_schema(
        {
            "type": "object",
            "properties": {
                "item": {
                    "type": "object",
                    "properties": {"from": {"type": "string"}, "subject": {"type": "string"}},
                    "required": ["from", "subject"],
                },
                "scope_context": {"type": "string"},
            },
            "required": ["item", "scope_context"],
            "additionalProperties": False,
        }
    ),
    output_schema=confidence_schema(
        {"kind": {"type": "string", "enum": [URGENT, NORMAL, JUNK]}}, ["kind"]
    ),
    profile=Profile.IDENTIFIERS,
    default_policy=Policy(Mode.LOCAL_FIRST, threshold_pm=700, judge_rate_pm=0),
    context_tokens=2000,
    min_quality_pm=700,
    eval_fields=("kind",),
    correction_fields=("kind",),
    tuning=Tunable(
        field="kind",
        names={URGENT: "Urgent", NORMAL: "Normal", JUNK: "Junk"},
        sliders=(Slider(URGENT, Stop.BALANCED, NORMAL), Slider(JUNK, Stop.BALANCED, NORMAL)),
        example_fields=("item.from", "item.subject"),
        sender_field="item.from",
    ),
)


EXTRACT = "example.extract"
ENTRIES, FEW, MANY = "entries", "few", "many"
MANY_SENTENCE = "List every entry you find."

EXAMPLE_EXTRACT = Workload(
    name=EXTRACT,
    description="Lists the entries of a synthetic item (tests only).",
    instructions="List the entries of the item.",
    input_schema=EXAMPLE_SORT.input_schema,
    output_schema=confidence_schema(
        {"entries": {"type": "array", "items": {"type": "string"}}}, ["entries"]
    ),
    profile=Profile.IDENTIFIERS,
    default_policy=Policy(Mode.LOCAL_FIRST, threshold_pm=700, judge_rate_pm=0),
    context_tokens=2000,
    min_quality_pm=700,
    eval_fields=("entries",),
    correction_fields=("entries",),
    tuning=Tunable(
        field=ENTRIES,
        names={ENTRIES: "Entries"},
        sliders=(),
        example_fields=("item.from", "item.subject"),
        sender_field="item.from",
        kind=EXTRACTION,
        choices=(
            Choice(
                ENTRIES,
                "Entries",
                (
                    Option(FEW, "Few"),
                    Option(MANY, "Many", (MANY_SENTENCE, "Noem elk onderdeel dat je vindt.")),
                ),
                FEW,
            ),
        ),
    ),
)


@dataclass
class Listed:
    """An item ``example.extract`` handled, with its entries."""

    item_id: int
    sender: str
    subject: str
    entries: list[Entry] = field(default_factory=list[Entry])


@dataclass
class Thing:
    item_id: int
    sender: str
    subject: str
    value: str | None = None
    reason: str | None = None
    answered: str | None = None
    review: str | None = None
    call_id: str | None = None


@dataclass
class Sorting:
    rig: Rig
    household: int
    garden: int
    answers: dict[str, tuple[str, float]] = field(default_factory=dict[str, tuple[str, float]])
    """Subject → (kind, confidence); others are ``normal`` at 0.9."""
    things: dict[int, Thing] = field(default_factory=dict[int, Thing])
    requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    other_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    listed: dict[int, Listed] = field(default_factory=dict[int, Listed])
    entries: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """Subject → the entries ``example.extract`` answers; others get none."""
    extract_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])

    @property
    def instance(self) -> Instance:
        return self.rig.instance

    def answer(self, request: ModelRequest) -> dict[str, Any]:
        data = json.loads(request.input_json)
        if request.workload == EXTRACT:
            self.extract_requests.append(data)
            return {"entries": self.entries.get(data["item"]["subject"], []), "confidence": 0.9}
        if request.workload != SORT:
            self.other_requests.append(data)
            return {"scope_id": data.get("default_scope", self.household), "confidence": 0.9}
        self.requests.append(data)
        kind, confidence = self.answers.get(data["item"]["subject"], (NORMAL, 0.9))
        return {"kind": kind, "confidence": confidence}

    # ── items ───────────────────────────────────────────────────────────────
    def add(self, subject: str, sender: str = "news@shop.example", scope: int = 0) -> int:
        item_id = self.instance.scopes.add_item(
            "user:alex", scope or self.household, "test-item", subject, "test"
        )
        self.things[item_id] = Thing(item_id, sender, subject)
        return item_id

    def data(self, item_id: int) -> dict[str, Any]:
        thing = self.things[item_id]
        scope_id = self.instance.scopes.item(item_id).scope_id
        context = self.instance.scopes.context(scope_id, 1000, SORT).text
        return {"item": {"from": thing.sender, "subject": thing.subject}, "scope_context": context}

    def sort(self, item_id: int) -> Thing:
        """Sort one item as a module would: examples and stops in, the bar applied after."""
        tuning = self.instance.tuning
        scope_id = self.instance.scopes.item(item_id).scope_id
        payload = tuning.request(SORT, scope_id, self.data(item_id))
        gateway = self.instance.llm.gateway
        outcome = gateway.call(SORT, payload, "job:test-sort", scope=scope_id)
        assert isinstance(outcome, Answered)
        thing = self.things[item_id]
        value = str(outcome.output["kind"])
        confidence = round(float(outcome.output["confidence"]) * PER_MILLE)
        threshold = gateway.policy(EXAMPLE_SORT).threshold_pm
        with self.instance.store.session() as session:
            session.keep_input(outcome.call_id, SORT, payload, self.instance.clock())
        thing.call_id = outcome.call_id
        if confidence < threshold:
            thing.value, thing.review, thing.reason = None, "needs review", "low confidence"
            return thing
        settled = tuning.settle(SORT, scope_id, value, confidence, threshold)
        thing.value, thing.reason, thing.answered = settled.value, settled.reason, settled.replaced
        return thing

    def sort_new(self, subject: str, sender: str = "news@shop.example", scope: int = 0) -> Thing:
        return self.sort(self.add(subject, sender, scope))

    # ── the sorter the tuning page uses ─────────────────────────────────────
    def _sorted(self, thing: Thing) -> Sorted:
        return Sorted(thing.item_id, thing.subject, thing.value, thing.reason, thing.answered)

    def sorted(self, item_id: int) -> Sorted | None:
        thing = self.things.get(item_id)
        return None if thing is None else self._sorted(thing)

    def recent(self, scope_id: int, limit: int) -> list[Sorted]:
        scopes = self.instance.scopes
        found = [
            t
            for t in self.things.values()
            if t.value is not None and scopes.item(t.item_id).scope_id == scope_id
        ]
        return [self._sorted(t) for t in sorted(found, key=lambda t: -t.item_id)[:limit]]

    def request(self, item_id: int) -> tuple[int, dict[str, Any]] | None:
        if item_id not in self.things:
            return None
        return self.instance.scopes.item(item_id).scope_id, self.data(item_id)

    def correct(self, by: str, item_id: int, value: str) -> None:
        """The workload's own correction: episode, feedback, eval case, then the example."""
        thing = self.things[item_id]
        instance = self.instance
        at = instance.attribution(f"user:{by}")
        scope_id = instance.scopes.item(item_id).scope_id
        with instance.store.session() as session:
            session.add_episode(
                scope_id,
                item_id,
                f"item “{thing.subject}” sorted {thing.value}",
                f"{by} set it to {value}",
                Outcome.CORRECTED,
                at,
            )
            if thing.call_id is not None:
                session.set_feedback(thing.call_id, by, "disagree", at.at)
                instance.llm.keep_case(session, thing.call_id, {"kind": value}, at.at)
        thing.value, thing.reason = value, f"set by {by}"
        instance.tuning.remember(at.actor, scope_id, SORT, item_id, self.data(item_id), value)


class Extracting:
    """The sorter of ``example.extract``: the items of ``Sorting.listed``."""

    def __init__(self, s: Sorting) -> None:
        self.s = s

    def add(self, subject: str, entries: list[tuple[str, str]], scope: int = 0) -> int:
        """An item handled earlier, with entries ``(title, state)``."""
        item_id = self.s.instance.scopes.add_item(
            "user:alex", scope or self.s.household, "test-item", subject, "test"
        )
        self.s.listed[item_id] = Listed(
            item_id,
            "news@shop.example",
            subject,
            [Entry(t, state, state != "dismissed") for t, state in entries],
        )
        return item_id

    def handle(self, item_id: int) -> dict[str, Any]:
        """Handle an item as a module would: examples and choices in."""
        scope_id = self.s.instance.scopes.item(item_id).scope_id
        found = self.request(item_id)
        assert found is not None
        payload = self.s.instance.tuning.request(EXTRACT, scope_id, found[1])
        outcome = self.s.instance.llm.gateway.call(
            EXTRACT, payload, "job:test-extract", scope=scope_id
        )
        assert isinstance(outcome, Answered)
        return payload

    def sorted(self, item_id: int) -> Sorted | None:
        found = self.s.listed.get(item_id)
        if found is None:
            return None
        standing = [e.title for e in found.entries if e.stands]
        value = "; ".join(standing) if standing else NONE
        return Sorted(item_id, found.subject, value, None, entries=tuple(found.entries))

    def recent(self, scope_id: int, limit: int) -> list[Sorted]:
        scopes = self.s.instance.scopes
        ids = sorted(
            (i for i in self.s.listed if scopes.item(i).scope_id == scope_id), reverse=True
        )
        return [s for s in (self.sorted(i) for i in ids[:limit]) if s is not None]

    def request(self, item_id: int) -> tuple[int, dict[str, Any]] | None:
        found = self.s.listed.get(item_id)
        if found is None:
            return None
        scope_id = self.s.instance.scopes.item(item_id).scope_id
        item = {"from": found.sender, "subject": found.subject}
        return scope_id, {"item": item, "scope_context": ""}

    def correct(self, by: str, item_id: int, value: str) -> None:
        """``None needed``: every entry is dismissed, then the example is stored."""
        del value
        found = self.s.listed[item_id]
        found.entries = [Entry(e.title, "dismissed", False) for e in found.entries]
        self.s.instance.tuning.relearn(f"user:{by}", EXTRACT, item_id)

    def asks(self, options: Mapping[str, str]) -> bool:
        del options
        return True

    def kept(self, output: Mapping[str, Any], options: Mapping[str, str]) -> list[str]:
        del options
        return [str(e) for e in output.get("entries", [])]


@contextmanager
def sorting(tmp_path: Path) -> Iterator[Sorting]:
    """An instance with ``Household`` and its child ``Garden``, ``example.sort`` and its sorter."""
    rig = make_rig(tmp_path / "state")
    rig.llm.registry.register(EXAMPLE_SORT)
    rig.llm.registry.register(EXAMPLE_EXTRACT)
    rig.policy(SORT, "local_first", threshold="0.7")
    rig.policy(EXTRACT, "local_first", threshold="0.7")
    scopes = rig.instance.scopes
    household = scopes.add_scope("alex", "Household", None).id
    garden = scopes.add_scope("alex", "Garden", household).id
    made = Sorting(rig, household, garden)
    rig.model("local-a", made.answer)
    rig.add("local-a", "local")
    rig.instance.tuning.register(SORT, made)
    rig.instance.tuning.register(EXTRACT, Extracting(made))
    try:
        yield made
    finally:
        rig.instance.close()
