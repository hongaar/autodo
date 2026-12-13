"""A scripted provider for development and tests (LLM-011, design D9). Never offered in the UI."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from autodo.ports.llm import (
    EmbedAnswer,
    EmbedRequest,
    LlmProvider,
    ModelAnswer,
    ModelInfo,
    ModelRequest,
    ProviderError,
    ProviderFailure,
    Service,
    Target,
    Unreachable,
)

Script = (
    str
    | dict[str, Any]
    | ModelAnswer
    | ProviderFailure
    | Callable[[ModelRequest], "str | dict[str, Any]"]
)


def request_body(request: ModelRequest) -> bytes:
    return json.dumps(
        {
            "workload": request.workload,
            "instructions": request.instructions,
            "input": request.input_json,
            "schema": request.output_schema,
        },
        sort_keys=True,
    ).encode()


Embedder = Callable[[str], "tuple[float, ...] | list[float]"]
WORD = re.compile(r"\w+")
DIMENSIONS = 32


def word_vector(text: str) -> tuple[float, ...]:
    """A deterministic bag-of-words vector: texts sharing words are close (tests only)."""
    vector = [0.0] * DIMENSIONS
    for word in WORD.findall(text.lower()):
        digest = hashlib.sha256(word.encode()).digest()
        vector[digest[0] % DIMENSIONS] += 1.0
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return tuple(x / norm for x in vector)


def embed_body(request: EmbedRequest) -> bytes:
    return json.dumps(
        {"workload": request.workload, "texts": list(request.texts)}, sort_keys=True
    ).encode()


@dataclass
class FakeModel:
    """Answers in order; the last answer repeats. Records every request it received."""

    answers: list[Script] = field(default_factory=list[Script])
    tokens_in: int = 100
    tokens_out: int = 20
    latency_ms: int = 5
    received: list[ModelRequest] = field(default_factory=list[ModelRequest])
    embedder: Embedder | None = None
    """Turns a text into a vector; ``None`` uses :func:`word_vector`."""
    embedded: list[EmbedRequest] = field(default_factory=list[EmbedRequest])
    embed_failure: ProviderFailure | None = None

    def complete(self, request: ModelRequest) -> ModelAnswer:
        self.received.append(request)
        if not self.answers:
            raise Unreachable("the fake model has no answers", request_body(request))
        item = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(item, ProviderFailure):
            item.body = request_body(request)
            raise item
        if isinstance(item, ModelAnswer):
            return replace(item, body=request_body(request))
        if callable(item):
            item = item(request)
        text = item if isinstance(item, str) else json.dumps(item)
        return ModelAnswer(
            text, self.tokens_in, self.tokens_out, self.latency_ms, request_body(request)
        )

    def embed(self, request: EmbedRequest) -> EmbedAnswer:
        self.embedded.append(request)
        if self.embed_failure is not None:
            self.embed_failure.body = embed_body(request)
            raise self.embed_failure
        make = self.embedder or word_vector
        vectors = tuple(tuple(float(x) for x in make(t)) for t in request.texts)
        tokens = sum(len(WORD.findall(t)) for t in request.texts)
        return EmbedAnswer(vectors, tokens, self.latency_ms, embed_body(request))

    def embedded_texts(self) -> list[str]:
        return [t for r in self.embedded for t in r.texts]

    def received_text(self) -> str:
        return "\n".join(r.instructions + "\n" + r.input_json for r in self.received)


@dataclass
class FakeFactory:
    """Fake models by model id, else by service name; anything else is unreachable.

    ``lists`` holds each service's model list by service name; a service without one lists a
    model per fake registered under its name, and a :class:`ProviderFailure` there is raised.
    """

    models: dict[str, FakeModel] = field(default_factory=dict[str, FakeModel])
    lists: dict[str, "list[ModelInfo] | ProviderFailure"] = field(
        default_factory=dict[str, "list[ModelInfo] | ProviderFailure"]
    )
    keys: dict[tuple[str, str], str] = field(default_factory=dict[tuple[str, str], str])
    """Sign-in codes and their verifiers, and the key each is exchanged for (CON-017)."""
    exchanged: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])

    def model(self, name: str, *answers: Script, **kwargs: Any) -> FakeModel:
        fake = FakeModel(list(answers), **kwargs)
        self.models[name] = fake
        return fake

    def provider(self, target: Target, timeout_s: float) -> LlmProvider:
        del timeout_s
        return self.models.get(target.model_id) or self.models.get(target.name) or FakeModel()

    def list_models(self, service: Service, timeout_s: float) -> list[ModelInfo]:
        del timeout_s
        found = self.lists.get(service.name)
        if isinstance(found, ProviderFailure):
            raise found
        if found is not None:
            return list(found)
        if service.name in self.models:
            return [ModelInfo(service.name, service.name)]
        raise Unreachable(f"{service.name} does not answer")

    def exchange_code(self, base_url: str, code: str, verifier: str, timeout_s: float) -> str:
        del base_url, timeout_s
        self.exchanged.append((code, verifier))
        key = self.keys.pop((code, verifier), None)
        if key is None:
            raise ProviderError("the code was refused (HTTP 403)", status=403)
        return key
