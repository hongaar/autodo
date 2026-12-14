"""Providers over the official ``openai`` and ``anthropic`` SDKs (LLM-010, design D8).

Errors become messages built from the error type and HTTP status only: SDK exception text can
hold request headers, and with them the API key (CON-003, design D5).
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from typing import Any, cast

import anthropic
import httpx2 as httpx
import openai

from autodo.adapters.llm.http import HostGuard, guarded_client
from autodo.ports.llm import (
    EmbedAnswer,
    EmbedRequest,
    HostRefused,
    ModelAnswer,
    ModelRequest,
    ProviderError,
    ProviderFailure,
    Unreachable,
)

NO_KEY = "not-set"
"""Local runtimes need no key, but the SDKs insist on one."""

HTTP_BAD_REQUEST = 400
NO_OUTPUT = "the server answered without a model output"
V1_HINT = "; check the address, which usually ends in /v1"


def _no_output(guard: HostGuard, ms: int, hint: str = "") -> ProviderError:
    """A 2xx answer that holds no model output, such as an error object (LLM-010.d).

    The server's own text is never repeated: it can echo request headers (design D5).
    """
    return ProviderError(NO_OUTPUT + hint, guard.last_body, ms)


def _cause(exc: BaseException) -> BaseException | None:
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        if isinstance(current, ProviderFailure):
            return current
        seen.add(id(current))
        current = current.__cause__ or current.__context__
    return None


def _call[T](
    guard: HostGuard,
    work: Callable[[], T],
    connection_error: tuple[type[Exception], ...],
    status_error: type[Exception],
) -> tuple[T, int]:
    start = time.monotonic()

    def elapsed() -> int:
        return round((time.monotonic() - start) * 1000)

    try:
        result = work()
    except connection_error as exc:
        cause = _cause(exc)
        if isinstance(cause, HostRefused):
            raise HostRefused(str(cause), cause.body or guard.last_body, elapsed()) from None
        kind = "timed out" if "Timeout" in type(exc).__name__ else "could not connect"
        raise Unreachable(f"the model {kind}", guard.last_body, elapsed()) from None
    except status_error as exc:
        status = int(getattr(exc, "status_code", 0))
        if status >= 500 or status == 429:
            raise Unreachable(
                f"the provider answered HTTP {status}", guard.last_body, elapsed()
            ) from None
        raise ProviderError(
            f"the provider answered HTTP {status}", guard.last_body, elapsed(), status
        ) from None
    return result, elapsed()


def _refused(exc: ProviderError, sent: bool) -> bool:
    """A server that refuses the thinking parameter is asked again without it (LLM-017.c)."""
    return sent and exc.status == HTTP_BAD_REQUEST


def _reasoning(message: Any) -> str:
    """Thinking text of a chat completion: ``reasoning_content`` (LM Studio, vLLM, DeepSeek) or
    ``reasoning`` (Ollama, OpenRouter), whichever the server sent (LLM-022)."""
    extra = cast("dict[str, Any]", getattr(message, "model_extra", None) or {})
    for key in ("reasoning_content", "reasoning"):
        value: object = getattr(message, key, None) or extra.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


class OpenAICompatible:
    """OpenAI, Ollama, LM Studio, OpenRouter, Mistral, vLLM: anything with chat completions."""

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str | None,
        timeout_s: float,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.model = model
        self.hint = "" if base_url.rstrip("/").endswith("/v1") else V1_HINT
        http, self.guard = guarded_client(base_url, timeout_s, transport)
        self.client = openai.OpenAI(
            api_key=api_key or NO_KEY,
            base_url=base_url,
            max_retries=0,
            timeout=timeout_s,
            http_client=http,
        )

    def complete(self, request: ModelRequest) -> ModelAnswer:
        # Thinking off is ``reasoning_effort: "none"`` (LM Studio, Ollama, OpenAI); on is the
        # model's own default (LLM-017).
        extra = {} if request.thinking else {"reasoning_effort": "none"}

        def work(extra_body: dict[str, Any]) -> Any:
            return self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": request.instructions},
                    {"role": "user", "content": request.input_json},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": request.workload.replace(".", "_"),
                        "schema": request.output_schema,
                        "strict": False,
                    },
                },
                max_tokens=request.max_output_tokens,
                extra_body=extra_body or None,
            )

        def send(extra_body: dict[str, Any]) -> tuple[Any, int]:
            return _call(
                self.guard,
                lambda: work(extra_body),
                (openai.APIConnectionError,),
                openai.APIStatusError,
            )

        try:
            response, ms = send(extra)
        except ProviderError as exc:
            if not _refused(exc, bool(extra)):
                raise
            response, ms = send({})
        choices = getattr(response, "choices", None)
        if not choices:
            raise _no_output(self.guard, ms, self.hint)
        choice = choices[0]
        usage = response.usage
        return ModelAnswer(
            choice.message.content or "",
            int(usage.prompt_tokens) if usage else 0,
            int(usage.completion_tokens) if usage else 0,
            ms,
            self.guard.last_body or b"",
            truncated=choice.finish_reason == "length",
            thinking=_reasoning(choice.message),
        )

    def embed(self, request: EmbedRequest) -> EmbedAnswer:
        """Vectors from ``/embeddings`` (LLM-019); floats, not the SDK's base64 default."""
        response, ms = _call(
            self.guard,
            lambda: self.client.embeddings.create(
                model=self.model, input=list(request.texts), encoding_format="float"
            ),
            (openai.APIConnectionError,),
            openai.APIStatusError,
        )
        data = getattr(response, "data", None)
        if not data:
            raise _no_output(self.guard, ms, self.hint)
        if len(data) != len(request.texts):
            raise ProviderError(
                f"the answer held {len(data)} vectors for {len(request.texts)} texts",
                self.guard.last_body,
                ms,
            )
        ordered = sorted(data, key=lambda d: int(getattr(d, "index", 0)))
        vectors = tuple(tuple(float(x) for x in d.embedding) for d in ordered)
        usage = getattr(response, "usage", None)
        return EmbedAnswer(
            vectors,
            int(usage.prompt_tokens) if usage else 0,
            ms,
            self.guard.last_body or b"",
        )


