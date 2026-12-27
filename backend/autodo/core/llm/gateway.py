"""The gateway: one call path to the one chosen model (LLM-020, ADR 0020).

Check the input, hide what must be hidden when the model is not on this computer, call, check the
answer, put the hidden values back, measure and log. Every module calls :meth:`Gateway.call` or
:meth:`Gateway.embed`; nothing else talks to a provider.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, cast

from jsonschema import Draft202012Validator

from autodo.core import redaction as secrets
from autodo.core.llm.costs import MICRO, call_cost
from autodo.core.llm.recorder import RecordedCall
from autodo.core.llm.redaction import (
    Hidden,
    KnownValue,
    KnownValueRejected,
    Redactor,
    check_known,
    map_strings,
    strings_of,
)
from autodo.core.llm.workloads import (
    DEFAULT_THRESHOLD_PM,
    LANGUAGE_FIELD,
    LANGUAGE_SENTENCES,
    PER_MILLE,
    Registry,
    Thinking,
    Workload,
    asked_schema,
    instructions_for,
)
from autodo.ports.llm import (
    Attempt,
    EmbedRequest,
    LlmStore,
    ModelAnswer,
    ModelRequest,
    ProviderFactory,
    ProviderFailure,
    Service,
    Target,
)
from autodo.ports.names import NameFinder, NameFinderFailed

MODEL_SETTING = "ai.model"
EMBEDDING_SETTING = "ai.embedding_model"
HIDE_NAMES_SETTING = "ai.hide_names"
THRESHOLD_SETTING = "ai.threshold"
THINKING_SETTING = "ai.thinking"
LIMIT_SETTING = "ai.monthly_limit"

NO_MODEL_CHOSEN = "no model chosen"
NO_MODEL = "no model reachable"
BUDGET_REACHED = "budget reached"
NAMES_NOT_HIDDEN = "names could not be hidden"
SEARCH_OFF = "searching by meaning is off"
REASON_ORDER = (NO_MODEL_CHOSEN, BUDGET_REACHED, NAMES_NOT_HIDDEN, NO_MODEL, SEARCH_OFF)

ACCEPTED = "accepted"
LOW_CONFIDENCE = "low confidence"
INVALID = "invalid"
CUT_OFF = "cut off at the output limit"
UNREACHABLE = "unreachable"
HIDING_NAMES = "hiding names"
"""What a progress listener is told before the name finder runs (LLM-014.b)."""

LOCAL_TIMEOUT, ONLINE_TIMEOUT = 120.0, 60.0
THINKING_OUTPUT_TOKENS = 4096
THINKING_LOCAL_TIMEOUT = 300.0
"""With thinking on, room for the thinking before the answer (LLM-017.d)."""

PROBE_WORKLOAD = "connection.test"
PROBE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"ok": {"type": "boolean"}, "confidence": {"type": "number"}},
}


def model_key(service_id: int, model_id: str) -> str:
    """How ``ai.model`` and ``ai.embedding_model`` name a model."""
    return f"{service_id}/{model_id}"


def split_key(key: str | None) -> tuple[int, str] | None:
    if not key or "/" not in key:
        return None
    sid, _, mid = key.partition("/")
    return (int(sid), mid) if sid.isdigit() and mid else None


@dataclass(frozen=True, slots=True)
class AiSettings:
    """The AI settings every call runs under (LLM-020, LLM-021, RED-011, SET-011)."""

    model: str | None = None
    embedding_model: str | None = None
    hide_names: bool = True
    threshold_pm: int = DEFAULT_THRESHOLD_PM
    thinking: Thinking = Thinking.OFF
    limit_micro: int | None = None


def _amount_micro(text: str | None, scale: int) -> int | None:
    if not text:
        return None
    try:
        return int((Decimal(text) * scale).to_integral_value())
    except InvalidOperation:
        return None


def read_settings(get: Callable[[str], str | None]) -> AiSettings:
    threshold = _amount_micro(get(THRESHOLD_SETTING), PER_MILLE)
    return AiSettings(
        model=get(MODEL_SETTING) or None,
        embedding_model=get(EMBEDDING_SETTING) or None,
        hide_names=get(HIDE_NAMES_SETTING) != "off",
        threshold_pm=DEFAULT_THRESHOLD_PM if threshold is None else threshold,
        thinking=Thinking.ON if get(THINKING_SETTING) == "on" else Thinking.OFF,
        limit_micro=_amount_micro(get(LIMIT_SETTING), MICRO),
    )


def _input_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True)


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
    """A call that cannot be made or produced no valid output (LLM-001, LLM-015)."""

    def __init__(self, kind: str, detail: str = "", why: str = "") -> None:
        super().__init__(f"{kind}: {detail}" if detail else kind)
        self.kind = kind
        self.detail = detail
        self.why = why
        """For ``no valid output``: the model and its reason, ``model: reason`` (LLM-015)."""


Progress = Callable[[str], None]
"""Told ``hiding names`` before the name finder runs, then the model's name (LLM-014)."""

