"""The LLM gateway on an instance: connections, policies, egress log, scores and evals.

The composition root for ``core/llm`` (design D1): it binds the gateway to the instance's store,
clock and provider factory, validates what users submit, and records it in the audit log.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from autodo.adapters.locks import job_lock
from autodo.core import redaction as secrets
from autodo.core.jobs import JobFailed, JobOutcome, JobRunner
from autodo.core.llm.builtin import default_registry
from autodo.core.llm.connections import ConnectionRejected, check_connection
from autodo.core.llm.costs import (
    CURRENCY_SETTING,
    DEFAULT_CURRENCY,
    check_currency,
    money_text,
)
from autodo.core.llm.evals import (
    EvalCase,
    EvalSets,
    packaged_eval_set,
    run_case,
    run_evals,
    score,
)
from autodo.core.llm.router import PROBE_WORKLOAD, Gateway, month_start, stored_to_settings
from autodo.core.llm.scoreboard import ScoreRow, score_rows
from autodo.core.llm.workloads import (
    ALL_TASKS,
    ALLOWED_CLASSES,
    PER_MILLE,
    Mode,
    Policy,
    PolicyRejected,
    Profile,
    Settings,
    Workload,
    check_defaults,
    check_mode,
    defaults_of,
    ratio_text,
    resolve,
)
from autodo.ports.assistant import ASSISTANT, AssistantSession, Graduation, PersonalCase
from autodo.ports.llm import (
    Attempt,
    Connection,
    EvalResult,
    LlmSession,
    ProviderFactory,
    StoredPolicy,
    WaitSummary,
)

if TYPE_CHECKING:
    from autodo.instance import Instance

EVAL_JOB = "llm.evals"
GRADUATION_WINDOW, GRADUATION_RATE_PM = 50, 900
PERSONAL_CASES = 200
WAIT_WINDOW = timedelta(days=7)
SCORE_WINDOW = timedelta(days=30)
NOT_HERE = "not reachable here"


class ActionRefused(Exception):
    """A user action that may not be done. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class WorkloadRow:
    workload: Workload
    policy: Policy
    is_default: bool
    """Nothing is set for this workload itself (LLM-016)."""
    waiting: WaitSummary | None
    cost_month: str
    budget: str
    threshold: str
    judge_rate: str
    graduation: Graduation | None = None
    """The escalation pause of a ``local_first`` workload (LLM-012); ``None`` otherwise."""
    own: Settings | None = None
    """What a user set for this workload itself; the rest is *Same as all tasks* (LLM-016)."""
    inherited: Policy | None = None
    """The policy this workload has where it sets nothing itself (LLM-016)."""

    @property
    def entities(self) -> bool:
        """Names are hidden first for this workload (RED-004)."""
        return (self.policy.profile or self.workload.profile) is Profile.IDENTIFIERS_AND_ENTITIES


def profile_word(profile: Profile | None) -> str:
    if profile is None:
        return ""
    return "on" if profile is Profile.IDENTIFIERS_AND_ENTITIES else "off"


def policy_fields(policy: Policy, workload: Workload | None = None) -> dict[str, str]:
    """A policy in effect, as a form shows it."""
    profile = policy.profile or (None if workload is None else workload.profile)
    return {
        "mode": policy.mode.value,
        "cloud_start": "" if policy.cloud_start is None else policy.cloud_start.value,
        "threshold": ratio_text(policy.threshold_pm),
        "without_local_redaction": policy.without_local_redaction.value,
        "budget": "" if policy.budget_micro is None else money_text(policy.budget_micro),
        "judge_rate": ratio_text(policy.judge_rate_pm),
        "profile": profile_word(profile),
    }


def settings_fields(settings: Settings | None) -> dict[str, str]:
    """What a user set, as a form shows it; empty is *Same as all tasks* or not set (LLM-016)."""
    s = settings or Settings()
    return {
        "mode": "" if s.mode is None else s.mode.value,
        "cloud_start": "" if s.cloud_start is None else s.cloud_start.value,
        "threshold": "" if s.threshold_pm is None else ratio_text(s.threshold_pm),
        "without_local_redaction": ""
        if s.without_local_redaction is None
        else s.without_local_redaction.value,
        "budget": "" if s.budget_micro is None else money_text(s.budget_micro),
        "judge_rate": "" if s.judge_rate_pm is None else ratio_text(s.judge_rate_pm),
        "profile": profile_word(s.profile),
        "thinking": "" if s.thinking is None else s.thinking.value,
    }


