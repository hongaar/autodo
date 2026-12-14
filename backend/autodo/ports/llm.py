"""The LLM provider port and the gateway's records (ADR 0020).

Providers know nothing about workloads or redaction: they send one request to one model and
report what came back. Everything that decides privacy lives in ``core/llm``.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol

from autodo.ports.store import Attribution


class ProviderKind(StrEnum):
    """The kinds of AI service a user can add (CON-001). The test doubles are not among them."""

    OPENAI_COMPATIBLE = "openai_compatible"
    ANTHROPIC = "anthropic"
    OPENROUTER = "openrouter"


class PriceSource(StrEnum):
    """Where a model's price comes from, first that has one wins (CON-019)."""

    TYPED = "typed"
    SERVICE = "service"
    LIST = "list"
    FREE = "free"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ModelRequest:
    workload: str
    instructions: str
    input_json: str
    """The (redacted, for a cloud model) input as JSON text."""
    output_schema: dict[str, Any]
    max_output_tokens: int = 1024
    thinking: bool = False
    """Whether the model may think first; off unless a workload turns it on (LLM-017)."""


@dataclass(frozen=True, slots=True)
class ModelAnswer:
    text: str
    """The model's answer as text; the router parses and validates it."""
    tokens_in: int
    tokens_out: int
    duration_ms: int
    body: bytes
    """The exact request body sent (its SHA-256 goes into the egress log)."""
    truncated: bool = False
    """The answer stopped at the output limit (LLM-010, LLM-015)."""
    thinking: str = ""
    """The model's thinking text, when it returned some (LLM-022)."""


@dataclass(frozen=True, slots=True)
class EmbedRequest:
    """Texts to turn into vectors with one model (LLM-018)."""

    workload: str
    texts: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class EmbedAnswer:
    vectors: tuple[tuple[float, ...], ...]
    """One vector per text, in order."""
    tokens_in: int
    duration_ms: int
    body: bytes
    """The exact request body sent (its SHA-256 goes into the egress log)."""


class ProviderFailure(Exception):
    """A request that produced no answer. ``str()`` never holds provider text or headers."""

    def __init__(
        self, message: str, body: bytes | None = None, duration_ms: int = 0, status: int = 0
    ) -> None:
        super().__init__(message)
        self.body = body
        self.duration_ms = duration_ms
        self.status = status
        """The HTTP status the provider answered, or 0."""


class Unreachable(ProviderFailure):
    """Connection refused, timeout, ``5xx`` or ``429`` (LLM-006)."""


class HostRefused(ProviderFailure):
    """A request or redirect to a host the connection did not declare (CON-002)."""


class ProviderError(ProviderFailure):
    """Any other answer that isn't a model output, such as a ``401``."""


class NoCassette(ProviderFailure):
    """The replay provider has no recording for this request (LLM-011.a)."""


class LlmProvider(Protocol):
    def complete(self, request: ModelRequest) -> ModelAnswer: ...
    def embed(self, request: EmbedRequest) -> EmbedAnswer: ...


@dataclass(frozen=True, slots=True)
class ModelInfo:
    """One model of an AI service, as its list reports it (CON-021)."""

    id: str
    name: str
    embedding: bool = False
    """An embedding model, only for searching by meaning (CON-015)."""
    price_in_micro: int | None = None
    """Price per million input tokens, in micro-units of the AI currency (LLM-008)."""
    price_out_micro: int | None = None
    price_source: PriceSource = PriceSource.UNKNOWN
    price_checked: str = ""
    """The date the shipped price list was checked, for ``list`` prices (CON-019)."""
    marked: bool = False
    """A user marked it an embedding model; kept when the list is fetched again (CON-015)."""


@dataclass(frozen=True, slots=True)
class Service:
    """An AI service and its models (CON-001, CON-021)."""

    id: int
    name: str
    kind: str
    base_url: str
    host: str
    api_key: str | None
    local: bool
    """On this computer: loopback, a host-gateway name or a private LAN host (CON-001)."""
    tied_instance_id: str | None
    """``None`` for a portable service (CON-004)."""
    created_at: datetime
    created_by: str
    models: tuple[ModelInfo, ...] = ()
    models_at: datetime | None = None
    last_test_at: datetime | None = None
    last_test_ok: bool | None = None
    last_test_message: str = ""
    removed_at: datetime | None = None

    def model(self, model_id: str) -> ModelInfo | None:
        return next((m for m in self.models if m.id == model_id), None)

    def usable_on(self, instance_id: str) -> bool:
        return self.removed_at is None and self.tied_instance_id in (None, instance_id)