Thoughts = Callable[[str], None]
"""Told the model's thinking text, names put back, when it returned some (LLM-022)."""


@dataclass(frozen=True, slots=True)
class Answered:
    call_id: str
    output: dict[str, Any]
    service: str
    model: str
    local: bool
    low_confidence: bool
    latency_ms: int
    wrong_language: bool = False
    """The model said it wrote for people in another language than asked (LNG-015)."""


@dataclass(frozen=True, slots=True)
class Waiting:
    call_id: str
    reason: str
    detail: str = ""
    """The reason in plain words, when there is more to say."""


Outcome = Answered | Waiting


@dataclass(frozen=True, slots=True)
class Embedded:
    """Vectors from one model for every text of a call (LLM-018)."""

    call_id: str
    vectors: tuple[tuple[float, ...], ...]
    service: str
    service_id: int
    model: str

    @property
    def model_key(self) -> str:
        """Which model made the vectors; vectors of different keys are never compared."""
        return model_key(self.service_id, self.model)


Embedding = Embedded | Waiting


def month_start(at: datetime) -> datetime:
    at = at.astimezone(UTC)
    return datetime(at.year, at.month, 1, tzinfo=UTC)


def body_hash(body: bytes | None) -> str:
    return hashlib.sha256(body or b"").hexdigest()


@dataclass
class _Tried:
    target: Target
    outcome: str
    schema_valid: bool = False
    confidence_pm: int | None = None
    latency_ms: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    body: bytes | None = None
    output: dict[str, Any] | None = None
    error: str = ""
    thinking: str = ""
    request: ModelRequest | None = None
    answer: str = ""
    """The answer as it came back; only the recorder keeps it (LLM-024)."""


@dataclass
class _Call:
    """The state of one call while it runs."""

    workload: Workload
    data: dict[str, Any]
    actor: str
    settings: AiSettings
    known: tuple[KnownValue, ...] = ()
    call_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    redactor: Redactor | None = None
    names_hidden: bool | None = None
    tried: _Tried | None = None
    progress: Progress | None = None
    thoughts: Thoughts | None = None
    language: str = "en"
    """The language the answer's texts for people are written in (LNG-003)."""
    output_schema: dict[str, Any] = field(default_factory=dict[str, Any])
    """The schema the model is asked to answer in."""
    owner: str | None = None
    """The user whose chat the call is for (CFG-047)."""


@dataclass(frozen=True, slots=True, repr=False)
class HidingTried:
    """What an online service would have been sent, had it been asked (RED-012)."""

    instructions: str
    input_json: str
    hidden: tuple[Hidden, ...]


def _keep_nothing(_call: RecordedCall) -> None:
    """The recorder of a gateway without one."""


