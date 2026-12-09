"""A test workload ``example.sort`` that opts in to tuning, and a sorter for it (TUN tests).

Items are synthetic: a subject and an example.com sender. The fake model answers each subject
as a test scripts it. Values: ``urgent``, ``normal`` and ``junk``; ``urgent`` and ``junk`` have
sliders and fall back to ``normal``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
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
from autodo.core.tuning import Slider, Stop, Tunable, tunable_schema
from autodo.instance import Instance
from autodo.ports.llm import ModelRequest
from autodo.ports.scopes import Outcome
from autodo.tuning import Sorted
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

    @property
    def instance(self) -> Instance:
        return self.rig.instance

    def answer(self, request: ModelRequest) -> dict[str, Any]:
        data = json.loads(request.input_json)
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


@contextmanager
def sorting(tmp_path: Path) -> Iterator[Sorting]:
    """An instance with ``Household`` and its child ``Garden``, ``example.sort`` and its sorter."""
    rig = make_rig(tmp_path / "state")
    rig.llm.registry.register(EXAMPLE_SORT)
    rig.policy(SORT, "local_first", threshold="0.7")
    scopes = rig.instance.scopes
    household = scopes.add_scope("alex", "Household", None).id
    garden = scopes.add_scope("alex", "Garden", household).id
    made = Sorting(rig, household, garden)
    rig.model("local-a", made.answer)
    rig.add("local-a", "local")
    rig.instance.tuning.register(SORT, made)
    try:
        yield made
    finally:
        rig.instance.close()
