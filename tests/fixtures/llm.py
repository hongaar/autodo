"""An unlocked instance with fake AI services and two synthetic test workloads (gateway tests)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from autodo.adapters.llm.fake import FakeFactory, FakeModel, Script
from autodo.adapters.names.fake import FakeNameFinder
from autodo.core.llm.connections import check_service
from autodo.core.llm.workloads import Workload, confidence_schema
from autodo.instance import Instance
from autodo.llm import LlmService
from autodo.ports.llm import Attempt, ModelAnswer, ModelInfo, ModelRequest, Service
from autodo.ports.names import Kind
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
    context_tokens=1000,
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
    context_tokens=1000,
)
LOCAL_URL = "http://host.containers.internal:11434/v1"


def summary(text: str = "A synthetic summary.", confidence: float = 0.9) -> dict[str, Any]:
    return {"summary": text, "confidence": confidence}


def by_workload(**answers: Script) -> Callable[[ModelRequest], str | dict[str, Any]]:
    """A fake answer that depends on the workload asked (dots become underscores)."""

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
    names: FakeNameFinder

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
        choose: bool = True,
    ) -> Service:
        """Add a service named ``name`` that lists one model, also named ``name``.

        With ``choose``, that model becomes the chosen one (or the one for searching by meaning)
        when none is chosen yet (LLM-020, LLM-021).
        """
        local = model_class == "local"
        url = LOCAL_URL if local else f"https://{name}.example.com/v1"
        self.factory.lists.setdefault(name, [ModelInfo(name, name, embedding=embedding)])
        service = self.llm.add_service("alex", name, kind, url, key or ("" if local else "sk-test"))
        if price_in or price_out:
            self.llm.set_price("alex", service.id, name, price_in or "0", price_out or "0")
            service = self.llm.service(service.id)
        if choose:
            settings = self.llm.settings()
            if embedding and settings.embedding_model is None:
                self.llm.choose_embedding("alex", service.id, name)
            elif not embedding and settings.model is None:
                self.llm.choose_model("alex", service.id, name)
        return service

    def choose(self, service: Service, model_id: str | None = None) -> None:
        self.llm.choose_model("alex", service.id, model_id or service.name)

    def pause(self) -> str | None:
        """Choose no model, so calls wait (LLM-020.d); returns the key to :meth:`resume` with."""
        key = self.llm.settings().model
        self.set("ai.model", None)
        return key

    def resume(self, key: str | None) -> None:
        self.set("ai.model", key)

    def hide(self, text: str, kind: Kind = "name") -> None:
        """Let the fake name finder find ``text`` (RED-010)."""
        self.names.known[text] = kind

    def set(self, key: str, value: object) -> None:
        self.instance.setting_store.set("alex", key, value)

    def attempts(self, **filters: Any) -> list[Attempt]:
        with self.instance.store.session() as session:
            return list(reversed(session.list_attempts(**filters)))

    def call(self, workload: str, data: dict[str, Any], actor: str = "user:alex") -> Any:
        return self.llm.gateway.call(workload, data, actor)


def make_rig(state: Path, **options: Any) -> Rig:
    factory = FakeFactory()
    names = options.pop("name_finder", None) or FakeNameFinder({})
    claimed = claim(state, llm_factory=factory, name_finder=names, **options)
    rig = Rig(claimed, factory, names)
    rig.llm.registry.register(SUMMARY)
    rig.llm.registry.register(EXTRACT)
    return rig


def stored_service(
    instance: Instance,
    name: str,
    base_url: str,
    api_key: str = "",
    models: tuple[ModelInfo, ...] = (),
    kind: str = "openai_compatible",
) -> Service:
    """A service written straight to the database, without asking it for its models: for tests
    whose instance has no fake provider (the web API's)."""
    fields = check_service(name, kind, base_url)
    by = instance.attribution("user:alex")
    with instance.store.session() as session:
        tied = instance.instance_id if fields.local else None
        service_id = session.add_service(fields, api_key or None, tied, by)
        session.set_models(service_id, list(models or (ModelInfo("m", "m"),)), by.at)
        found = session.get_service(service_id)
    assert found is not None
    return found


MESSAGE_TEXTS = ("A first synthetic text.", "A second synthetic text.", "A third one.")
"""Three texts for an embedding call (LLM-018)."""
