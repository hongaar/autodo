"""LLM providers: the shared contract, the two SDK adapters, the host guard and replay.

LLM-010.a/b/c/d, LLM-017.a/b/c, LLM-022.a/b, LLM-011.a, CON-002.a/b.
"""

from __future__ import annotations

import dataclasses
import json
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import httpx2
import pytest

from autodo.adapters.llm.fake import FakeModel
from autodo.adapters.llm.http import HostGuard
from autodo.adapters.llm.record_replay import ReplayProvider, cassette_key
from autodo.adapters.llm.sdk import AnthropicProvider, OpenAICompatible
from autodo.ports.llm import (
    EmbedRequest,
    HostRefused,
    LlmProvider,
    NoCassette,
    ProviderError,
    Unreachable,
)
from tests.contract.llm_provider_contract import (
    ANSWER,
    ERROR_BODY,
    NOT_JSON,
    REQUEST,
    SCHEMA,
    Harness,
    run_contract,
)
from tests.fixtures.llm_servers import (
    Reply,
    anthropic_reply,
    api_server,
    embeddings_reply,
    openai_reply,
)
from tests.fixtures.ports import closed_port

CASSETTES = Path(__file__).parents[1] / "fixtures" / "synthetic" / "llm" / "cassettes"
OTHER = "https://other.example.net/v1/next"


class SdkHarness:
    def __init__(self, name: str) -> None:
        self.name = name

    def _provider(self, base: str) -> LlmProvider:
        if self.name == "anthropic":
            return AnthropicProvider(base, "test-model", "sk-test-key", 5)
        return OpenAICompatible(base + "/v1", "test-model", None, 5)

    def _reply(self, answer: Any = None, text: str | None = None) -> Reply:
        if self.name == "anthropic":
            return anthropic_reply(answer, text)
        return openai_reply(text if text is not None else json.dumps(answer))

    @contextmanager
    def answering(self, answer: dict[str, Any]) -> Iterator[LlmProvider]:
        with api_server(self._reply(answer)) as server:
            yield self._provider(server.url)

    @contextmanager
    def down(self) -> Iterator[LlmProvider]:
        with closed_port() as port:
            yield self._provider(f"http://127.0.0.1:{port}")

    @contextmanager
    def redirecting(self) -> Iterator[LlmProvider]:
        with api_server(Reply(307, {}, {"location": OTHER})) as server:
            yield self._provider(server.url)

    @contextmanager
    def not_json(self) -> Iterator[LlmProvider]:
        with api_server(self._reply(text=NOT_JSON)) as server:
            yield self._provider(server.url)

    @contextmanager
    def no_output(self) -> Iterator[LlmProvider]:
        with api_server(Reply(200, ERROR_BODY)) as server:
            yield self._provider(server.url)


class FakeHarness:
    name = "fake"

    @contextmanager
    def answering(self, answer: dict[str, Any]) -> Iterator[LlmProvider]:
        yield FakeModel([answer])

    @contextmanager
    def down(self) -> Iterator[LlmProvider]:
        yield FakeModel([Unreachable("the model could not connect")])

    @contextmanager
    def redirecting(self) -> Iterator[LlmProvider]:
        yield FakeModel([HostRefused("refused a redirect to other.example.net")])

    @contextmanager
    def not_json(self) -> Iterator[LlmProvider]:
        yield FakeModel([NOT_JSON])

    @contextmanager
    def no_output(self) -> Iterator[LlmProvider]:
        yield FakeModel([ProviderError("the server answered without a model output")])


class ReplayHarness:
    """Cassettes written to a temporary folder for each situation."""

    name = "record_replay"

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    @contextmanager
    def _with(self, record: dict[str, Any]) -> Iterator[LlmProvider]:
        provider = ReplayProvider(self.folder, "openai_compatible", "test-model")
        provider.path(REQUEST).parent.mkdir(parents=True, exist_ok=True)
        provider.path(REQUEST).write_text(json.dumps(record))
        yield provider

    def answering(self, answer: dict[str, Any]) -> Any:
        return self._with(
            {"answer": {"text": json.dumps(answer), "tokens_in": 12, "tokens_out": 7}}
        )

    def down(self) -> Any:
        return self._with({"error": "unreachable", "message": "the model could not connect"})

    def redirecting(self) -> Any:
        return self._with({"error": "host_refused", "message": "refused a redirect"})

    def not_json(self) -> Any:
        return self._with({"answer": {"text": NOT_JSON, "tokens_in": 12, "tokens_out": 7}})

    def no_output(self) -> Any:
        return self._with(
            {"error": "provider_error", "message": "the server answered without a model output"}
        )