class AnthropicProvider:
    """The Anthropic messages API; one forced tool carries the output schema."""

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str | None,
        timeout_s: float,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.model = model
        http, self.guard = guarded_client(base_url, timeout_s, transport)
        self.client = anthropic.Anthropic(
            api_key=api_key or NO_KEY,
            base_url=base_url,
            max_retries=0,
            timeout=timeout_s,
            http_client=http,
        )

    def complete(self, request: ModelRequest) -> ModelAnswer:
        # Thinking off is ``{"type": "disabled"}``; on leaves it out, so current models run
        # adaptive thinking (LLM-017).
        extra = {} if request.thinking else {"thinking": {"type": "disabled"}}

        def work(extra_body: dict[str, Any]) -> Any:
            return self.client.messages.create(
                model=self.model,
                max_tokens=request.max_output_tokens,
                system=request.instructions,
                messages=[{"role": "user", "content": request.input_json}],
                tools=[
                    {
                        "name": "answer",
                        "description": "Give the answer in this structure.",
                        "input_schema": request.output_schema,
                    }
                ],
                tool_choice={"type": "tool", "name": "answer"},
                extra_body=extra_body or None,
            )

        def send(extra_body: dict[str, Any]) -> tuple[Any, int]:
            return _call(
                self.guard,
                lambda: work(extra_body),
                (anthropic.APIConnectionError,),
                anthropic.APIStatusError,
            )

        try:
            response, ms = send(extra)
        except ProviderError as exc:
            if not _refused(exc, bool(extra)):
                raise
            response, ms = send({})
        content = getattr(response, "content", None)
        if not content:
            raise _no_output(self.guard, ms)
        text, thinking = "", ""
        for block in content:
            if block.type == "thinking":
                thinking += str(getattr(block, "thinking", "") or "")
                continue
            if block.type == "tool_use":
                text = json.dumps(block.input)
                break
            if block.type == "text":
                text += block.text
        usage = response.usage
        return ModelAnswer(
            text,
            int(usage.input_tokens),
            int(usage.output_tokens),
            ms,
            self.guard.last_body or b"",
            truncated=response.stop_reason == "max_tokens",
            thinking=thinking.strip(),
        )

    def embed(self, request: EmbedRequest) -> EmbedAnswer:
        """Anthropic has no embeddings API (CON-015.b)."""
        raise ProviderError("this kind of connection cannot make vectors")