@dataclass(frozen=True, slots=True)
class ServiceFields:
    """What a user enters for a service; validated in core (CON-001)."""

    name: str
    kind: str
    base_url: str
    host: str
    local: bool


@dataclass(frozen=True, slots=True)
class Target:
    """One model of one service: what a request is sent to (LLM-020)."""

    service: Service
    model: ModelInfo

    @property
    def id(self) -> int:
        return self.service.id

    @property
    def name(self) -> str:
        return self.service.name

    @property
    def kind(self) -> str:
        return self.service.kind

    @property
    def base_url(self) -> str:
        return self.service.base_url

    @property
    def host(self) -> str:
        return self.service.host

    @property
    def api_key(self) -> str | None:
        return self.service.api_key

    @property
    def model_id(self) -> str:
        return self.model.id

    @property
    def is_local(self) -> bool:
        return self.service.local

    @property
    def key(self) -> str:
        """How the setting names this model: ``<service id>/<model id>``."""
        return f"{self.service.id}/{self.model.id}"


class ProviderFactory(Protocol):
    def provider(self, target: Target, timeout_s: float) -> LlmProvider: ...
    def list_models(self, service: Service, timeout_s: float) -> list[ModelInfo]:
        """The models the service reports, without prices from elsewhere (CON-021)."""
        ...

    def exchange_code(self, base_url: str, code: str, verifier: str, timeout_s: float) -> str:
        """An OpenRouter sign-in code and its PKCE verifier exchanged for a key (CON-017)."""
        ...


@dataclass(frozen=True, slots=True)
class Attempt:
    """One request to one model; with ``egress`` it is also an egress log entry (MSC-010)."""

    call_id: str
    workload: str
    service_id: int
    service_name: str
    host: str
    model: str
    outcome: str
    schema_valid: bool
    confidence_pm: int | None
    latency_ms: int
    tokens_in: int
    tokens_out: int
    cost_micro: int
    egress: bool
    fields: tuple[str, ...]
    body_sha256: str
    names_hidden: bool | None
    """For egress: whether the name finder ran (RED-011); ``None`` for a local call."""
    actor: str
    instance_id: str
    at: datetime
    masked: int = 0
    """How many values were replaced by placeholders before sending; never the values (CFG-012)."""


@dataclass(frozen=True, slots=True)
class WaitSummary:
    count: int
    last_reason: str


class LlmSession(Protocol):
    # AI services (CON)
    def add_service(
        self, fields: ServiceFields, api_key: str | None, tied: str | None, by: Attribution
    ) -> int: ...
    def update_service(
        self, service_id: int, fields: ServiceFields, api_key: str | None, by: Attribution
    ) -> None: ...
    def set_models(self, service_id: int, models: list[ModelInfo], at: datetime) -> None: ...
    def remove_service(self, service_id: int, at: datetime) -> None: ...
    def get_service(self, service_id: int) -> Service | None: ...
    def list_services(self, include_removed: bool = False) -> list[Service]: ...
    def record_test(self, service_id: int, at: datetime, ok: bool, message: str) -> None: ...

    # attempts, egress log and costs (LLM-008, LLM-009, MSC-010)
    def add_attempts(self, attempts: list[Attempt]) -> None: ...
    def list_attempts(
        self,
        since: datetime | None = None,
        egress_only: bool = False,
        workload: str | None = None,
        service_id: int | None = None,
        offset: int = 0,
        limit: int | None = None,
    ) -> list[Attempt]: ...
    def attempts_for(self, call_ids: list[str]) -> list[Attempt]: ...
    def count_egress(self, workload: str | None = None, service_id: int | None = None) -> int: ...
    def cost_since(self, since: datetime) -> int: ...

    # waiting (LLM-006)
    def add_wait(
        self, call_id: str, workload: str, reason: str, actor: str, instance_id: str, at: datetime
    ) -> None: ...
    def waits_since(self, since: datetime) -> dict[str, WaitSummary]: ...

    # shared settings
    def get_setting(self, key: str) -> str | None: ...
    def set_setting(self, key: str, value: str, by: Attribution) -> None: ...
    def delete_setting(self, key: str) -> None: ...


class LlmStore(Protocol):
    def session(self) -> AbstractContextManager[LlmSession]: ...
