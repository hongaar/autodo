"""The contract every LLM provider passes (LLM-010.c, design D8).

A harness sets a provider up in five situations: a valid answer, a server that is down, a
redirect to a host the connection did not declare, an answer that is not JSON, and a successful
answer without model output (LLM-010.d). The checks
are the same for every provider.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import AbstractContextManager
from typing import Any, Protocol

import pytest

from autodo.ports.llm import (
    HostRefused,
    LlmProvider,
    ModelRequest,
    ProviderError,
    Unreachable,
)

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"summary": {"type": "string"}, "confidence": {"type": "number"}},
    "required": ["summary", "confidence"],
}
REQUEST = ModelRequest(
    "test.summary",
    "Summarise the message in one sentence.",
    json.dumps({"subject": "Synthetic subject", "body": "Synthetic body text."}),
    SCHEMA,
)
ANSWER = {"summary": "A synthetic summary.", "confidence": 0.9}
NOT_JSON = "this is not json"
ERROR_BODY = {"error": "Unexpected endpoint or method. (POST /chat/completions)"}


class Harness(Protocol):
    name: str

    def answering(self, answer: dict[str, Any]) -> AbstractContextManager[LlmProvider]: ...
    def down(self) -> AbstractContextManager[LlmProvider]: ...
    def redirecting(self) -> AbstractContextManager[LlmProvider]: ...
    def not_json(self) -> AbstractContextManager[LlmProvider]: ...
    def no_output(self) -> AbstractContextManager[LlmProvider]: ...


def run_contract(harness: Harness) -> Iterator[str]:
    """Run every case; yields each case's name as it passes."""
    with harness.answering(ANSWER) as provider:
        answer = provider.complete(REQUEST)
        assert json.loads(answer.text) == ANSWER
        assert answer.tokens_in > 0
        assert answer.tokens_out > 0
        assert answer.body
        yield "answer"
    with harness.down() as provider, pytest.raises(Unreachable) as down:
        provider.complete(REQUEST)
    assert "Synthetic" not in str(down.value)
    yield "unreachable"
    with harness.redirecting() as provider, pytest.raises(HostRefused):
        provider.complete(REQUEST)
    yield "host refused"
    with harness.not_json() as provider:
        answer = provider.complete(REQUEST)
        assert answer.text == NOT_JSON
        yield "not json"
    with harness.no_output() as provider, pytest.raises(ProviderError) as empty:
        provider.complete(REQUEST)
    assert "Unexpected" not in str(empty.value)
    yield "no output"