class Gateway:
    def __init__(
        self,
        registry: Registry,
        store: LlmStore,
        factory: ProviderFactory,
        names: NameFinder,
        instance_id: Callable[[], str],
        clock: Callable[[], datetime],
        known_values: Callable[[], Sequence[KnownValue]] | None = None,
        language: Callable[[], str] | None = None,
        recording: Callable[[], bool] | None = None,
        record: Callable[[RecordedCall], None] | None = None,
    ) -> None:
        self.registry = registry
        self.store = store
        self.factory = factory
        self.names = names
        self.instance_id = instance_id
        self.clock = clock
        self.known_values = known_values
        """Values every call redacts, such as known subjects (SBJ-009)."""
        self.language = language or (lambda: "en")
        """The instance language, told to workloads that write for people (LNG-003)."""
        self.recording = recording or (lambda: False)
        """Whether the recorder is on; while it is off, nothing is built for it (LLM-023)."""
        self.record: Callable[[RecordedCall], None] = record or _keep_nothing

    # ── the chosen models ───────────────────────────────────────────────────
    def settings(self) -> AiSettings:
        with self.store.session() as session:
            return read_settings(session.get_setting)

    def target(self, key: str | None, embedding: bool = False) -> Target | None:
        """The model a setting names, when its service is usable here and the model is of the
        right sort (LLM-020, LLM-021, CON-004, CON-015)."""
        parts = split_key(key)
        if parts is None:
            return None
        with self.store.session() as session:
            service = session.get_service(parts[0])
        if service is None or not service.usable_on(self.instance_id()):
            return None
        model = service.model(parts[1])
        if model is None or model.embedding != embedding:
            return None
        return Target(service, model)

    def threshold_pm(self) -> int:
        """How sure an answer must be, in per-mille (LLM-015)."""
        return self.settings().threshold_pm

    def budget_reached(self, settings: AiSettings) -> bool:
        if settings.limit_micro is None:
            return False
        with self.store.session() as session:
            return session.cost_since(month_start(self.clock())) >= settings.limit_micro

    # ── calling ─────────────────────────────────────────────────────────────
    def _checked(self, workload: Workload, data: dict[str, Any], known: Sequence[KnownValue]):
        errors = sorted(
            Draft202012Validator(workload.input_schema).iter_errors(data),  # pyright: ignore[reportUnknownMemberType]
            key=lambda e: list(e.path),
        )
        if errors:
            raise GatewayError("invalid input", errors[0].message)
        try:
            always = list(self.known_values()) if self.known_values is not None else []
            return check_known([*known, *always])
        except KnownValueRejected as exc:
            raise GatewayError("invalid input", str(exc)) from None

    def call(
        self,
        workload_name: str,
        data: dict[str, Any],
        actor: str,
        *,
        known: Sequence[KnownValue] = (),
        progress: Progress | None = None,
        thoughts: Thoughts | None = None,
        language: str | None = None,
        output_schema: dict[str, Any] | None = None,
        owner: str | None = None,
    ) -> Outcome:
        """Send one call to the chosen model (LLM-001, LLM-006, LLM-020, RED-005).

        ``known`` lists values to hide for an online model. ``progress`` is told ``hiding names``
        and the model's name (LLM-014); ``thoughts`` the model's thinking (LLM-022).
        ``language`` overrides the instance language (an eval
        case's own language, LNG-011). ``output_schema`` is a narrower schema to ask this call's
        answer in, such as chat's offered tools (CHT-026). Not every service enforces it, so the
        answer is still checked against the workload's own. ``owner`` is the user whose chat the
        call is for: a recorded call of a chat is theirs alone (CFG-047).
        """
        workload = self.registry.get(workload_name)
        if workload is None:
            raise GatewayError("unknown workload", workload_name)
        if workload.embedding:
            raise GatewayError("invalid input", f"{workload_name} makes vectors; use embed")
        checked = self._checked(workload, data, known)
        settings = self.settings()
        call = _Call(
            workload,
            data,
            actor,
            settings,
            known=checked,
            progress=progress,
            thoughts=thoughts,
            language=language or self.language(),
            output_schema=output_schema or workload.output_schema,
            owner=owner,
        )
        try:
            return self._run(call)
        finally:
            attempt = self._record(call, tuple(data))
            if attempt is not None and self.recording():
                self.record(self._recorded(call, attempt))

    def _wait(self, call: _Call, reason: str, detail: str = "") -> Waiting:
        with self.store.session() as session:
            session.add_wait(
                call.call_id,
                call.workload.name,
                reason,
                call.actor,
                self.instance_id(),
                self.clock(),
            )
        return Waiting(call.call_id, reason, detail)

    def _ready(self, call: _Call, target: Target | None) -> str | None:
        """Why the call cannot be sent to ``target``, or ``None`` (LLM-006)."""
        if target is None:
            return NO_MODEL_CHOSEN if not call.settings.model else NO_MODEL
        if not target.is_local:
            if self.budget_reached(call.settings):
                return BUDGET_REACHED
            if not self._redact(call):
                return NAMES_NOT_HIDDEN
        return None

    def _run(self, call: _Call) -> Outcome:
        target = self.target(call.settings.model)
        blocked = self._ready(call, target)
        if blocked is not None or target is None:
            return self._wait(call, blocked or NO_MODEL)
        if call.progress is not None:
            call.progress(target.model.name)
        accepted = call.workload.accepts or call.workload.output_schema
        tried = self._attempt(target, self._request(call, target), accepted)
        call.tried = tried
        if tried.thinking and call.thoughts is not None:
            # Shown on this computer only, never stored (LLM-022); names put back (RED-002).
            online = not target.is_local and call.redactor is not None
            call.thoughts(
                call.redactor.restore_text(tried.thinking)
                if online and call.redactor
                else tried.thinking
            )
        if tried.outcome == UNREACHABLE:
            return self._wait(call, NO_MODEL)
        if tried.output is None:
            detail = f"{call.workload.name} ({target.model.name}: {tried.error})"
            raise GatewayError("no valid output", detail, f"{target.model.name}: {tried.error}")
        low = (tried.confidence_pm or 0) < call.settings.threshold_pm
        tried.outcome = LOW_CONFIDENCE if low else ACCEPTED
        output = tried.output
        wrong_language = False
        if call.workload.writes_for_people:
            said = output.pop(LANGUAGE_FIELD, None)
            wrong_language = said in LANGUAGE_SENTENCES and said != call.language
        if not target.is_local and call.redactor is not None:
            output = call.redactor.restore(output)
        return Answered(
            call.call_id,
            output,
            target.name,
            target.model.name,
            target.is_local,
            low,
            tried.latency_ms,
            wrong_language,
        )

    def _redact(self, call: _Call) -> bool:
        """Hide what must not leave, once per call; ``False`` means wait (RED-001, RED-009-011)."""
        if call.redactor is not None:
            return True
        find = call.settings.hide_names
        if find and call.progress is not None:
            call.progress(HIDING_NAMES)
        redactor = self._hide(call.known, call.data, call.workload.instructions, find)
        if redactor is None:
            return False
        call.names_hidden = find
        call.redactor = redactor
        return True

    def _hide(
        self, known: tuple[KnownValue, ...], data: Any, instructions: str, find: bool
    ) -> Redactor | None:
        """The placeholders for a text; ``None`` when the name finder could not run."""
        redactor = Redactor(known=known)
        texts = [redactor.patterns(redactor.apply_known(s)) for s in strings_of(data)]
        redactor.redact_instructions(instructions)
        if find:
            try:
                found = self.names.find(texts)
            except NameFinderFailed:
                return None
            redactor.add_entities([(f.kind, f.text) for f in found])
        return redactor

    def try_hiding(self, call: RecordedCall) -> HidingTried | None:
        """Hide what an online model would not get to see in a recorded call, sending nothing
        (RED-012); ``None`` when the name finder could not run."""
        data = json.loads(call.input_json)
        redactor = self._hide(call.known, data, call.instructions, True)
        if redactor is None:
            return None
        instructions = redactor.redact_instructions(call.instructions)
        input_json = _input_json(map_strings(data, redactor.redact))
        return HidingTried(
            instructions, input_json, redactor.hidden_in(f"{instructions}\n{input_json}")
        )

    def _request(self, call: _Call, target: Target) -> ModelRequest:
        data: Any = call.data
        instructions = instructions_for(call.workload, call.language)
        if not target.is_local:
            redactor = call.redactor
            if redactor is None:
                raise RuntimeError("an online request before the input was redacted")
            data = map_strings(data, redactor.redact)
            instructions = redactor.redact_instructions(instructions)
        thinking = call.settings.thinking is Thinking.ON
        return ModelRequest(
            call.workload.name,
            instructions,
            _input_json(data),
            asked_schema(call.workload, call.output_schema),
            max_output_tokens=THINKING_OUTPUT_TOKENS if thinking else call.workload.output_tokens,
            thinking=thinking,
        )

    def _timeout(self, target: Target, thinking: bool = False) -> float:
        if not target.is_local:
            return ONLINE_TIMEOUT
        return THINKING_LOCAL_TIMEOUT if thinking else LOCAL_TIMEOUT

    def _attempt(self, target: Target, request: ModelRequest, schema: dict[str, Any]) -> _Tried:
        provider = self.factory.provider(target, self._timeout(target, request.thinking))
        try:
            answer: ModelAnswer = provider.complete(request)
        except ProviderFailure as exc:
            return _Tried(
                target,
                UNREACHABLE,
                body=exc.body,
                latency_ms=exc.duration_ms,
                error=str(exc),
                request=request,
            )
        tried = _Tried(
            target,
            INVALID,
            latency_ms=answer.duration_ms,
            tokens_in=answer.tokens_in,
            tokens_out=answer.tokens_out,
            body=answer.body,
            thinking=answer.thinking,
            request=request,
            answer=answer.text,
        )
        output, reason = _check(answer, schema)
        if output is None:
            tried.error = reason
            return tried
        tried.schema_valid = True
        tried.output = output
        tried.confidence_pm = round(output["confidence"] * PER_MILLE)
        tried.outcome = ACCEPTED
        return tried

    # ── embeddings (LLM-018, LLM-019, LLM-021) ─────────────────────────────
    def embed(
        self,
        workload_name: str,
        texts: Sequence[str],
        actor: str,
        *,
        timeout_s: float | None = None,
    ) -> Embedding:
        """Vectors for every text from the embedding model (LLM-018, LLM-021)."""
        workload = self.registry.get(workload_name)
        if workload is None:
            raise GatewayError("unknown workload", workload_name)
        if not workload.embedding:
            raise GatewayError("invalid input", f"{workload_name} does not make vectors")
        data: dict[str, Any] = {"texts": list(texts)}
        checked = self._checked(workload, data, ())
        settings = self.settings()
        call = _Call(workload, data, actor, settings, known=checked)
        try:
            if not settings.embedding_model:
                return self._wait(call, SEARCH_OFF)
            target = self.target(settings.embedding_model, embedding=True)
            blocked = self._ready(call, target)
            if blocked is not None or target is None:
                return self._wait(
                    call, NO_MODEL if blocked == NO_MODEL_CHOSEN else blocked or NO_MODEL
                )
            sent = list(texts)
            if not target.is_local and call.redactor is not None:
                sent = [call.redactor.redact(t) for t in sent]
            tried, vectors = self._embed_attempt(
                target, EmbedRequest(workload.name, tuple(sent)), timeout_s
            )
            call.tried = tried
            if vectors is None:
                return self._wait(call, NO_MODEL)
            return Embedded(call.call_id, vectors, target.name, target.id, target.model.id)
        finally:
            self._record(call, tuple(data))

    def _embed_attempt(
        self, target: Target, request: EmbedRequest, timeout_s: float | None = None
    ) -> tuple[_Tried, tuple[tuple[float, ...], ...] | None]:
        timeout = timeout_s if timeout_s is not None else self._timeout(target)
        provider = self.factory.provider(target, timeout)
        try:
            answer = provider.embed(request)
        except ProviderFailure as exc:
            return _Tried(
                target, UNREACHABLE, body=exc.body, latency_ms=exc.duration_ms, error=str(exc)
            ), None
        tried = _Tried(
            target,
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

    # ── checking a model (CON-005, CON-015) ────────────────────────────────
    def probe(self, service: Service, model_id: str, actor: str) -> tuple[bool, str]:
        """One minimal request to one model; whether it answered usably, and how."""
        model = service.model(model_id)
        if model is None:
            return False, f"{model_id} is not in the service's list"
        target = Target(service, model)
        probe = Workload(
            PROBE_WORKLOAD, "Checks that a model answers.", "", {"type": "object"}, PROBE_SCHEMA, 16
        )
        call = _Call(probe, {}, actor, AiSettings())
        if model.embedding:
            tried, vectors = self._embed_attempt(
                target, EmbedRequest(PROBE_WORKLOAD, ("A short test text.",))
            )
            call.tried = tried
            self._record(call, ())
            if vectors is None:
                return False, tried.error or "the model did not answer"
            return True, f"answered in {tried.latency_ms} ms, vector length {len(vectors[0])}"
        request = ModelRequest(
            PROBE_WORKLOAD, 'Reply with {"ok": true, "confidence": 1}.', "{}", PROBE_SCHEMA
        )
        tried = self._attempt(target, request, PROBE_SCHEMA)
        call.tried = tried
        self._record(call, ())
        if tried.outcome == UNREACHABLE:
            return False, tried.error or "the model did not answer"
        if tried.outcome == INVALID:
            return False, f"answered in {tried.latency_ms} ms, but not usably: {tried.error}"
        return True, f"answered in {tried.latency_ms} ms"

    # ── records (MSC-010, LLM-009) ──────────────────────────────────────────
    def _record(self, call: _Call, fields: tuple[str, ...]) -> Attempt | None:
        t = call.tried
        if t is None:
            return None
        local = t.target.is_local
        attempt = Attempt(
            call_id=call.call_id,
            workload=call.workload.name,
            service_id=t.target.id,
            service_name=t.target.name,
            host=t.target.host,
            model=t.target.model.id,
            outcome=t.outcome,
            schema_valid=t.schema_valid,
            confidence_pm=t.confidence_pm,
            latency_ms=t.latency_ms,
            tokens_in=t.tokens_in,
            tokens_out=t.tokens_out,
            cost_micro=call_cost(
                t.tokens_in,
                t.tokens_out,
                t.target.model.price_in_micro,
                t.target.model.price_out_micro,
            ),
            egress=not local,
            fields=fields,
            body_sha256=body_hash(t.body),
            names_hidden=None if local else call.names_hidden,
            masked=0 if local or call.redactor is None else len(call.redactor.by_placeholder),
            actor=call.actor,
            instance_id=self.instance_id(),
            at=self.clock(),
        )
        with self.store.session() as session:
            session.add_attempts([attempt])
        return attempt

    def _recorded(self, call: _Call, attempt: Attempt) -> RecordedCall:
        """The call with its text, for the recorder (LLM-024); registered secrets left out."""
        tried = call.tried
        if tried is None or tried.request is None:
            raise RuntimeError("a recorded call without a request")
        request = tried.request
        # Cleaned before it becomes JSON again: a secret with a quote in it is escaped there.
        input_json = _input_json(map_strings(json.loads(request.input_json), secrets.redact))
        hidden = (
            call.redactor.hidden_in(f"{request.instructions}\n{request.input_json}")
            if call.redactor is not None and attempt.egress
            else ()
        )
        return RecordedCall(
            id=attempt.call_id,
            at=attempt.at,
            workload=attempt.workload,
            service=attempt.service_name,
            model=tried.target.model.name,
            local=not attempt.egress,
            outcome=attempt.outcome,
            error=secrets.redact(tried.error),
            confidence_pm=attempt.confidence_pm,
            latency_ms=attempt.latency_ms,
            tokens_in=attempt.tokens_in,
            tokens_out=attempt.tokens_out,
            cost_micro=attempt.cost_micro,
            instructions=secrets.redact(request.instructions),
            input_json=input_json,
            answer=secrets.redact(tried.answer),
            thinking=secrets.redact(tried.thinking),
            hidden=tuple(Hidden(h.placeholder, secrets.redact(h.value), h.by) for h in hidden),
            known=() if attempt.egress else call.known,
            owner=call.owner,
        )