def describe_policy(policy: Policy) -> str:
    f = policy_fields(policy)
    parts = [f["mode"]]
    if f["cloud_start"]:
        parts.append(f"from {f['cloud_start']}")
    parts.append(f"threshold {f['threshold']}")
    parts.append(f"without local redaction: {f['without_local_redaction']}")
    parts.append(f"budget {f['budget'] or 'none'}")
    parts.append(f"judge rate {f['judge_rate']}")
    if f["profile"]:
        parts.append(f"hide names first: {f['profile']}")
    return ", ".join(parts)


def describe_settings(settings: Settings | None, unset: str) -> str:
    """What a user set, for the audit log; fields not set read as ``unset``."""
    f = settings_fields(settings)
    labels = {
        "mode": "mode",
        "cloud_start": "cloud start",
        "threshold": "threshold",
        "without_local_redaction": "without local redaction",
        "budget": "budget",
        "judge_rate": "judge rate",
        "profile": "hide names first",
        "thinking": "thinking",
    }
    return ", ".join(f"{label} {f[key] or unset}" for key, label in labels.items())


class _InstanceStore:
    """The instance's database, looked up per session so a locked vault fails cleanly."""

    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def session(self) -> Generator[LlmSession]:
        with self.instance.store.session() as session:
            yield session