def harnesses(tmp: Path) -> list[Harness]:
    return [
        SdkHarness("openai_compatible"),
        SdkHarness("anthropic"),
        FakeHarness(),
        ReplayHarness(tmp),
    ]


@pytest.mark.spec("LLM-010.c")
@pytest.mark.parametrize("which", ["openai_compatible", "anthropic", "fake", "record_replay"])
def test_every_provider_passes_the_contract(which: str, tmp_path: Path) -> None:
    harness = next(h for h in harnesses(tmp_path) if h.name == which)
    assert list(run_contract(harness)) == [
        "answer",
        "unreachable",
        "host refused",
        "not json",
        "no output",
    ]


@pytest.mark.spec("LLM-010.a")
def test_openai_compatible_sends_the_schema_and_reads_tokens() -> None:
    with api_server(openai_reply(json.dumps(ANSWER), tokens_in=321, tokens_out=45)) as server:
        provider = OpenAICompatible(server.url + "/v1", "small-local", None, 5)
        answer = provider.complete(REQUEST)
    sent = server.received[0]
    assert sent.path == "/v1/chat/completions"
    body = sent.json
    assert body["model"] == "small-local"
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["schema"] == SCHEMA
    assert body["messages"][1]["content"] == REQUEST.input_json
    assert json.loads(answer.text) == ANSWER
    assert (answer.tokens_in, answer.tokens_out) == (321, 45)
    assert answer.body == sent.body


@pytest.mark.spec("LLM-010.b")
def test_anthropic_forces_a_tool_with_the_schema() -> None:
    with api_server(anthropic_reply(ANSWER, tokens_in=222, tokens_out=33)) as server:
        provider = AnthropicProvider(server.url, "large-1", "sk-test-key", 5)
        answer = provider.complete(REQUEST)
    sent = server.received[0]
    assert sent.path == "/v1/messages"
    body = sent.json
    assert body["tools"][0]["input_schema"] == SCHEMA
    assert body["tool_choice"] == {"type": "tool", "name": "answer"}
    assert json.loads(answer.text) == ANSWER
    assert (answer.tokens_in, answer.tokens_out) == (222, 33)


@pytest.mark.spec("LLM-010.d")
def test_an_error_in_a_successful_answer_suggests_v1() -> None:
    with api_server(Reply(200, ERROR_BODY)) as server:
        provider = OpenAICompatible(server.url, "small-local", None, 5)
        with pytest.raises(ProviderError) as error:
            provider.complete(REQUEST)
    message = str(error.value)
    assert "without a model output" in message and "/v1" in message
    assert "Unexpected" not in message
    with api_server(Reply(200, ERROR_BODY)) as server:
        provider = OpenAICompatible(server.url + "/v1", "small-local", None, 5)
        with pytest.raises(ProviderError) as error:
            provider.complete(REQUEST)
    assert "/v1" not in str(error.value)


@pytest.mark.spec("LLM-010.a")
@pytest.mark.parametrize("kind", ["openai_compatible", "anthropic"])
def test_an_answer_at_the_output_limit_is_marked(kind: str) -> None:
    if kind == "anthropic":
        reply = anthropic_reply(ANSWER)
        reply.body["stop_reason"] = "max_tokens"
    else:
        reply = openai_reply('{"summary": "A synth')
        reply.body["choices"][0]["finish_reason"] = "length"
    with api_server(reply) as server:
        provider = SdkHarness(kind)._provider(server.url)  # pyright: ignore[reportPrivateUsage]
        assert provider.complete(REQUEST).truncated


@pytest.mark.spec("LLM-017.a")
def test_thinking_off_reaches_an_openai_compatible_server() -> None:
    with api_server(openai_reply(json.dumps(ANSWER))) as server:
        OpenAICompatible(server.url + "/v1", "small-local", None, 5).complete(REQUEST)
    assert server.received[0].json["reasoning_effort"] == "none"


