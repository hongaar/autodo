"""AI on an instance: its services and their models, the chosen models, costs and the egress log.

The composition root for ``core/llm`` (ADR 0020): it binds the gateway to the instance's store,
clock, provider factory and name finder, validates what users submit, and records it in the audit
log.
"""

from __future__ import annotations

import base64
import dataclasses
import hashlib
import secrets as random
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import median
from typing import TYPE_CHECKING
from urllib.parse import urlencode

from autodo.core import redaction as secrets
from autodo.core.llm.connections import ConnectionRejected, check_price, check_service
from autodo.core.llm.costs import CURRENCY_SETTING, DEFAULT_CURRENCY, money_text
from autodo.core.llm.gateway import (
    EMBEDDING_SETTING,
    HIDE_NAMES_SETTING,
    LOW_CONFIDENCE,
    MODEL_SETTING,
    PROBE_WORKLOAD,
    UNREACHABLE,
    AiSettings,
    Gateway,
    HidingTried,
    model_key,
    month_start,
    split_key,
)
from autodo.core.llm.prices import priced
from autodo.core.llm.recorder import RecordedCall, Recorder, Recording
from autodo.core.llm.workloads import Registry
from autodo.ports.llm import (
    Attempt,
    LlmSession,
    ModelInfo,
    PriceSource,
    ProviderFactory,
    ProviderFailure,
    ProviderKind,
    Service,
    Target,
    WaitSummary,
)
from autodo.ports.names import NameFinder

if TYPE_CHECKING:
    from autodo.instance import Instance

WAIT_WINDOW = timedelta(days=7)
NUMBERS_WINDOW = timedelta(days=30)
"""How far back the numbers per task go (CFG-048)."""
LIST_MAX_AGE = timedelta(days=1)
"""A model list older than this is fetched again when the picker opens (CON-021)."""
LIST_TIMEOUT = 20.0
NOT_HERE = "not reachable here"
OPENROUTER_URL = "https://openrouter.ai/api/v1"
OPENROUTER_SIGN_IN = "https://openrouter.ai/auth"
SIGN_IN_MAX_AGE = timedelta(minutes=30)
START_AGAIN = "this sign-in was not started here or has expired; start it again"


class ActionRefused(Exception):
    """A user action that may not be done. The message is user-facing."""


class KeyRefused(ActionRefused):
    """The service refused the key; the form says so next to the key field (CON-021.d)."""


@dataclass(frozen=True, slots=True)
class TaskNumbers:
    """How the chosen model did at one task (CFG-048)."""

    workload: str
    answers: int
    unusable: int
    unsure: int
    median_ms: int
    cost_micro: int


@dataclass(frozen=True, slots=True)
class SignIn:
    """A sign-in with OpenRouter that autodo started and has not finished (CON-017)."""

    state: str
    verifier: str
    started_by: str
    at: datetime


def challenge(verifier: str) -> str:
    """The PKCE S256 challenge of a verifier (RFC 7636)."""
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


class _InstanceStore:
    """The instance's database, looked up per session so a locked vault fails cleanly."""

    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def session(self) -> Generator[LlmSession]:
        with self.instance.store.session() as session:
            yield session