class LlmService:
    def __init__(
        self,
        instance: Instance,
        factory: ProviderFactory,
        eval_sets: EvalSets = packaged_eval_set,
        rng: Callable[[], float] | None = None,
    ) -> None:
        self.instance = instance
        self.registry = default_registry()
        from autodo.scopes import WORKLOADS
        from autodo.search import INDEX_EMBED

        for workload in (*WORKLOADS, INDEX_EMBED):
            self.registry.register(workload)
        if instance.options.builtin_modules:
            from autodo.archive import WORKLOADS as ARCHIVE_WORKLOADS
            from autodo.mail import WORKLOADS as MAIL_WORKLOADS

            for workload in (*MAIL_WORKLOADS, *ARCHIVE_WORKLOADS):
                self.registry.register(workload)
        self.eval_sets = eval_sets
        kwargs = {} if rng is None else {"rng": rng}
        self.gateway = Gateway(
            self.registry,
            _InstanceStore(instance),
            factory,
            lambda: instance.instance_id,
            instance.clock,
            scope_profile=lambda workload, scope: instance.scopes.scope_profile(workload, scope),
            known_values=lambda: instance.subjects.known_values(),
            graduation=self.escalation_paused,
            language=instance.language,
            **kwargs,  # pyright: ignore[reportArgumentType]
        )

    @property
    def clock(self) -> Callable[[], datetime]:
        return self.instance.clock

    def _session(self):
        return self.instance.store.session()

    def register_keys(self) -> None:
        """Keep every stored API key out of logs and job messages (CON-003)."""
        with self._session() as session:
            for connection in session.list_connections(include_removed=True):
                if connection.api_key:
                    secrets.register(connection.api_key)

    # ── connections (CON) ───────────────────────────────────────────────────
    def connections(self) -> list[Connection]:
        with self._session() as session:
            return session.list_connections(include_removed=False)

    def all_connections(self) -> list[Connection]:
        with self._session() as session:
            return session.list_connections(include_removed=True)

    def connection(self, connection_id: int) -> Connection:
        with self._session() as session:
            found = session.get_connection(connection_id)
        if found is None or found.removed_at is not None:
            raise ActionRefused("there is no such connection")
        return found

    def here(self, connection: Connection) -> bool:
        return connection.usable_on(self.instance.instance_id)

    def _editable(self, connection_id: int) -> Connection:
        found = self.connection(connection_id)
        if not self.here(found):
            raise ActionRefused(f"{found.name} is tied to another instance and is {NOT_HERE}")
        return found

    def _name_free(self, name: str, except_id: int | None = None) -> None:
        for other in self.connections():
            if other.name == name and other.id != except_id:
                raise ActionRefused(f"a connection named {name} already exists")

    def add_connection(
        self,
        by: str,
        name: str,
        kind: str,
        base_url: str,
        model: str,
        model_class: str,
        api_key: str,
        price_in: str,
        price_out: str,
        embedding: bool = False,
    ) -> Connection:
        try:
            fields = check_connection(
                name, kind, base_url, model, model_class, price_in, price_out, embedding
            )
        except ConnectionRejected as exc:
            raise ActionRefused(str(exc)) from None
        self._name_free(fields.name)
        key = api_key.strip() or None
        if key:
            secrets.register(key)
        tied = self.instance.instance_id if fields.model_class.value == "local" else None
        actor = f"user:{by}"
        with self._session() as session:
            new_id = session.add_connection(fields, key, tied, self.instance.attribution(actor))
            binding = "tied to this instance" if tied else "portable"
            session.add_event(
                self.instance.attribution(actor),
                "llm-connection-added",
                f"{by} added the model connection {fields.name} ({fields.model_class.value}, "
                f"{fields.host}, {binding}{', embedding model' if fields.embedding else ''})",
                fields.name,
            )
        return self.connection(new_id)

    def update_connection(
        self,
        by: str,
        connection_id: int,
        name: str,
        kind: str,
        base_url: str,
        model: str,
        model_class: str,
        api_key: str,
        price_in: str,
        price_out: str,
        embedding: bool | None = None,
    ) -> None:
        old = self._editable(connection_id)
        keep = old.embedding if embedding is None else embedding
        try:
            fields = check_connection(
                name, kind, base_url, model, model_class, price_in, price_out, keep
            )
        except ConnectionRejected as exc:
            raise ActionRefused(str(exc)) from None
        if (old.tied_instance_id is None) != (fields.model_class.value != "local"):
            raise ActionRefused(
                "a connection cannot move between local and cloud; add a new one instead"
            )
        self._name_free(fields.name, connection_id)
        key = api_key.strip() or None
        if key:
            secrets.register(key)
        changes = [
            f"{label} {getattr(old, attr)} → {getattr(fields, attr)}"
            for label, attr in (
                ("name", "name"),
                ("kind", "kind"),
                ("URL", "base_url"),
                ("model", "model"),
                ("class", "model_class"),
                ("input price", "price_in_micro"),
                ("output price", "price_out_micro"),
                ("embedding model", "embedding"),
            )
            if getattr(old, attr) != getattr(fields, attr)
        ]
        if key:
            changes.append("a new API key")
        actor = f"user:{by}"
        with self._session() as session:
            session.update_connection(connection_id, fields, key, self.instance.attribution(actor))
            session.add_event(
                self.instance.attribution(actor),
                "llm-connection-changed",
                f"{by} changed the model connection {old.name}: "
                + ("; ".join(changes) or "no changes"),
                fields.name,
            )

    def remove_connection(self, by: str, connection_id: int) -> None:
        old = self.connection(connection_id)
        actor = f"user:{by}"
        with self._session() as session:
            session.remove_connection(connection_id, self.clock())
            session.add_event(
                self.instance.attribution(actor),
                "llm-connection-removed",
                f"{by} removed the model connection {old.name}",
                old.name,
            )

    def set_connection_enabled(self, by: str, connection_id: int, enabled: bool) -> None:
        """Switch a model on or off; it keeps its settings and history (CON-007)."""
        old = self._editable(connection_id)
        if old.enabled == enabled:
            return
        actor = f"user:{by}"
        with self._session() as session:
            session.set_connection_enabled(connection_id, enabled, self.instance.attribution(actor))
            session.add_event(
                self.instance.attribution(actor),
                "llm-connection-switched",
                f"{by} switched the model connection {old.name} {'on' if enabled else 'off'}",
                old.name,
            )

    def test_connection(self, by: str, connection_id: int) -> tuple[bool, str]:
        connection = self._editable(connection_id)
        ok, message = self.gateway.probe(connection, f"user:{by}")
        message = secrets.redact(message)
        with self._session() as session:
            session.record_test(connection_id, self.clock(), ok, message)
        return ok, message

    # ── workloads and policies (LLM-001, LLM-002, LLM-006 to LLM-008) ───────
    def currency(self) -> str:
        with self._session() as session:
            return session.get_setting(CURRENCY_SETTING) or DEFAULT_CURRENCY

    def set_currency(self, by: str, text: str) -> None:
        try:
            code = check_currency(text)
        except ValueError as exc:
            raise ActionRefused(str(exc)) from None
        old = self.currency()
        if code == old:
            return
        actor = f"user:{by}"
        with self._session() as session:
            session.set_setting(CURRENCY_SETTING, code, self.instance.attribution(actor))
            session.add_event(
                self.instance.attribution(actor),
                "setting",
                f"{by} set the LLM currency from {old} to {code}",
            )

    def workload_rows(self) -> list[WorkloadRow]:
        now = self.clock()
        with self._session() as session:
            saved = stored_to_settings(session.get_policy(ALL_TASKS))
            waits = session.waits_since(now - WAIT_WINDOW)
            rows: list[WorkloadRow] = []
            for workload in self.registry.all():
                stored = None if workload.locked else session.get_policy(workload.name)
                own = stored_to_settings(stored)
                if own is None or own.mode is None:
                    own = None
                policy = self.gateway.policy(workload)
                spent = session.cost_since(workload.name, month_start(now))
                f = policy_fields(policy, workload)
                rows.append(
                    WorkloadRow(
                        workload,
                        policy,
                        stored is None,
                        waits.get(workload.name),
                        money_text(spent),
                        f["budget"],
                        f["threshold"],
                        f["judge_rate"],
                        self._graduation(session, workload.name)
                        if policy.mode is Mode.LOCAL_FIRST
                        else None,
                        own,
                        resolve(workload, None, saved),
                    )
                )
        return rows

    def all_tasks(self) -> Settings:
        """The defaults in effect: saved, else recommended (LLM-016)."""
        with self._session() as session:
            return defaults_of(stored_to_settings(session.get_policy(ALL_TASKS)))

    def shared_spent(self) -> str:
        """This month's cost of all workloads together, against the budget (LLM-008)."""
        return money_text(self.shared_spent_micro())

    def shared_spent_micro(self) -> int:
        since = month_start(self.clock())
        names = self.gateway.sharing_budget()
        with self._session() as session:
            return sum(session.cost_since(name, since) for name in names)

    def uses_this_month(self) -> dict[int, int]:
        """Requests per connection this calendar month (UTC), for the Back office (CFG-011)."""
        with self._session() as session:
            found = session.list_attempts(since=month_start(self.clock()))
        uses: dict[int, int] = {}
        for attempt in found:
            uses[attempt.connection_id] = uses.get(attempt.connection_id, 0) + 1
        return uses

    def hide_names(self) -> bool:
        """*Hide names first* in the defaults (RED-004)."""
        return self.all_tasks().profile is not Profile.IDENTIFIERS

    def set_hide_names(self, by: str, on: bool) -> None:
        """Turn *Hide names first* on or off, keeping the other defaults; audited (RED-004)."""
        fields = settings_fields(self.all_tasks())
        fields["profile"] = "on" if on else "off"
        self.set_policy(by, ALL_TASKS, **fields)

    # ── the escalation pause (LLM-012, design D9) ───────────────────────────
    @staticmethod
    def _graduation(session: AssistantSession, workload: str) -> Graduation:
        return session.get_graduation(workload) or Graduation(
            workload, True, GRADUATION_WINDOW, GRADUATION_RATE_PM, False, 0
        )

    def local_outcomes(self, session: AssistantSession, workload: str, window: int) -> list[bool]:
        """The newest ``window`` user outcomes on accepted local answers, newest first."""
        feedback = session.feedback()
        accepted = session.accepted_attempts(sorted({f.call_id for f in feedback}))
        found = [
            (f.at, f.outcome == "agree")
            for f in feedback
            if (a := accepted.get(f.call_id)) is not None and a[3] == workload and a[2] == "local"
        ]
        found.sort(key=lambda pair: pair[0], reverse=True)
        return [agree for _at, agree in found[:window]]

    def escalation_paused(self, workload: str) -> bool:
        """Whether local answers of ``workload`` skip the threshold now; audits each change."""
        try:
            store = self.instance.store
        except Exception:
            return False
        with store.session() as session:
            current = self._graduation(session, workload)
            outcomes = self.local_outcomes(session, workload, current.window)
            full = len(outcomes) >= current.window and current.window > 0
            share = round(PER_MILLE * sum(outcomes) / len(outcomes)) if outcomes else 0
            paused = current.enabled and full and share >= current.rate_pm
            if (paused, share) != (current.paused, current.share_pm):
                session.set_graduation(
                    dataclasses.replace(current, paused=paused, share_pm=share), self.clock()
                )
            if paused != current.paused:
                at = self.instance.attribution(ASSISTANT)
                text = (
                    f"escalation of {workload} paused: local answers agree with users "
                    f"{share // 10}% of the time"
                    if paused
                    else f"escalation of {workload} resumed: agreement fell to {share // 10}%"
                )
                session.add_event(at, "graduation", text, workload)
        return paused

    def set_graduation(
        self, by: str, workload: str, enabled: bool, window_text: str, rate_text: str
    ) -> None:
        declared = self.registry.get(workload)
        if declared is None:
            raise ActionRefused(f"there is no workload {workload}")
        try:
            window = int(window_text.strip())
        except ValueError:
            raise ActionRefused("the window is a whole number of outcomes") from None
        if not 1 <= window <= 1000:
            raise ActionRefused("the window is between 1 and 1000 outcomes")
        try:
            rate_pm = round(float(rate_text.strip()) * PER_MILLE)
        except ValueError:
            raise ActionRefused("the rate is a number between 0 and 1") from None
        if not 0 <= rate_pm <= PER_MILLE:
            raise ActionRefused("the rate is a number between 0 and 1")
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            old = self._graduation(session, workload)
            new = dataclasses.replace(old, enabled=enabled, window=window, rate_pm=rate_pm)
            if new == old:
                return
            session.set_graduation(new, at.at)
            state = "on" if enabled else "off"
            session.add_event(
                at,
                "graduation",
                f"{by} set the escalation pause of {workload} {state}, window {window}, "
                f"rate {ratio_text(rate_pm)}",
                workload,
            )

    def set_policy(
        self,
        by: str,
        name: str,
        mode: str,
        cloud_start: str = "",
        threshold: str = "",
        without_local_redaction: str = "",
        budget: str = "",
        judge_rate: str = "",
        profile: str = "",
        thinking: str = "",
    ) -> None:
        """Save the defaults (``name`` ``*``), or a workload's own mode, empty for the defaults
        (LLM-002, LLM-016). A workload takes nothing else of its own."""
        everyone = name == ALL_TASKS
        workload = None if everyone else self.registry.get(name)
        try:
            if workload is not None:
                new = check_mode(workload, mode)
            elif everyone:
                new = check_defaults(
                    mode,
                    cloud_start,
                    threshold,
                    without_local_redaction,
                    budget,
                    judge_rate,
                    profile,
                    thinking,
                )
            else:
                raise ActionRefused(f"there is no workload {name}")
        except PolicyRejected as exc:
            raise ActionRefused(str(exc)) from None
        actor = f"user:{by}"
        at = self.instance.attribution(actor)
        with self._session() as session:
            stored = stored_to_settings(session.get_policy(name))
            if everyone:
                old_text = describe_settings(defaults_of(stored), "none")
                new_text = describe_settings(new, "none")
                what = "the defaults"
                unchanged = stored == new
            else:
                old_mode = None if stored is None else stored.mode
                old_text = "use defaults" if old_mode is None else old_mode.value
                new_text = "use defaults" if new.mode is None else new.mode.value
                what = f"where {name} may run"
                unchanged = old_mode == new.mode
            if unchanged:
                return
            session.set_policy(
                StoredPolicy(
                    workload=name,
                    mode=None if new.mode is None else new.mode.value,
                    cloud_start=None if new.cloud_start is None else new.cloud_start.value,
                    threshold_pm=new.threshold_pm,
                    without_local_redaction=None
                    if new.without_local_redaction is None
                    else new.without_local_redaction.value,
                    budget_micro=new.budget_micro,
                    judge_rate_pm=new.judge_rate_pm,
                    updated_at=at.at,
                    updated_by=actor,
                    profile=None if new.profile is None else new.profile.value,
                    thinking=None if new.thinking is None else new.thinking.value,
                ),
                self.instance.instance_id,
            )
            session.add_event(
                at, "llm-policy", f"{by} changed {what} from {old_text} to {new_text}", name
            )

    # ── egress log (LLM-009) ────────────────────────────────────────────────
    def egress(
        self, workload: str | None, connection_id: int | None, offset: int, limit: int
    ) -> tuple[list[Attempt], int]:
        with self._session() as session:
            rows = session.list_attempts(
                egress_only=True,
                workload=workload or None,
                connection_id=connection_id,
                offset=offset,
                limit=limit,
            )
            total = session.count_egress(workload or None, connection_id)
        return rows, total

    # ── scoreboard and evals (MSC) ──────────────────────────────────────────
    def score_rows(self) -> list[ScoreRow]:
        now = self.clock()
        since = now - SCORE_WINDOW
        with self._session() as session:
            attempts = [
                a for a in session.list_attempts(since=since) if a.workload != PROBE_WORKLOAD
            ]
            evals = session.latest_eval_results()
            judgements = session.list_judgements(since)
            connections = session.list_connections(include_removed=True)
            feedback = session.feedback(since)
            accepted = session.accepted_attempts(sorted({f.call_id for f in feedback}))
            personal = session.personal_results()
        votes: dict[tuple[str, int], tuple[int, int]] = {}
        for f in feedback:
            found = accepted.get(f.call_id)
            if found is None:
                continue
            key = (found[3], found[0])
            agreed, total = votes.get(key, (0, 0))
            votes[key] = (agreed + (f.outcome == "agree"), total + 1)
        return score_rows(
            attempts, evals, judgements, connections, month_start(now), votes, personal
        )

    def run_evals(self, by: str, connection_id: int) -> JobOutcome:
        """Run every eval set the connection's class may serve, as a recorded job (MSC-002)."""
        connection = self._editable(connection_id)
        actor = f"job:{EVAL_JOB}"

        def work() -> str:
            results = run_evals(self.gateway, connection, self.eval_sets, actor)
            personal = self._personal_evals(connection, actor)
            if not results and not personal:
                raise JobFailed(f"no eval set applies to {connection.name}")
            with self._session() as session:
                for result in results:
                    session.add_eval_result(result, None)
                for result in personal:
                    session.add_personal_result(
                        connection.id, result.workload, result.cases, result.accuracy_pm, result.at
                    )
            parts = [
                f"{r.workload} {ratio_text(r.accuracy_pm)} over {r.cases} cases" for r in results
            ]
            parts += [
                f"{r.workload} personal {ratio_text(r.accuracy_pm)} over {r.cases} cases"
                for r in personal
            ]
            return f"{connection.name}: " + ", ".join(parts)

        runner = JobRunner(
            self.instance.store,
            self.instance.instance_id,
            lambda name: job_lock(self.instance.paths.locks, name),
            self.clock,
        )
        return runner.run(EVAL_JOB, work, started_by=f"user:{by}")

    def _personal_evals(self, connection: Connection, actor: str) -> list[EvalResult]:
        """Run the personal cases of each workload whose policy allows the class (MSC-007)."""
        with self._session() as session:
            cases = session.personal_cases()
        by_workload: dict[str, list[EvalCase]] = {}
        for case in cases:
            by_workload.setdefault(case.workload, []).append(EvalCase(case.input, case.expect))
        results: list[EvalResult] = []
        for name, found in sorted(by_workload.items()):
            workload = self.registry.get(name)
            if workload is None:
                continue
            if connection.model_class not in ALLOWED_CLASSES[self.gateway.policy(workload).mode]:
                continue
            scores = [run_case(self.gateway, workload, c, connection.id, actor) for c in found]
            results.append(score(connection.id, name, scores, self.clock()))
        return results

    def personal_cases(self) -> list[PersonalCase]:
        with self._session() as session:
            return session.personal_cases()

    def delete_personal_case(self, by: str, case_id: int) -> None:
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.delete_personal_case(case_id)
            session.add_event(at, "eval", f"{by} deleted personal eval case {case_id}")

    def keep_case(
        self, session: AssistantSession, call_id: str, corrected: dict[str, Any], at: datetime
    ) -> None:
        """Store a user's correction as a personal eval case (MSC-007, design D9)."""
        kept = session.kept_input(call_id)
        if kept is None:
            return
        workload = self.registry.get(kept[0])
        if workload is None:
            return
        expect = {f: corrected[f] for f in workload.correction_fields if f in corrected}
        if expect:
            session.add_personal_case(workload.name, kept[1], expect, at, PERSONAL_CASES)

    def eval_runs(self) -> list[str]:
        with self._session() as session:
            runs = [r for r in session.list_job_runs() if r.job == EVAL_JOB]
        return [
            f"{r.started_at:%Y-%m-%d %H:%M} UTC {r.status.value}: {r.message}"
            for r in reversed(runs[-5:])
        ]
