"""The router: redact, pick candidates, call, validate, cascade, wait (LLM-003 to LLM-009).

Every module calls :meth:`Gateway.call`; nothing else talks to a provider (design D7).
"""

from __future__ import annotations

import hashlib
import json
import random
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, cast

from jsonschema import Draft202012Validator

from autodo.core.llm.costs import call_cost
from autodo.core.llm.redaction import (
    KnownValue,
    KnownValueRejected,
    Redactor,
    check_known,
    map_strings,
    strings_of,
)
from autodo.core.llm.workloads import (
    ALL_TASKS,
    ALLOWED_CLASSES,
    PER_MILLE,
    Mode,
    Policy,
    Profile,
    Registry,
    Settings,
    Thinking,
    WithoutLocalRedaction,
    Workload,
    instructions_for,
    resolve,
)
from autodo.ports.llm import (
    Attempt,
    Connection,
    EmbedRequest,
    Judgement,
    LlmStore,
    ModelAnswer,
    ModelClass,
    ModelRequest,
    ProviderFactory,
    ProviderFailure,
    StoredPolicy,
    Unreachable,
)

ENTITIES_WORKLOAD = "redact.entities"
JUDGE_WORKLOAD = "judge"
NO_MODEL = "no model reachable"
NO_LOCAL_REDACTION = "no local redaction"
BUDGET_REACHED = "budget reached"
REASON_ORDER = (BUDGET_REACHED, NO_LOCAL_REDACTION, NO_MODEL)
ACCEPTED = "accepted"
LOW_CONFIDENCE = "low confidence"
ESCALATED = "escalated"
INVALID = "invalid"
CUT_OFF = "cut off at the output limit"
UNREACHABLE = "unreachable"
TIMEOUTS = {ModelClass.LOCAL: 120.0, ModelClass.CLOUD_SMALL: 60.0, ModelClass.CLOUD_LARGE: 60.0}
THINKING_OUTPUT_TOKENS = 4096
THINKING_LOCAL_TIMEOUT = 300.0
"""With thinking on, room for the thinking before the answer (LLM-017.d)."""
NO_LOCAL_AI = "no AI on this computer is reachable"


def explain_no_redaction(why: str) -> str:
    """Why a call waits for local redaction, for people (LLM-007.d). Never holds input text."""
    return (
        f"Names couldn't be hidden on this computer first ({why or NO_LOCAL_AI}). "
        "Nothing was sent to the cloud. Check the AI on this computer, "
        'or choose "Send anyway" in the AI task defaults.'
    )


JUDGE_INSTRUCTIONS = (
    "You review another model's answer to a task. Rate how correct and complete the answer is "
    "for the given input, from 0 (wrong) to 1 (fully correct). Placeholders such as [NAME_1] "
    "stand for redacted values; treat them as correct values."
)
JUDGE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "rating": {"type": "number", "minimum": 0, "maximum": 1},
        "reason": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["rating", "confidence"],
}


PROBE_WORKLOAD = "connection.test"
PROBE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"ok": {"type": "boolean"}, "confidence": {"type": "number"}},
}
PROBE = Workload(
    name=PROBE_WORKLOAD,
    description="Tests that an AI model answers; not a declared workload.",
    instructions="",
    input_schema={"type": "object"},
    output_schema=PROBE_SCHEMA,
    profile=Profile.IDENTIFIERS,
    default_policy=Policy(Mode.LOCAL_FIRST, threshold_pm=0, judge_rate_pm=0),
    context_tokens=16,
    min_quality_pm=0,
)


ScopeProfile = Callable[[str, int], Profile | None]
"""The redaction profile a scope sets for a workload, or ``None`` (RED-008)."""


