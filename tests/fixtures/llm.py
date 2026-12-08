"""An unlocked instance with fake models and two synthetic test workloads (llm-gateway tests)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from autodo.adapters.llm.fake import FakeFactory, FakeModel, Script
from autodo.core.llm.evals import EvalCase
from autodo.core.llm.workloads import (
    ALL_TASKS,
    Mode,
    Policy,
    Profile,
    Workload,
    confidence_schema,
)
from autodo.instance import Instance
from autodo.llm import LlmService
from autodo.ports.llm import Attempt, Connection, ModelAnswer, ModelRequest
from tests.fixtures.instance import Claimed, claim

SUMMARY = Workload(
    name="test.summary",
    description="Summarises a synthetic message (tests only).",
    instructions="Summarise the message in one sentence.",
    input_schema={
        "type": "object",
        "properties": {"subject": {"type": "string"}, "body": {"type": "string"}},
        "required": ["subject", "body"],
    },
    output_schema=confidence_schema({"summary": {"type": "string"}}, ["summary"]),
    profile=Profile.IDENTIFIERS,
    default_policy=Policy(Mode.LOCAL_FIRST, threshold_pm=800, judge_rate_pm=0),
    context_tokens=1000,
    min_quality_pm=700,
    eval_fields=("summary",),
)
EXTRACT = Workload(
    name="test.extract",
    description="Extracts who should act from a synthetic text (tests only).",
    instructions="Say who should act on the text.",
    input_schema={
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    },
    output_schema=confidence_schema({"who": {"type": "string"}}, ["who"]),
    profile=Profile.IDENTIFIERS_AND_ENTITIES,
    default_policy=Policy(Mode.LOCAL_FIRST, threshold_pm=800, judge_rate_pm=0),
    context_tokens=1000,
    min_quality_pm=700,
)
LOCAL_URL = "http://host.containers.internal:11434/v1"


def summary(text: str = "A synthetic summary.", confidence: float = 0.9) -> dict[str, Any]:
    return {"summary": text, "confidence": confidence}


def entities(*found: tuple[str, str], confidence: float = 0.95) -> dict[str, Any]:
    return {"entities": [{"kind": k, "text": t} for k, t in found], "confidence": confidence}


def by_workload(**answers: Script) -> Callable[[ModelRequest], str | dict[str, Any]]:
    """A fake answer that depends on the workload asked (``redact_entities`` for the dot)."""

    def answer(request: ModelRequest) -> str | dict[str, Any]:
        item = answers[request.workload.replace(".", "_")]
        if callable(item):
            return item(request)  # pyright: ignore[reportReturnType]
        if isinstance(item, Exception):
            raise item
        if isinstance(item, ModelAnswer):
            return item.text
        return item

    return answer


@dataclass
class Rig:
    claimed: Claimed
    factory: FakeFactory
    rolls: list[float] = field(default_factory=lambda: [0.99])
    sets: dict[str, list[EvalCase]] = field(default_factory=dict[str, list[EvalCase]])

    @property
    def instance(self) -> Instance:
        return self.claimed.instance

    @property
    def llm(self) -> LlmService:
        return self.instance.llm

    def model(self, name: str, *answers: Script, **kwargs: Any) -> FakeModel:
        return self.factory.model(name, *answers, **kwargs)

    def add(
        self,
        name: str,
        model_class: str = "local",
        price_in: str = "",
        price_out: str = "",
        key: str = "",
        kind: str = "openai_compatible",
        embedding: bool = False,
    ) -> Connection:
        url = LOCAL_URL if model_class == "local" else f"https://{name}.example.com/v1"
        return self.llm.add_connection(
            "alex",
            name,
            kind,
            url,
            f"{name}-model",
            model_class,
            key,
            price_in,
            price_out,
            embedding,
        )

    def policy(
        self,
        workload: str,
        mode: str,
        cloud_start: str = "",
        threshold: str = "0.8",
        without: str = "send",
        budget: str = "",
        judge_rate: str = "0",
        hide: str = "",
        thinking: str = "off",
    ) -> None:
        """Save the defaults with these values (this computer first) and give ``workload`` its own
        ``mode`` (LLM-016).

        Hiding names follows the workload's declared profile unless ``hide`` says otherwise.
        """
        declared = self.llm.registry.get(workload)
        if not hide:
            entities = declared is not None and declared.profile is Profile.IDENTIFIERS_AND_ENTITIES
            hide = "on" if entities else "off"
        self.llm.set_policy(
            "alex",
            ALL_TASKS,
            "local_first",
            cloud_start,
            threshold,
            without,
            budget,
            judge_rate,
            hide,
            thinking,
        )
        if declared is not None and not declared.locked:
            self.llm.set_policy("alex", workload, mode)

    def attempts(self, **filters: Any) -> list[Attempt]:
        with self.instance.store.session() as session:
            return list(reversed(session.list_attempts(**filters)))

    def call(self, workload: str, data: dict[str, Any], actor: str = "user:alex") -> Any:
        return self.llm.gateway.call(workload, data, actor)


def make_rig(state: Path, defaults: bool = True, **options: Any) -> Rig:
    """With ``defaults``, saves defaults like the test workloads' declarations."""
    factory = FakeFactory()
    rig_holder: list[Rig] = []

    def rng() -> float:
        return rig_holder[0].rolls[0]

    def sets(workload: str) -> list[EvalCase] | None:
        return rig_holder[0].sets.get(workload)

    claimed = claim(state, llm_factory=factory, llm_rng=rng, llm_eval_sets=sets, **options)
    rig = Rig(claimed, factory)
    rig_holder.append(rig)
    rig.llm.registry.register(SUMMARY)
    rig.llm.registry.register(EXTRACT)
    if defaults:
        rig.policy(SUMMARY.name, "local_first")
        rig.llm.set_policy("alex", SUMMARY.name, "")
    return rig


MESSAGE_TEXTS = ("A first synthetic text.", "A second synthetic text.", "A third one.")
"""Three texts for an embedding call (LLM-018)."""
