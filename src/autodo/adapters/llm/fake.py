"""A scripted provider for development and tests (LLM-011, design D9). Never offered in the UI."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from autodo.ports.llm import (
    Connection,
    LlmProvider,
    ModelAnswer,
    ModelRequest,
    ProviderFailure,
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


@dataclass
class FakeModel:
    """Answers in order; the last answer repeats. Records every request it received."""

    answers: list[Script] = field(default_factory=list[Script])
    tokens_in: int = 100
    tokens_out: int = 20
    latency_ms: int = 5
    received: list[ModelRequest] = field(default_factory=list[ModelRequest])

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

    def received_text(self) -> str:
        return "\n".join(r.instructions + "\n" + r.input_json for r in self.received)


@dataclass
class FakeFactory:
    """Fake models by connection name; an unknown name is unreachable."""

    models: dict[str, FakeModel] = field(default_factory=dict[str, FakeModel])

    def model(self, name: str, *answers: Script, **kwargs: Any) -> FakeModel:
        fake = FakeModel(list(answers), **kwargs)
        self.models[name] = fake
        return fake

    def provider(self, connection: Connection, timeout_s: float) -> LlmProvider:
        del timeout_s
        return self.models.get(connection.name) or FakeModel()