def _check(answer: ModelAnswer, schema: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    """The answer as an object, or why it is not valid; a reason never holds its text (LLM-015)."""
    if answer.truncated:
        return None, CUT_OFF
    if not answer.text.strip():
        return None, "empty"
    try:
        parsed: object = json.loads(answer.text)
    except ValueError:
        return None, "not JSON"
    if not isinstance(parsed, dict):
        return None, "not an object"
    output = cast(dict[str, Any], parsed)
    confidence = output.get("confidence")
    if (
        isinstance(confidence, int | float)
        and not isinstance(confidence, bool)
        and 1 < confidence <= 100
    ):
        # Local models now and then answer a percentage; local servers don't enforce number ranges.
        output["confidence"] = confidence / 100
    errors = sorted(
        Draft202012Validator(schema).iter_errors(output),  # pyright: ignore[reportUnknownMemberType]
        key=lambda e: list(e.absolute_path),  # pyright: ignore[reportUnknownLambdaType, reportUnknownMemberType, reportUnknownArgumentType]
    )
    if errors:
        path = "/".join(str(p) for p in errors[0].absolute_path)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType, reportUnknownArgumentType]
        return None, f"wrong shape at {path}" if path else "wrong shape"
    if not isinstance(output.get("confidence"), int | float):
        return None, "no confidence"
    return output, ""


class GatewayError(Exception):
    """A call that cannot be made or produced no valid output (LLM-001, LLM-004.d)."""

    def __init__(self, kind: str, detail: str = "", why: str = "") -> None:
        super().__init__(f"{kind}: {detail}" if detail else kind)
        self.kind = kind
        self.detail = detail
        self.why = why
        """For ``no valid output``: the last model and its reason, ``model: reason`` (LLM-015)."""


Progress = Callable[[str, ModelClass], None]
Redacting = Callable[[str], None]
"""A listener told each model's name and class just before it is tried (LLM-014)."""


@dataclass(frozen=True, slots=True)
class Answered:
    call_id: str
    output: dict[str, Any]
    connection: str
    model_class: ModelClass
    low_confidence: bool
    latency_ms: int


@dataclass(frozen=True, slots=True)
class Waiting:
    call_id: str
    reason: str
    detail: str = ""
    """The reason in plain words, when there is more to say (LLM-007.d)."""


Outcome = Answered | Waiting


@dataclass(frozen=True, slots=True)
class Embedded:
    """Vectors from one model for every text of a call (LLM-018)."""

    call_id: str
    vectors: tuple[tuple[float, ...], ...]
    connection: str
    connection_id: int
    model: str
    model_class: ModelClass

    @property
    def model_key(self) -> str:
        """Which model made the vectors; vectors of different keys are never compared."""
        return f"{self.connection_id}:{self.model}"


Embedding = Embedded | Waiting


def month_start(at: datetime) -> datetime:
    at = at.astimezone(UTC)
    return datetime(at.year, at.month, 1, tzinfo=UTC)


def body_hash(body: bytes | None) -> str:
    return hashlib.sha256(body or b"").hexdigest()


def stored_to_settings(stored: StoredPolicy | None) -> Settings | None:
    """What a user set, as stored; ``None`` when nothing is (LLM-016)."""
    if stored is None:
        return None
    return Settings(
        mode=None if stored.mode is None else Mode(stored.mode),
        cloud_start=None if stored.cloud_start is None else ModelClass(stored.cloud_start),
        threshold_pm=stored.threshold_pm,
        without_local_redaction=None
        if stored.without_local_redaction is None
        else WithoutLocalRedaction(stored.without_local_redaction),
        budget_micro=stored.budget_micro,
        judge_rate_pm=stored.judge_rate_pm,
        profile=None if stored.profile is None else Profile(stored.profile),
        thinking=None if stored.thinking is None else Thinking(stored.thinking),
    )


@dataclass
class _Tried:
    connection: Connection
    outcome: str
    schema_valid: bool = False
    confidence_pm: int | None = None
    latency_ms: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    body: bytes | None = None
    output: dict[str, Any] | None = None
    escalated: bool = False
    error: str = ""