@pytest.mark.spec("LLM-017.b")
def test_thinking_off_reaches_anthropic() -> None:
    with api_server(anthropic_reply(ANSWER)) as server:
        AnthropicProvider(server.url, "small-1", "sk-test-key", 5).complete(REQUEST)
    assert server.received[0].json["thinking"] == {"type": "disabled"}


@pytest.mark.spec("LLM-022.a")
def test_thinking_from_an_openai_compatible_server() -> None:
    reply = openai_reply(json.dumps(ANSWER))
    reply.body["choices"][0]["message"]["reasoning_content"] = "Look in Papers first."
    with api_server(reply) as server:
        answer = OpenAICompatible(server.url + "/v1", "small-local", None, 5).complete(REQUEST)
    assert answer.thinking == "Look in Papers first."
    assert json.loads(answer.text) == ANSWER


@pytest.mark.spec("LLM-022.b")
def test_thinking_from_anthropic() -> None:
    reply = anthropic_reply(ANSWER)
    thought = {"type": "thinking", "thinking": "Look in Papers first.", "signature": "sig"}
    reply.body["content"].insert(0, thought)
    with api_server(reply) as server:
        answer = AnthropicProvider(server.url, "small-1", "sk-test-key", 5).complete(REQUEST)
    assert answer.thinking == "Look in Papers first."
    assert json.loads(answer.text) == ANSWER


@pytest.mark.spec("LLM-017.c")
@pytest.mark.parametrize("kind", ["openai_compatible", "anthropic"])
def test_a_refused_thinking_setting_is_dropped(kind: str) -> None:
    param = "thinking" if kind == "anthropic" else "reasoning_effort"
    harness = SdkHarness(kind)
    good = harness._reply(ANSWER)  # pyright: ignore[reportPrivateUsage]
    refused = Reply(400, {"error": {"message": f"unknown parameter {param}"}})
    with api_server() as server:
        server.reply = lambda request: (  # type: ignore[method-assign]
            server.received.append(request) or (refused if param in request.json else good)
        )
        answer = harness._provider(server.url).complete(REQUEST)  # pyright: ignore[reportPrivateUsage]
    assert [param in r.json for r in server.received] == [True, False]
    assert json.loads(answer.text) == ANSWER


@pytest.mark.spec("LLM-017.d")
@pytest.mark.parametrize("kind", ["openai_compatible", "anthropic"])
def test_thinking_on_leaves_the_parameter_out(kind: str) -> None:
    harness = SdkHarness(kind)
    thinking = dataclasses.replace(REQUEST, thinking=True, max_output_tokens=4096)
    with api_server(harness._reply(ANSWER)) as server:  # pyright: ignore[reportPrivateUsage]
        harness._provider(server.url).complete(thinking)  # pyright: ignore[reportPrivateUsage]
    body = server.received[0].json
    assert "reasoning_effort" not in body and "thinking" not in body
    assert body["max_tokens"] == 4096


class Recording(httpx2.BaseTransport):
    """Stands in for the network: records every request that reaches it."""

    def __init__(self, response: httpx2.Response | None = None) -> None:
        self.requests: list[httpx2.Request] = []
        self.response = response or httpx2.Response(200, json={})

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self.response


@pytest.mark.spec("CON-002.a")
def test_another_host_is_refused_before_sending() -> None:
    network = Recording()
    guard = HostGuard("https://llm.example.com/v1", network)
    client = httpx2.Client(transport=guard)
    with pytest.raises(HostRefused, match=r"other\.example\.net"):
        client.post("https://other.example.net/v1/chat/completions", content=b"secret payload")
    assert network.requests == []
    client.post("https://llm.example.com/v1/chat/completions", content=b"{}")
    assert [r.url.host for r in network.requests] == ["llm.example.com"]


@pytest.mark.spec("CON-002.b")
@pytest.mark.parametrize("kind", ["openai_compatible", "anthropic"])
def test_redirects_to_another_host_are_not_followed(kind: str) -> None:
    network = Recording(httpx2.Response(307, headers={"location": OTHER}))
    if kind == "anthropic":
        provider: Any = AnthropicProvider("https://llm.example.com", "m", "k", 5, network)
    else:
        provider = OpenAICompatible("https://llm.example.com/v1", "m", "k", 5, network)
    with pytest.raises(HostRefused, match=r"other\.example\.net"):
        provider.complete(REQUEST)
    assert [r.url.host for r in network.requests] == ["llm.example.com"]