class LlmService:
    def __init__(self, instance: Instance, factory: ProviderFactory, names: NameFinder) -> None:
        self.instance = instance
        self.factory = factory
        self.registry = Registry()
        from autodo.core.todos.how import TODO_HOW
        from autodo.scopes import WORKLOADS
        from autodo.search import INDEX_EMBED

        for workload in (*WORKLOADS, INDEX_EMBED, TODO_HOW):
            self.registry.register(workload)
        if instance.options.builtin_modules:
            from autodo.archive import WORKLOADS as ARCHIVE_WORKLOADS
            from autodo.categories import WORKLOADS as CATEGORY_WORKLOADS
            from autodo.mail import WORKLOADS as MAIL_WORKLOADS

            for workload in (*MAIL_WORKLOADS, *ARCHIVE_WORKLOADS, *CATEGORY_WORKLOADS):
                self.registry.register(workload)
        self.recorder = Recorder()
        self.gateway = Gateway(
            self.registry,
            _InstanceStore(instance),
            factory,
            names,
            lambda: instance.instance_id,
            instance.clock,
            known_values=lambda: instance.subjects.known_values(),
            language=instance.language,
            recording=lambda: self.recording() is not None,
            record=self.recorder.add,
        )
        self.openrouter_url = instance.options.openrouter_url or OPENROUTER_URL
        self._sign_ins: dict[str, SignIn] = {}

    def clock(self) -> datetime:
        return self.instance.clock()

    def _session(self):
        return self.instance.store.session()

    def register_keys(self) -> None:
        """Keep every stored API key out of logs and job messages (CON-003)."""
        with self._session() as session:
            for service in session.list_services(include_removed=True):
                if service.api_key:
                    secrets.register(service.api_key)

    # ── services (CON-001, CON-004, CON-021, CON-020) ───────────────────────
    def services(self) -> list[Service]:
        with self._session() as session:
            return session.list_services(include_removed=False)

    def all_services(self) -> list[Service]:
        with self._session() as session:
            return session.list_services(include_removed=True)

    def service(self, service_id: int) -> Service:
        with self._session() as session:
            found = session.get_service(service_id)
        if found is None or found.removed_at is not None:
            raise ActionRefused("there is no such AI service")
        return found

    def here(self, service: Service) -> bool:
        return service.usable_on(self.instance.instance_id)

    def _editable(self, service_id: int) -> Service:
        found = self.service(service_id)
        if not self.here(found):
            raise ActionRefused(f"{found.name} is tied to another instance and is {NOT_HERE}")
        return found

    def _name_free(self, name: str, except_id: int | None = None) -> None:
        for other in self.services():
            if other.name == name and other.id != except_id:
                raise ActionRefused(f"an AI service named {name} already exists")

    def _list(self, service: Service, kept: tuple[ModelInfo, ...] = ()) -> list[ModelInfo]:
        """The service's models, priced (CON-021, CON-019); refusals become user messages."""
        try:
            listed = self.factory.list_models(service, LIST_TIMEOUT)
        except ProviderFailure as exc:
            message = secrets.redact(str(exc))
            if "refused the key" in message or exc.status in (401, 403):
                raise KeyRefused("the service refused this key") from None
            raise ActionRefused(f"could not list the models of {service.name}: {message}") from None
        return priced(service.kind, service.local, listed, kept)

    def add_service(
        self, by: str, name: str, kind: str, base_url: str, api_key: str = ""
    ) -> Service:
        """Add a service once its model list answers with at least one model (CON-018.b)."""
        try:
            fields = check_service(name, kind, base_url)
        except ConnectionRejected as exc:
            raise ActionRefused(str(exc)) from None
        self._name_free(fields.name)
        key = api_key.strip() or None
        if key:
            secrets.register(key)
        now = self.clock()
        draft = Service(
            0,
            fields.name,
            fields.kind,
            fields.base_url,
            fields.host,
            key,
            fields.local,
            None,
            now,
            f"user:{by}",
        )
        models = self._list(draft)
        if not models:
            raise KeyRefused(f"{fields.name} lists no models for this key")
        tied = self.instance.instance_id if fields.local else None
        actor = f"user:{by}"
        at = self.instance.attribution(actor)
        with self._session() as session:
            new_id = session.add_service(fields, key, tied, at)
            session.set_models(new_id, models, now)
            session.add_event(
                at,
                "llm-service-added",
                "ai.added",
                {
                    "name": fields.name,
                    "kind": fields.kind,
                    "host": fields.host,
                    "here": "yes" if tied else "no",
                    "models": len(models),
                },
                fields.name,
            )
        return self.service(new_id)

    def update_service(
        self, by: str, service_id: int, name: str, base_url: str, api_key: str = ""
    ) -> Service:
        """Change a service's name, address or key; a new key or address lists again (CON-020)."""
        old = self._editable(service_id)
        try:
            fields = check_service(name, old.kind, base_url)
        except ConnectionRejected as exc:
            raise ActionRefused(str(exc)) from None
        if fields.local != old.local:
            raise ActionRefused(
                "a service cannot move onto or off this computer; add a new one instead"
            )
        self._name_free(fields.name, service_id)
        key = api_key.strip() or None
        if key:
            secrets.register(key)
        models: list[ModelInfo] | None = None
        if key or fields.base_url != old.base_url:
            draft = dataclasses.replace(
                old, base_url=fields.base_url, host=fields.host, api_key=key or old.api_key
            )
            models = self._list(draft, old.models)
            if not models:
                raise KeyRefused(f"{fields.name} lists no models for this key")
        changes: dict[str, str | None] = {
            label: f"{getattr(old, attr)} → {getattr(fields, attr)}"
            for label, attr in (("new_name", "name"), ("url", "base_url"))
            if getattr(old, attr) != getattr(fields, attr)
        }
        changes["key"] = "new" if key else None
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.update_service(service_id, fields, key, at)
            if models is not None:
                session.set_models(service_id, models, at.at)
                session.record_test(service_id, at.at, True, f"lists {len(models)} models")
            session.add_event(
                at,
                "llm-service-changed",
                "ai.changed",
                {"name": old.name, **changes},
                fields.name,
            )
        return self.service(service_id)

    def refresh_models(self, by: str, service_id: int, *, if_older: bool = False) -> Service:
        """Fetch the model list again, keeping typed prices (CON-021, CON-019.c)."""
        old = self._editable(service_id)
        now = self.clock()
        if if_older and old.models_at is not None and now - old.models_at < LIST_MAX_AGE:
            return old
        try:
            models = self._list(old, old.models)
        except ActionRefused as exc:
            with self._session() as session:
                session.record_test(service_id, now, False, str(exc))
            raise
        with self._session() as session:
            session.set_models(service_id, models, now)
            session.record_test(service_id, now, True, f"lists {len(models)} models")
        del by
        return self.service(service_id)

    def check_service(self, by: str, service_id: int) -> tuple[bool, str]:
        """List the models again and try the chosen model when it is this service's (CON-005)."""
        try:
            service = self.refresh_models(by, service_id)
        except ActionRefused as exc:
            return False, str(exc)
        if self.needs_model(service):
            message = "the chosen model is no longer in its list; choose another model"
            with self._session() as session:
                session.record_test(service_id, self.clock(), False, message)
            return False, message
        settings = self.settings()
        said = service.last_test_message
        for key in (settings.model, settings.embedding_model):
            parts = split_key(key)
            if parts is not None and parts[0] == service_id:
                ok, said = self.gateway.probe(service, parts[1], f"user:{by}")
                said = secrets.redact(said)
                with self._session() as session:
                    session.record_test(service_id, self.clock(), ok, said)
                if not ok:
                    return False, said
        return True, said

    def needs_model(self, service: Service) -> bool:
        """A chosen model of this service is missing from its list (CON-021.c)."""
        settings = self.settings()
        for key in (settings.model, settings.embedding_model):
            parts = split_key(key)
            if parts is not None and parts[0] == service.id and service.model(parts[1]) is None:
                return True
        return False

    def set_price(
        self, by: str, service_id: int, model_id: str, price_in: str, price_out: str
    ) -> None:
        """Type a model's prices; both empty go back to the next source (CON-019.c)."""
        service = self._editable(service_id)
        model = service.model(model_id)
        if model is None:
            raise ActionRefused(f"{service.name} has no model {model_id}")
        try:
            price_in_micro = check_price(price_in, "input")
            price_out_micro = check_price(price_out, "output")
        except ConnectionRejected as exc:
            raise ActionRefused(str(exc)) from None
        if (price_in_micro is None) != (price_out_micro is None):
            raise ActionRefused("give both prices, or neither")
        if price_in_micro is None or price_out_micro is None:
            reset = dataclasses.replace(model, price_source=PriceSource.UNKNOWN)
            kept = tuple(m for m in service.models if m.id != model_id)
            new_model = priced(service.kind, service.local, [reset], kept)[0]
            code, facts = "ai.price_reset", {"source": new_model.price_source.value}
        else:
            new_model = dataclasses.replace(
                model,
                price_in_micro=price_in_micro,
                price_out_micro=price_out_micro,
                price_source=PriceSource.TYPED,
                price_checked="",
            )
            code = "ai.price"
            facts = {"in": money_text(price_in_micro), "out": money_text(price_out_micro)}
        models = [new_model if m.id == model_id else m for m in service.models]
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.set_models(service_id, models, service.models_at or at.at)
            session.add_event(
                at,
                "llm-service-changed",
                code,
                {"model": model.name, "name": service.name, **facts},
                service.name,
            )

    def mark_embedding(self, by: str, service_id: int, model_id: str) -> None:
        """Mark a model as an embedding model, for searching by meaning only (CON-015)."""
        service = self._editable(service_id)
        if service.kind != ProviderKind.OPENAI_COMPATIBLE.value:
            raise ActionRefused(f"a model of {service.name} cannot be an embedding model")
        model = service.model(model_id)
        if model is None:
            raise ActionRefused(f"{service.name} has no model {model_id}")
        if model.embedding:
            return
        chosen = split_key(self.settings().model)
        if chosen == (service_id, model_id):
            raise ActionRefused(f"{model.name} is the model for all work; choose another first")
        marked = dataclasses.replace(model, embedding=True, marked=True)
        models = [marked if m.id == model_id else m for m in service.models]
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.set_models(service_id, models, service.models_at or at.at)
            session.add_event(
                at,
                "llm-service-changed",
                "ai.embedding",
                {"model": model.name, "name": service.name},
                service.name,
            )

    def remove_service(self, by: str, service_id: int) -> None:
        """Remove a service; a chosen model of it is no longer chosen (CON-020.b)."""
        old = self.service(service_id)
        at = self.instance.attribution(f"user:{by}")
        settings = self.settings()
        with self._session() as session:
            session.remove_service(service_id, at.at)
            for setting, key in (
                (MODEL_SETTING, settings.model),
                (EMBEDDING_SETTING, settings.embedding_model),
            ):
                parts = split_key(key)
                if parts is not None and parts[0] == service_id:
                    session.delete_setting(setting)
            session.add_event(at, "llm-service-removed", "ai.removed", {"name": old.name}, old.name)

    # ── signing in with OpenRouter (CON-017) ────────────────────────────────
    def start_sign_in(self, by: str, callback_url: str) -> str:
        """The sign-in page to open: PKCE S256 and a callback to autodo's own address."""
        now = self.clock()
        self._sign_ins = {s: v for s, v in self._sign_ins.items() if now - v.at < SIGN_IN_MAX_AGE}
        state = random.token_urlsafe(24)
        verifier = random.token_urlsafe(48)
        self._sign_ins[state] = SignIn(state, verifier, by, now)
        query = urlencode(
            {
                "callback_url": f"{callback_url}?state={state}",
                "code_challenge": challenge(verifier),
                "code_challenge_method": "S256",
            }
        )
        root = self.openrouter_url.removesuffix("/api/v1")
        page = OPENROUTER_SIGN_IN if root == "https://openrouter.ai" else f"{root}/auth"
        return f"{page}?{query}"

    def finish_sign_in(self, by: str, code: str, state: str | None = None) -> Service:
        """Exchange the code for a key, once, with its own sign-in's verifier (CON-017)."""
        now = self.clock()
        if state is None:
            mine = [s for s in self._sign_ins.values() if s.started_by == by]
            found = max(mine, key=lambda s: s.at) if mine else None
        else:
            found = self._sign_ins.get(state)
        if found is None or now - found.at >= SIGN_IN_MAX_AGE:
            raise ActionRefused(START_AGAIN)
        del self._sign_ins[found.state]
        code = code.strip()
        if not code:
            raise ActionRefused("paste the code OpenRouter shows")
        try:
            key = self.factory.exchange_code(
                self.openrouter_url, code, found.verifier, LIST_TIMEOUT
            )
        except ProviderFailure as exc:
            raise ActionRefused(
                f"OpenRouter did not give a key: {secrets.redact(str(exc))}"
            ) from None
        secrets.register(key)
        name = "OpenRouter"
        taken = {s.name for s in self.services()}
        number = 2
        while name in taken:
            name, number = f"OpenRouter {number}", number + 1
        return self.add_service(by, name, ProviderKind.OPENROUTER.value, self.openrouter_url, key)

    # ── the chosen models (LLM-020, LLM-021, RED-011) ───────────────────────
    def settings(self) -> AiSettings:
        return self.gateway.settings()

    def chosen(self) -> Target | None:
        return self.gateway.target(self.settings().model)

    def chosen_embedding(self) -> Target | None:
        return self.gateway.target(self.settings().embedding_model, embedding=True)

    def _set(self, by: str, key: str, value: object) -> None:
        from autodo.settings import Kept

        try:
            self.instance.setting_store.set(by, key, value)
        except Kept:
            raise ActionRefused("that model cannot be chosen for this") from None

    def choose_model(self, by: str, service_id: int, model_id: str) -> None:
        """Choose the model for all work; audited by the settings store (LLM-020.c)."""
        self._set(by, MODEL_SETTING, model_key(service_id, model_id))

    def choose_embedding(self, by: str, service_id: int | None, model_id: str = "") -> None:
        """Choose the model for searching by meaning, or none to turn it off (LLM-021)."""
        value = None if service_id is None else model_key(service_id, model_id)
        self._set(by, EMBEDDING_SETTING, value)

    def hide_names(self) -> bool:
        return self.settings().hide_names

    def set_hide_names(self, by: str, on: bool) -> None:
        """Turn *Hide names first* on or off; audited by the settings store (RED-011)."""
        self._set(by, HIDE_NAMES_SETTING, on)

    # ── costs, waits and the egress log (LLM-006, LLM-008, LLM-009) ─────────
    def currency(self) -> str:
        with self._session() as session:
            return session.get_setting(CURRENCY_SETTING) or DEFAULT_CURRENCY

    def spent_micro(self) -> int:
        """This calendar month's cost (UTC) of every call (LLM-008)."""
        with self._session() as session:
            return session.cost_since(month_start(self.clock()))

    def limit_micro(self) -> int | None:
        return self.settings().limit_micro

    def waits(self) -> dict[str, WaitSummary]:
        with self._session() as session:
            return session.waits_since(self.clock() - WAIT_WINDOW)

    def uses_this_month(self) -> dict[int, int]:
        """Requests per service this calendar month (UTC), for Connections (CFG-011)."""
        with self._session() as session:
            found = session.list_attempts(since=month_start(self.clock()))
        uses: dict[int, int] = {}
        for attempt in found:
            uses[attempt.service_id] = uses.get(attempt.service_id, 0) + 1
        return uses

    def egress(
        self, workload: str | None, service_id: int | None, offset: int, limit: int
    ) -> tuple[list[Attempt], int]:
        with self._session() as session:
            rows = session.list_attempts(
                egress_only=True,
                workload=workload or None,
                service_id=service_id,
                offset=offset,
                limit=limit,
            )
            total = session.count_egress(workload or None, service_id)
        return rows, total

    def numbers(self) -> list[TaskNumbers]:
        """How the chosen model did per task lately, the most asked first (CFG-048)."""
        chosen = self.chosen()
        if chosen is None:
            return []
        since = self.clock() - NUMBERS_WINDOW
        with self._session() as session:
            found = session.list_attempts(since=since, service_id=chosen.id)
        tasks: dict[str, list[Attempt]] = {}
        for a in found:
            answered = a.outcome != UNREACHABLE and a.workload != PROBE_WORKLOAD
            if answered and a.model == chosen.model_id:
                tasks.setdefault(a.workload, []).append(a)
        made = [
            TaskNumbers(
                workload,
                answers=len(them),
                unusable=sum(not a.schema_valid for a in them),
                unsure=sum(a.outcome == LOW_CONFIDENCE for a in them),
                median_ms=round(median(a.latency_ms for a in them)),
                cost_micro=sum(a.cost_micro for a in them),
            )
            for workload, them in tasks.items()
        ]
        return sorted(made, key=lambda n: (-n.answers, n.workload))

    # ── the recorder (LLM-023 to LLM-025, RED-012) ──────────────────────────
    def recording(self) -> Recording | None:
        """Who turned the recorder on and until when; ``None`` while it is off."""
        self.end_recording()
        return self.recorder.recording()

    def start_recording(self, by: str) -> None:
        self.end_recording()
        if self.recorder.start(by, self.clock()):
            self.instance.record(f"user:{by}", "llm-recorder", "ai.recorder_on")

    def stop_recording(self, by: str) -> None:
        self.end_recording()
        if self.recorder.stop():
            self.instance.record(f"user:{by}", "llm-recorder", "ai.recorder_off")

    def end_recording(self) -> None:
        """Stop a recorder whose day is over; the scheduler looks every half minute (LLM-023.b)."""
        if self.recorder.expire(self.clock()) and self.instance.holds_lease():
            self.instance.record("system", "llm-recorder", "ai.recorder_ended")

    def recorded(self, user: str) -> list[RecordedCall]:
        """The recorded calls ``user`` may see, newest first (CFG-046, CFG-047.d)."""
        return [] if self.recording() is None else self.recorder.calls(user)

    def recorded_call(self, user: str, call_id: str) -> RecordedCall:
        found = next((c for c in self.recorded(user) if c.id == call_id), None)
        if found is None:
            raise ActionRefused("there is no such recorded call")
        return found

    def try_hiding(self, user: str, call_id: str) -> HidingTried | None:
        """What an online service would have been sent; ``None`` when the name finder failed."""
        call = self.recorded_call(user, call_id)
        if not call.local or call.left_out:
            raise ActionRefused("the name hiding cannot be tried on this call")
        return self.gateway.try_hiding(call)
