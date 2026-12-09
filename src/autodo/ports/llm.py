"""The LLM provider port and the gateway's records (ADR 0008, design D1, D4).

Providers know nothing about workloads, policies or redaction: they send one request to one
model and report what came back. Everything that decides privacy lives in ``core/llm``.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol

from autodo.ports.store import Attribution


class ModelClass(StrEnum):
    LOCAL = "local"
    CLOUD_SMALL = "cloud_small"
    CLOUD_LARGE = "cloud_large"


CLASS_ORDER = (ModelClass.LOCAL, ModelClass.CLOUD_SMALL, ModelClass.CLOUD_LARGE)
CLOUD_CLASSES = (ModelClass.CLOUD_SMALL, ModelClass.CLOUD_LARGE)


class ProviderKind(StrEnum):
    """The provider kinds a user can pick (LLM-010). The test doubles are not among them."""

    OPENAI_COMPATIBLE = "openai_compatible"
    ANTHROPIC = "anthropic"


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
    """Connection refused, timeout, ``5xx`` or ``429`` (LLM-005)."""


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
class Connection:
    """A model connection (CON-001)."""

    id: int
    name: str
    kind: str
    base_url: str
    host: str
    model: str
    model_class: ModelClass
    api_key: str | None
    price_in_micro: int | None
    """Price per million input tokens, in micro-units of the LLM currency (LLM-008)."""
    price_out_micro: int | None
    tied_instance_id: str | None
    """``None`` for a portable connection (CON-004)."""
    created_at: datetime
    created_by: str
    last_test_at: datetime | None = None
    last_test_ok: bool | None = None
    last_test_message: str = ""
    removed_at: datetime | None = None
    enabled: bool = True
    """``False`` while a user has switched the model off (CON-007)."""
    embedding: bool = False
    """An embedding model, used only by embedding workloads (CON-015)."""

    @property
    def is_local(self) -> bool:
        return self.model_class is ModelClass.LOCAL

    def usable_on(self, instance_id: str) -> bool:
        return self.removed_at is None and self.tied_instance_id in (None, instance_id)


@dataclass(frozen=True, slots=True)
class ConnectionFields:
    """What a user enters for a connection; validated in core (CON-001)."""

    name: str
    kind: str
    base_url: str
    host: str
    model: str
    model_class: ModelClass
    price_in_micro: int | None
    price_out_micro: int | None
    embedding: bool = False
    """An embedding model (CON-015)."""


class ProviderFactory(Protocol):
    def provider(self, connection: Connection, timeout_s: float) -> LlmProvider: ...


@dataclass(frozen=True, slots=True)
class StoredPolicy:
    """A workload's own settings, or those for all tasks (workload ``*``); ``None`` is not set
    (LLM-016)."""

    workload: str
    mode: str | None
    cloud_start: str | None
    threshold_pm: int | None
    without_local_redaction: str | None
    budget_micro: int | None
    judge_rate_pm: int | None
    updated_at: datetime
    updated_by: str
    profile: str | None = None
    thinking: str | None = None


@dataclass(frozen=True, slots=True)
class Attempt:
    """One request to one model (MSC-001); with ``egress`` it is also an egress log entry."""

    call_id: str
    number: int
    workload: str
    billed_workload: str
    connection_id: int
    connection_name: str
    host: str
    model: str
    model_class: ModelClass
    outcome: str
    schema_valid: bool
    confidence_pm: int | None
    latency_ms: int
    tokens_in: int
    tokens_out: int
    cost_micro: int
    escalated: bool
    egress: bool
    fields: tuple[str, ...]
    body_sha256: str
    entities_redacted: bool | None
    actor: str
    instance_id: str
    at: datetime
    masked: int = 0
    """How many values were replaced by placeholders before sending; never the values (CFG-012)."""


@dataclass(frozen=True, slots=True)
class EvalResult:
    connection_id: int
    workload: str
    cases: int
    accuracy_pm: int
    schema_valid_pm: int
    median_latency_ms: int
    at: datetime
    accuracy_by_language: tuple[tuple[str, int], ...] = ()
    """Accuracy per language (``en``, ``nl``) when the eval set has cases in both (LNG-004.b)."""


@dataclass(frozen=True, slots=True)
class Judgement:
    call_id: str
    connection_id: int
    workload: str
    rating_pm: int | None
    skip_reason: str | None
    at: datetime


@dataclass(frozen=True, slots=True)
class WaitSummary:
    count: int
    last_reason: str


class LlmSession(Protocol):
    # connections (CON)
    def add_connection(
        self, fields: ConnectionFields, api_key: str | None, tied: str | None, by: Attribution
    ) -> int: ...
    def update_connection(
        self, connection_id: int, fields: ConnectionFields, api_key: str | None, by: Attribution
    ) -> None: ...
    def remove_connection(self, connection_id: int, at: datetime) -> None: ...
    def set_connection_enabled(
        self, connection_id: int, enabled: bool, by: Attribution
    ) -> None: ...
    def get_connection(self, connection_id: int) -> Connection | None: ...
    def list_connections(self, include_removed: bool = False) -> list[Connection]: ...
    def record_test(self, connection_id: int, at: datetime, ok: bool, message: str) -> None: ...

    # policies (LLM-002)
    def get_policy(self, workload: str) -> StoredPolicy | None: ...
    def set_policy(self, policy: StoredPolicy, instance_id: str) -> None: ...

    # attempts, egress log and costs (LLM-008, LLM-009, MSC-001)
    def add_attempts(self, attempts: list[Attempt]) -> None: ...
    def list_attempts(
        self,
        since: datetime | None = None,
        egress_only: bool = False,
        workload: str | None = None,
        connection_id: int | None = None,
        offset: int = 0,
        limit: int | None = None,
    ) -> list[Attempt]: ...
    def attempts_for(self, call_ids: list[str]) -> list[Attempt]: ...
    def count_egress(
        self, workload: str | None = None, connection_id: int | None = None
    ) -> int: ...
    def cost_since(self, billed_workload: str, since: datetime) -> int: ...

    # waiting (LLM-006)
    def add_wait(
        self, call_id: str, workload: str, reason: str, actor: str, instance_id: str, at: datetime
    ) -> None: ...
    def waits_since(self, since: datetime) -> dict[str, WaitSummary]: ...

    # scoring (MSC-002, MSC-003)
    def add_eval_result(self, result: EvalResult, job_run_id: int | None) -> None: ...
    def latest_eval_results(self) -> dict[tuple[int, str], EvalResult]: ...
    def add_judgement(self, judgement: Judgement) -> None: ...
    def list_judgements(self, since: datetime) -> list[Judgement]: ...

    # shared settings
    def get_setting(self, key: str) -> str | None: ...
    def set_setting(self, key: str, value: str, by: Attribution) -> None: ...


class LlmStore(Protocol):
    def session(self) -> AbstractContextManager[LlmSession]: ...