def test_other_errors_hide_the_provider_text() -> None:
    echoed = Reply(401, {"error": {"message": "bad key sk-test-key in Authorization"}})
    with api_server(echoed) as server:
        provider = AnthropicProvider(server.url, "m", "sk-test-key", 5)
        with pytest.raises(ProviderError) as error:
            provider.complete(REQUEST)
    assert str(error.value) == "the provider answered HTTP 401"


@pytest.mark.spec("LLM-011.a")
def test_replay_without_a_cassette_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[object] = []
    monkeypatch.setattr(socket.socket, "connect", lambda *a: opened.append(a))  # pyright: ignore[reportUnknownLambdaType]
    provider = ReplayProvider(tmp_path, "openai_compatible", "test-model")
    with pytest.raises(NoCassette) as missing:
        provider.complete(REQUEST)
    key = cassette_key("openai_compatible", "test-model", REQUEST)
    assert key in str(missing.value)
    assert opened == []


@pytest.mark.spec("LLM-011.a")
def test_committed_cassettes_replay() -> None:
    provider = ReplayProvider(CASSETTES, "openai_compatible", "test-model")
    answer = provider.complete(REQUEST)
    assert json.loads(answer.text) == ANSWER


def test_recording_needs_the_opt_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inner = FakeModel([ANSWER])
    provider = ReplayProvider(tmp_path, "openai_compatible", "test-model", record=inner)
    monkeypatch.delenv("AUTODO_LLM_RECORD", raising=False)
    with pytest.raises(NoCassette):
        provider.complete(REQUEST)
    assert inner.received == []
    monkeypatch.setenv("AUTODO_LLM_RECORD", "1")
    assert json.loads(provider.complete(REQUEST).text) == ANSWER
    assert provider.path(REQUEST).exists()
    monkeypatch.delenv("AUTODO_LLM_RECORD")
    assert json.loads(provider.complete(REQUEST).text) == ANSWER


# ── embeddings (LLM-019, CON-015) ─────────────────────────────────────────
EMBED = EmbedRequest("index.embed", ("A first synthetic text.", "A second synthetic text."))


@pytest.mark.spec("LLM-019.a")
def test_openai_compatible_embeds_at_the_embeddings_path() -> None:
    with api_server(embeddings_reply([0.1, 0.2, 0.3], [0.3, 0.2, 0.1], tokens_in=17)) as server:
        provider = OpenAICompatible(server.url + "/v1", "embed-local", None, 5)
        answer = provider.embed(EMBED)
    sent = server.received[0]
    assert sent.path == "/v1/embeddings"
    assert sent.json["model"] == "embed-local"
    assert sent.json["input"] == list(EMBED.texts)
    assert sent.json["encoding_format"] == "float"
    assert [list(v) for v in answer.vectors] == [
        pytest.approx([0.1, 0.2, 0.3]),
        pytest.approx([0.3, 0.2, 0.1]),
    ]
    assert answer.tokens_in == 17
    assert answer.body == sent.body


@pytest.mark.spec("LLM-019.b")
def test_too_few_vectors_is_a_provider_error() -> None:
    three = EmbedRequest("index.embed", ("one", "two", "three"))
    with api_server(embeddings_reply([0.1], [0.2])) as server:
        provider = OpenAICompatible(server.url + "/v1", "embed-local", None, 5)
        with pytest.raises(ProviderError) as error:
            provider.embed(three)
    assert str(error.value) == "the answer held 2 vectors for 3 texts"


@pytest.mark.spec("CON-015.b")
def test_anthropic_cannot_embed() -> None:
    provider = AnthropicProvider("https://api.example.com", "large-1", "sk-test-key", 5)
    with pytest.raises(ProviderError):
        provider.embed(EMBED)


def test_the_doubles_embed(tmp_path: Path) -> None:
    fake = FakeModel()
    got = fake.embed(EMBED)
    assert len(got.vectors) == 2 and got.body
    replay = ReplayProvider(tmp_path, "openai_compatible", "embed-local")
    with pytest.raises(NoCassette):
        replay.embed(EMBED)
    replay.embed_path(EMBED).write_text(
        json.dumps({"answer": {"vectors": [[1.0, 0.0], [0.0, 1.0]], "tokens_in": 4}})
    )
    assert replay.embed(EMBED).vectors == ((1.0, 0.0), (0.0, 1.0))