@dataclass
class _Call:
    """The state of one call while it runs."""

    workload: Workload
    policy: Policy
    data: dict[str, Any]
    actor: str
    known: tuple[KnownValue, ...] = ()
    profile: Profile | None = None
    """The profile for this call when a scope overrides the declared one (RED-008)."""
    call_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    redactor: Redactor | None = None
    entities_redacted: bool | None = None
    tried: list[_Tried] = field(default_factory=list[_Tried])
    judged: list[_Tried] = field(default_factory=list[_Tried])
    progress: Progress | None = None
    """Told each model's name and class just before it is tried (LLM-014)."""
    redacting: Redacting | None = None
    language: str = "en"
    """The language the answer's texts for people are written in (LNG-003)."""
    no_redaction: str = ""
    """Why the entity pass gave nothing, as ``model: reason`` (LLM-007.d)."""
    """Told the local model's name before it hides names for the cloud (LLM-014)."""


class Gateway:
    def __init__(
        self,
        registry: Registry,
        store: LlmStore,
        factory: ProviderFactory,
        instance_id: Callable[[], str],
        clock: Callable[[], datetime],
        rng: Callable[[], float] = random.random,
        scope_profile: ScopeProfile | None = None,
        known_values: Callable[[], Sequence[KnownValue]] | None = None,
        graduation: Callable[[str], bool] | None = None,
        language: Callable[[], str] | None = None,
    ) -> None:
        self.registry = registry
        self.language = language or (lambda: "en")
        """The instance language, told to workloads that write for people (LNG-003)."""
        self.store = store
        self.factory = factory
        self.instance_id = instance_id
        self.clock = clock
        self.rng = rng
        self.scope_profile = scope_profile
        self.known_values = known_values
        """Values every call redacts, such as known subjects (SBJ-009)."""
        self.graduation = graduation
        """Whether escalation of a workload is paused (LLM-012)."""

    # ── policy and candidates ───────────────────────────────────────────────
    def policy(self, workload: Workload) -> Policy:
        """The workload's own mode if set, everything else from the defaults (LLM-016)."""
        if workload.locked:
            return resolve(workload, None, None)
        with self.store.session() as session:
            own = stored_to_settings(session.get_policy(workload.name))
            everyone = stored_to_settings(session.get_policy(ALL_TASKS))
        return resolve(workload, own, everyone)

    def sharing_budget(self) -> list[str]:
        """Every workload: the budget of the defaults is one total for all of them (LLM-008)."""
        return [w.name for w in self.registry.all()]

    def usable(self) -> list[Connection]:
        """Connections this instance may use and that are switched on (CON-004, CON-007)."""
        with self.store.session() as session:
            connections = session.list_connections()
        here = self.instance_id()
        return [c for c in connections if c.enabled and c.usable_on(here)]

    def candidates(
        self,
        workload: str,
        classes: tuple[ModelClass, ...],
        only: int | None = None,
        embedding: bool = False,
    ) -> dict[ModelClass, list[Connection]]:
        """Usable connections per class, best measured first (LLM-003). Embedding connections
        serve embedding workloads only, and only they do (LLM-018)."""
        with self.store.session() as session:
            evals = session.latest_eval_results()
        by_class: dict[ModelClass, list[Connection]] = {c: [] for c in classes}
        for connection in self.usable():
            if only is not None and connection.id != only:
                continue
            if connection.embedding != embedding:
                continue
            if connection.model_class in by_class:
                by_class[connection.model_class].append(connection)

        def rank(c: Connection) -> tuple[int, int, int, str]:
            result = evals.get((c.id, workload))
            if result is None:
                return (1, 0, 0, c.name)
            return (0, -result.accuracy_pm, result.median_latency_ms, c.name)

        for members in by_class.values():
            members.sort(key=rank)
        return by_class

    def budget_reached(self, workload: str, policy: Policy) -> bool:
        if policy.budget_micro is None:
            return False
        names = self.sharing_budget() if policy.budget_shared else [workload]
        since = month_start(self.clock())
        with self.store.session() as session:
            spent = sum(session.cost_since(name, since) for name in names)
        return spent >= policy.budget_micro

    # ── calling ─────────────────────────────────────────────────────────────
    def call(
        self,
        workload_name: str,
        data: dict[str, Any],
        actor: str,
        only: int | None = None,
        judge: bool = True,
        *,
        known: Sequence[KnownValue] = (),
        scope: int | None = None,
        progress: Progress | None = None,
        redacting: Redacting | None = None,
        language: str | None = None,
    ) -> Outcome:
        """Route one call (LLM-001 to LLM-008, RED-005).

        ``only`` names one connection, tried only if the policy's mode allows its class, without
        escalation (LLM-013; eval runs, a model chosen in chat). ``progress`` is told each model
        just before it is tried (LLM-014), and ``redacting`` the local model that hides names
        first. ``known`` lists values to redact for the cloud.
        ``scope`` names the scope the call is made for, whose redaction profile applies (RED-008).
        ``language`` overrides the instance language (an eval case's own language, LNG-004).
        """
        workload = self.registry.get(workload_name)
        if workload is None:
            raise GatewayError("unknown workload", workload_name)
        if workload.embedding:
            raise GatewayError("invalid input", f"{workload_name} makes vectors; use embed")
        errors = sorted(
            Draft202012Validator(workload.input_schema).iter_errors(data),  # pyright: ignore[reportUnknownMemberType]
            key=lambda e: list(e.path),
        )
        if errors:
            raise GatewayError("invalid input", errors[0].message)
        try:
            always = list(self.known_values()) if self.known_values is not None else []
            checked = check_known([*known, *always])
        except KnownValueRejected as exc:
            raise GatewayError("invalid input", str(exc)) from None
        policy = self.policy(workload)
        profile = None
        if scope is not None and not workload.locked and self.scope_profile is not None:
            profile = self.scope_profile(workload.name, scope)
        call = _Call(
            workload,
            policy,
            data,
            actor,
            known=checked,
            profile=profile,
            progress=progress,
            redacting=redacting,
            language=language or self.language(),
        )
        try:
            outcome = self._route(call, only)
            if isinstance(outcome, Answered) and judge and only is None:
                self._maybe_judge(call, outcome)
            return outcome
        finally:
            self._record(call)

    def embed(
        self,
        workload_name: str,
        texts: Sequence[str],
        actor: str,
        *,
        scope: int | None = None,
        timeout_s: float | None = None,
    ) -> Embedding:
        """Vectors for every text from one embedding model (LLM-018, LLM-019).

        Candidates, failover, waiting, budgets, redaction and the egress log are those of
        :meth:`call`; there is no confidence, escalation or judge.
        """
        workload = self.registry.get(workload_name)
        if workload is None:
            raise GatewayError("unknown workload", workload_name)
        if not workload.embedding:
            raise GatewayError("invalid input", f"{workload_name} does not make vectors")
        data: dict[str, Any] = {"texts": list(texts)}
        errors = sorted(
            Draft202012Validator(workload.input_schema).iter_errors(data),  # pyright: ignore[reportUnknownMemberType]
            key=lambda e: list(e.path),
        )
        if errors:
            raise GatewayError("invalid input", errors[0].message)
        try:
            always = list(self.known_values()) if self.known_values is not None else []
            checked = check_known(always)
        except KnownValueRejected as exc:
            raise GatewayError("invalid input", str(exc)) from None
        policy = self.policy(workload)
        profile = None
        if scope is not None and self.scope_profile is not None:
            profile = self.scope_profile(workload.name, scope)
        call = _Call(workload, policy, data, actor, known=checked, profile=profile)
        try:
            return self._route_embed(call, timeout_s)
        finally:
            self._record(call)

    def _route_embed(self, call: _Call, timeout_s: float | None) -> Embedding:
        workload, policy = call.workload, call.policy
        by_class = self.candidates(workload.name, policy.classes, embedding=True)
        blocked: str | None = None
        for model_class in policy.classes:
            members = by_class[model_class]
            if not members:
                continue
            if model_class is not ModelClass.LOCAL:
                if self.budget_reached(workload.name, policy):
                    blocked = BUDGET_REACHED
                    break
                if not self._prepare_cloud(call):
                    blocked = NO_LOCAL_REDACTION
                    break
            for connection in members:
                texts: list[str] = list(call.data["texts"])
                if not connection.is_local:
                    redactor = call.redactor
                    if redactor is None:
                        raise RuntimeError("a cloud request before the input was redacted")
                    texts = [redactor.redact(t) for t in texts]
                tried, vectors = self._embed_attempt(
                    connection, EmbedRequest(workload.name, tuple(texts)), timeout_s
                )
                call.tried.append(tried)
                if vectors is not None:
                    return Embedded(
                        call.call_id,
                        vectors,
                        connection.name,
                        connection.id,
                        connection.model,
                        connection.model_class,
                    )
        reason = blocked or NO_MODEL
        with self.store.session() as session:
            session.add_wait(
                call.call_id, workload.name, reason, call.actor, self.instance_id(), self.clock()
            )
        detail = explain_no_redaction(call.no_redaction) if blocked == NO_LOCAL_REDACTION else ""
        return Waiting(call.call_id, reason, detail)

    def _embed_attempt(
        self, connection: Connection, request: EmbedRequest, timeout_s: float | None = None
    ) -> tuple[_Tried, tuple[tuple[float, ...], ...] | None]:
        """One embedding request; a failure moves on to the next model (LLM-005, LLM-019.b)."""
        timeout = timeout_s if timeout_s is not None else TIMEOUTS[connection.model_class]
        provider = self.factory.provider(connection, timeout)
        try:
            answer = provider.embed(request)
        except ProviderFailure as exc:
            tried = _Tried(
                connection,
                UNREACHABLE,
                body=exc.body,
                latency_ms=exc.duration_ms,
                error=str(exc),
            )
            return tried, None
        tried = _Tried(
            connection,
            ACCEPTED,
            schema_valid=True,
            latency_ms=answer.duration_ms,
            tokens_in=answer.tokens_in,
            body=answer.body,
        )
        lengths = {len(v) for v in answer.vectors}
        if len(answer.vectors) != len(request.texts) or len(lengths) != 1 or 0 in lengths:
            tried.outcome = INVALID
            tried.schema_valid = False
            tried.error = (
                f"the answer held {len(answer.vectors)} vectors for {len(request.texts)} texts"
            )
            return tried, None
        return tried, answer.vectors

    def _route(self, call: _Call, only: int | None) -> Outcome:
        workload, policy = call.workload, call.policy
        # An eval run forces one connection of any class the mode allows (MSC-002).
        classes = ALLOWED_CLASSES[policy.mode] if only is not None else policy.classes
        by_class = self.candidates(workload.name, classes, only)
        threshold = 0 if only is not None else policy.threshold_pm
        # While local answers agree with users, a valid local answer is accepted (LLM-012).
        paused = (
            only is None
            and policy.mode is Mode.LOCAL_FIRST
            and self.graduation is not None
            and self.graduation(workload.name)
        )
        blocked: str | None = None
        last_valid: _Tried | None = None
        accepted: _Tried | None = None
        for model_class in classes:
            members = by_class[model_class]
            if not members:
                continue
            if model_class is not ModelClass.LOCAL:
                if self.budget_reached(workload.name, policy):
                    blocked = BUDGET_REACHED
                    break
                if not self._prepare_cloud(call):
                    blocked = NO_LOCAL_REDACTION
                    break
            tried = self._try_class(call, members)
            if tried is None:
                continue
            if tried.output is not None and tried.schema_valid:
                last_valid = tried
                local_pass = paused and model_class is ModelClass.LOCAL
                if local_pass or (tried.confidence_pm or 0) >= threshold:
                    tried.outcome = ACCEPTED
                    accepted = tried
                    break
        answered = [t for t in call.tried if t.outcome != UNREACHABLE]
        for earlier in answered[:-1]:
            earlier.escalated = True  # a later class was tried after it (LLM-004)
        result = accepted or last_valid
        if result is not None and result.output is not None:
            if result is not accepted:
                result.outcome = LOW_CONFIDENCE
            for t in call.tried:
                if t.outcome in (ACCEPTED, LOW_CONFIDENCE) and t is not result:
                    t.outcome = ESCALATED
            output = result.output
            if not result.connection.is_local and call.redactor is not None:
                output = call.redactor.restore(output)
            return Answered(
                call.call_id,
                output,
                result.connection.name,
                result.connection.model_class,
                result is not accepted,
                result.latency_ms,
            )
        invalid = [t for t in call.tried if t.outcome == INVALID]
        if blocked is None and invalid:
            last = invalid[-1]
            detail = f"{workload.name} ({last.connection.name}: {last.error})"
            raise GatewayError("no valid output", detail, f"{last.connection.name}: {last.error}")
        reason = blocked or NO_MODEL
        with self.store.session() as session:
            session.add_wait(
                call.call_id, workload.name, reason, call.actor, self.instance_id(), self.clock()
            )
        detail = explain_no_redaction(call.no_redaction) if blocked == NO_LOCAL_REDACTION else ""
        return Waiting(call.call_id, reason, detail)

    def _prepare_cloud(self, call: _Call) -> bool:
        """Redact the input for the cloud once per call; ``False`` means wait (LLM-007)."""
        if call.redactor is not None:
            return True
        redactor = Redactor(known=call.known)
        texts = [redactor.patterns(redactor.apply_known(s)) for s in strings_of(call.data)]
        texts.append(redactor.patterns(redactor.apply_known(call.workload.instructions)))
        if (call.profile or call.policy.profile or call.workload.profile) is (
            Profile.IDENTIFIERS_AND_ENTITIES
        ):
            found, call.no_redaction = self._entities(texts, call.actor, call.redacting)
            if found is None:
                if call.policy.without_local_redaction is WithoutLocalRedaction.WAIT:
                    return False
                call.entities_redacted = False
            else:
                redactor.add_entities(found)
                call.entities_redacted = True
        call.redactor = redactor
        return True

    def _entities(
        self, texts: list[str], actor: str, redacting: Redacting | None = None
    ) -> tuple[list[tuple[str, str]] | None, str]:
        """Run ``redact.entities`` on a local model: the entities, or ``None`` and why it did not
        run (RED-003, LLM-007.d).

        ``redacting`` is told each local model just before it hides names (LLM-014).
        """
        if self.registry.get(ENTITIES_WORKLOAD) is None:
            return None, "names are not hidden on this instance"
        told: Progress | None = None
        if redacting is not None:
            tell = redacting

            def tell_name(name: str, _class: ModelClass) -> None:
                tell(name)

            told = tell_name
        try:
            outcome = self.call(
                ENTITIES_WORKLOAD, {"texts": texts}, actor, judge=False, progress=told
            )
        except GatewayError as exc:
            return None, exc.why or exc.kind
        if not isinstance(outcome, Answered):
            return None, NO_LOCAL_AI
        entities: list[dict[str, str]] = outcome.output.get("entities", [])
        return [(e.get("kind", ""), e.get("text", "")) for e in entities], ""

    def _request(self, call: _Call, connection: Connection) -> ModelRequest:
        workload = call.workload
        data: Any = call.data
        instructions = instructions_for(workload, call.language)
        if not connection.is_local:
            redactor = call.redactor
            if redactor is None:
                raise RuntimeError("a cloud request before the input was redacted")
            data = map_strings(data, redactor.redact)
            instructions = redactor.redact(instructions)
        thinking = call.policy.thinking is Thinking.ON
        return ModelRequest(
            workload.name,
            instructions,
            json.dumps(data, ensure_ascii=False, sort_keys=True),
            workload.output_schema,
            max_output_tokens=THINKING_OUTPUT_TOKENS if thinking else 1024,
            thinking=thinking,
        )

    def _try_class(self, call: _Call, members: list[Connection]) -> _Tried | None:
        """Try the members of one class in order, skipping unreachable ones (LLM-005)."""
        for connection in members:
            if call.progress is not None:
                call.progress(connection.name, connection.model_class)
            request = self._request(call, connection)
            tried = self._attempt(connection, request, call.workload.output_schema)
            call.tried.append(tried)
            if tried.outcome != UNREACHABLE:
                return tried
        return None

    def _attempt(
        self, connection: Connection, request: ModelRequest, schema: dict[str, Any]
    ) -> _Tried:
        timeout = TIMEOUTS[connection.model_class]
        if request.thinking and connection.is_local:
            timeout = THINKING_LOCAL_TIMEOUT
        provider = self.factory.provider(connection, timeout)
        try:
            answer: ModelAnswer = provider.complete(request)
        except (Unreachable, ProviderFailure) as exc:
            return _Tried(
                connection,
                UNREACHABLE,
                body=exc.body,
                latency_ms=exc.duration_ms,
                error=str(exc),
            )
        tried = _Tried(
            connection,
            INVALID,
            latency_ms=answer.duration_ms,
            tokens_in=answer.tokens_in,
            tokens_out=answer.tokens_out,
            body=answer.body,
        )
        output, reason = _check(answer, schema)
        if output is None:
            tried.error = reason
            return tried
        confidence = output["confidence"]
        tried.schema_valid = True
        tried.output = output
        tried.confidence_pm = round(confidence * PER_MILLE)
        tried.outcome = LOW_CONFIDENCE
        return tried

    # ── connection test (CON-005) ──────────────────────────────────────────
    def probe(self, connection: Connection, actor: str) -> tuple[bool, str]:
        """One minimal request; whether the model answered, and how (CON-005, CON-015)."""
        if connection.embedding:
            tried, vectors = self._embed_attempt(
                connection, EmbedRequest(PROBE_WORKLOAD, ("A short test text.",))
            )
            call = _Call(PROBE, PROBE.default_policy, {}, actor)
            self._store_attempts(call, [tried], PROBE_WORKLOAD, ())
            if vectors is None:
                return False, tried.error or "the model did not answer"
            return True, f"answered in {tried.latency_ms} ms, vector length {len(vectors[0])}"
        request = ModelRequest(
            PROBE_WORKLOAD,
            'Reply with {"ok": true, "confidence": 1}.',
            "{}",
            PROBE_SCHEMA,
        )
        tried = self._attempt(connection, request, PROBE_SCHEMA)
        call = _Call(PROBE, PROBE.default_policy, {}, actor)
        self._store_attempts(call, [tried], PROBE_WORKLOAD, ())
        if tried.outcome == UNREACHABLE:
            return False, tried.error or "the model did not answer"
        if tried.outcome == INVALID:
            return False, f"answered in {tried.latency_ms} ms, but not usably: {tried.error}"
        return True, f"answered in {tried.latency_ms} ms"

    # ── judge (MSC-003) ─────────────────────────────────────────────────────
    def _maybe_judge(self, call: _Call, answer: Answered) -> None:
        policy = call.policy
        if not policy.judged or policy.judge_rate_pm <= 0:
            return
        if self.rng() * PER_MILLE >= policy.judge_rate_pm:
            return
        answered = next(t for t in call.tried if t.outcome in (ACCEPTED, LOW_CONFIDENCE))
        if answered.outcome != ACCEPTED:
            return
        reason: str | None = None
        judges = [
            c
            for c in self.candidates(call.workload.name, (ModelClass.CLOUD_LARGE,))[
                ModelClass.CLOUD_LARGE
            ]
            if c.id != answered.connection.id
        ]
        if not judges:
            reason = NO_MODEL
        elif self.budget_reached(call.workload.name, policy):
            reason = BUDGET_REACHED
        elif not self._prepare_cloud(call):
            reason = NO_LOCAL_REDACTION
        rating: int | None = None
        if reason is None:
            redactor = call.redactor
            if redactor is None or answered.output is None:
                raise RuntimeError("a judge request before the input was redacted")
            payload = {
                "task": redactor.redact(instructions_for(call.workload, call.language)),
                "input": map_strings(call.data, redactor.redact),
                "answer": map_strings(redactor.restore(answered.output), redactor.redact),
            }
            request = ModelRequest(
                JUDGE_WORKLOAD,
                JUDGE_INSTRUCTIONS,
                json.dumps(payload, ensure_ascii=False, sort_keys=True),
                JUDGE_SCHEMA,
            )
            for judge in judges:
                tried = self._attempt(judge, request, JUDGE_SCHEMA)
                call.judged.append(tried)
                self._store_attempts(
                    call,
                    [tried],
                    JUDGE_WORKLOAD,
                    ("answer", "input", "task"),
                    first=len(call.tried) + len(call.judged),
                )
                if tried.outcome == UNREACHABLE:
                    continue
                if tried.output is not None:
                    value = tried.output.get("rating")
                    if isinstance(value, int | float):
                        rating = round(float(value) * PER_MILLE)
                break
            if rating is None:
                reason = NO_MODEL
        with self.store.session() as session:
            session.add_judgement(
                Judgement(
                    call.call_id,
                    answered.connection.id,
                    call.workload.name,
                    rating,
                    reason,
                    self.clock(),
                )
            )

    # ── records (MSC-001, LLM-009) ──────────────────────────────────────────
    def _record(self, call: _Call) -> None:
        self._store_attempts(call, call.tried, call.workload.name, tuple(call.data))

    def _store_attempts(
        self,
        call: _Call,
        tried: list[_Tried],
        workload: str,
        fields: tuple[str, ...],
        first: int = 1,
    ) -> None:
        if not tried:
            return
        with self.store.session() as session:
            rows = [
                Attempt(
                    call_id=call.call_id,
                    number=index,
                    workload=workload,
                    billed_workload=call.workload.name,
                    connection_id=t.connection.id,
                    connection_name=t.connection.name,
                    host=t.connection.host,
                    model=t.connection.model,
                    model_class=t.connection.model_class,
                    outcome=t.outcome,
                    schema_valid=t.schema_valid,
                    confidence_pm=t.confidence_pm,
                    latency_ms=t.latency_ms,
                    tokens_in=t.tokens_in,
                    tokens_out=t.tokens_out,
                    cost_micro=call_cost(
                        t.tokens_in,
                        t.tokens_out,
                        t.connection.price_in_micro,
                        t.connection.price_out_micro,
                    ),
                    escalated=t.escalated,
                    egress=not t.connection.is_local,
                    fields=fields,
                    body_sha256=body_hash(t.body),
                    entities_redacted=None if t.connection.is_local else call.entities_redacted,
                    masked=0
                    if t.connection.is_local or call.redactor is None
                    else len(call.redactor.by_placeholder),
                    actor=call.actor,
                    instance_id=self.instance_id(),
                    at=self.clock(),
                )
                for index, t in enumerate(tried, start=first)
            ]
            session.add_attempts(rows)
