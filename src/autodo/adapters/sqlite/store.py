"""The working database on SQLCipher (spec VLT-003.a, USR-006, design D4).

The database file is encrypted with the vault's ``db`` purpose key. The key reaches the driver
only as the ``PRAGMA key`` statement; SQLAlchemy never logs statements here.
"""

from __future__ import annotations

import json
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, Engine, Row, create_engine, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import QueuePool
from sqlcipher3 import dbapi2  # pyright: ignore[reportMissingTypeStubs]

from autodo.adapters.sqlite import tables as t
from autodo.adapters.sqlite.assistant_store import AssistantStoreMixin
from autodo.adapters.sqlite.followup_store import FollowupStoreMixin
from autodo.adapters.sqlite.fx_store import FxStoreMixin
from autodo.adapters.sqlite.inbox_store import InboxStoreMixin
from autodo.adapters.sqlite.ledger_store import LedgerStoreMixin
from autodo.adapters.sqlite.mail_store import MailStoreMixin
from autodo.adapters.sqlite.net_worth_store import NetWorthStoreMixin
from autodo.adapters.sqlite.reconcile_store import ReconcileStoreMixin
from autodo.adapters.sqlite.scope_store import ScopeStoreMixin
from autodo.adapters.sqlite.search_store import SearchStoreMixin
from autodo.adapters.sqlite.tuning_store import TuningStoreMixin
from autodo.adapters.sqlite.vat_store import VatStoreMixin
from autodo.ports.jobs import JobHistory, JobRun, JobStatus
from autodo.ports.llm import (
    Attempt,
    ConnectionFields,
    EvalResult,
    Judgement,
    ModelClass,
    StoredPolicy,
    WaitSummary,
)
from autodo.ports.llm import Connection as LlmConnection
from autodo.ports.store import Attribution, AuditEvent, DuplicateUser, NewerDatabase, UserRecord

MIGRATIONS = Path(__file__).parent / "migrations"
DB_DIR = "db"
DB_FILE = "autodo.db"


def _ts(value: datetime) -> str:
    return value.isoformat()


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def connect(path: Path, key: bytes, *, read_only: bool = False) -> Any:
    """An open SQLCipher connection keyed with ``key``."""
    target = f"file:{path}?mode=ro" if read_only else str(path)
    connect_fn: Any = getattr(dbapi2, "connect")  # noqa: B009 - the stub-less module hides it
    connection: Any = connect_fn(target, uri=read_only, timeout=30, check_same_thread=False)
    connection.execute("PRAGMA cipher_log_level = NONE")
    connection.execute(f"PRAGMA key = \"x'{key.hex()}'\"")
    connection.execute("PRAGMA foreign_keys=ON")
    if not read_only:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=FULL")
    return connection


def create_cipher_engine(path: Path, key: bytes) -> Engine:
    """An engine whose threads take turns with a pool of connections. The URL names no file, which
    would otherwise give one connection per thread, closed under another thread's feet once more
    than five threads hold one."""
    return create_engine(
        "sqlite+pysqlite://",
        module=dbapi2,
        creator=lambda: connect(path, key),
        poolclass=QueuePool,
        echo=False,
        hide_parameters=True,
    )


def migrate(engine: Engine) -> None:
    """Upgrade to the newest schema in one transaction.

    Foreign keys are off while a migration rebuilds a table that others point to, as SQLite asks
    for table rebuilds, and every key is checked before the transaction commits.
    """
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    known = {script.revision for script in ScriptDirectory.from_config(config).walk_revisions()}
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        try:
            with connection.begin():
                current = MigrationContext.configure(connection).get_current_heads()
                unknown = [revision for revision in current if revision not in known]
                if unknown:
                    # Written by a newer autodo: upgrading or writing would damage it (REL-007.b).
                    raise NewerDatabase(", ".join(unknown))
                config.attributes["connection"] = connection
                command.upgrade(config, "head")
                broken = connection.exec_driver_sql("PRAGMA foreign_key_check").first()
                if broken is not None:
                    raise IntegrityError("PRAGMA foreign_key_check", None, Exception(broken[0]))
        finally:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()


class SqliteStore:
    """One SQLCipher file and its unit-of-work sessions."""

    def __init__(self, engine: Engine, path: Path) -> None:
        self.engine = engine
        self.path = path

    @classmethod
    def open(cls, path: Path, key: bytes, *, reconcile: bool = False) -> SqliteStore:
        """Open and migrate. With ``reconcile`` (the dev loop only, DEV-007), tables whose shape was
        edited in place are brought in line with today's schema, keeping their rows."""
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        engine = create_cipher_engine(path, key)
        try:
            migrate(engine)
            if reconcile:
                from autodo.adapters.sqlite.dev_schema import reconcile as bring_in_line

                bring_in_line(engine)
        except NewerDatabase:
            engine.dispose()
            raise
        path.chmod(0o600)
        return cls(engine, path)

    def close(self) -> None:
        self.engine.dispose()

    @contextmanager
    def session(self) -> Generator[SqliteSession]:
        with self.engine.begin() as connection:
            yield SqliteSession(connection)


def _run(row: Row[Any]) -> JobRun:
    m = row._asdict()  # pyright: ignore[reportPrivateUsage] - public Row API despite the underscore
    finished = m["finished_at"]
    return JobRun(
        id=int(m["id"]),
        job=str(m["job"]),
        actor=str(m["actor"]),
        instance_id=str(m["instance_id"]),
        started_by=m["started_by"],
        started_at=_dt(m["started_at"]),
        finished_at=None if finished is None else _dt(finished),
        status=JobStatus(m["status"]),
        message=str(m["message"]),
    )


def _user(row: Row[Any]) -> UserRecord:
    m = row._asdict()  # pyright: ignore[reportPrivateUsage]
    theme = m.get("theme")
    seen = m.get("last_seen_version")
    return UserRecord(
        str(m["name"]),
        _dt(m["created_at"]),
        str(m["created_by"]),
        str(m["instance_id"]),
        None if theme is None else str(theme),
        None if seen is None else str(seen),
        None if m.get("area_id") is None else int(m["area_id"]),
    )


class SqliteSession(
    ScopeStoreMixin,
    AssistantStoreMixin,
    MailStoreMixin,
    FollowupStoreMixin,
    LedgerStoreMixin,
    ReconcileStoreMixin,
    NetWorthStoreMixin,
    FxStoreMixin,
    VatStoreMixin,
    InboxStoreMixin,
    SearchStoreMixin,
    TuningStoreMixin,
):
    def __init__(self, connection: Connection) -> None:
        self.c = connection

    # ── instance ────────────────────────────────────────────────────────────
    def add_instance(self, instance_id: str, name: str, by: Attribution) -> None:
        self.c.execute(
            t.instance.insert().values(
                id=instance_id,
                name=name,
                created_at=_ts(by.at),
                created_by=by.actor,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )

    def instance_name(self, instance_id: str) -> str | None:
        value = self.c.execute(
            select(t.instance.c.name).where(t.instance.c.id == instance_id)
        ).scalar_one_or_none()
        return None if value is None else str(value)

    def rename_instance(self, instance_id: str, name: str, by: Attribution) -> None:
        self.c.execute(
            update(t.instance)
            .where(t.instance.c.id == instance_id)
            .values(name=name, updated_at=_ts(by.at), updated_by=by.actor)
        )

    # ── users ───────────────────────────────────────────────────────────────
    def add_user(self, name: str, by: Attribution, version: str | None = None) -> UserRecord:
        try:
            with self.c.begin_nested():
                self.c.execute(
                    t.app_user.insert().values(
                        name=name,
                        created_at=_ts(by.at),
                        created_by=by.actor,
                        instance_id=by.instance_id,
                        last_seen_version=version,
                    )
                )
        except IntegrityError:
            raise DuplicateUser(name) from None
        return UserRecord(name, by.at, by.actor, by.instance_id, last_seen_version=version)

    def get_user(self, name: str) -> UserRecord | None:
        row = self.c.execute(select(t.app_user).where(t.app_user.c.name == name)).first()
        return None if row is None else _user(row)

    def list_users(self) -> list[UserRecord]:
        return [_user(r) for r in self.c.execute(select(t.app_user).order_by(t.app_user.c.name))]

    def remove_user(self, name: str) -> None:
        self.c.execute(delete(t.calendar_feed).where(t.calendar_feed.c.user_name == name))
        self.c.execute(delete(t.user_setting).where(t.user_setting.c.user_name == name))
        self.c.execute(delete(t.app_user).where(t.app_user.c.name == name))

    def set_theme(self, name: str, theme: str | None, by: Attribution) -> None:
        self.c.execute(
            update(t.app_user)
            .where(t.app_user.c.name == name)
            .values(theme=theme, theme_at=_ts(by.at), theme_by=by.actor)
        )

    def set_user_area(self, name: str, area_id: int | None) -> None:
        self.c.execute(update(t.app_user).where(t.app_user.c.name == name).values(area_id=area_id))

    def set_last_seen_version(self, name: str, version: str) -> None:
        self.c.execute(
            update(t.app_user).where(t.app_user.c.name == name).values(last_seen_version=version)
        )

    # ── audit log ───────────────────────────────────────────────────────────
    def add_event(
        self, by: Attribution, kind: str, summary: str, subject: str | None = None
    ) -> None:
        self.c.execute(
            t.audit_event.insert().values(
                at=_ts(by.at),
                actor=by.actor,
                instance_id=by.instance_id,
                kind=kind,
                summary=summary,
                subject=subject,
            )
        )

    def list_events(self, offset: int, limit: int, kind: str | None = None) -> list[AuditEvent]:
        e, i = t.audit_event, t.instance
        where = [] if kind is None else [e.c.kind == kind]
        rows = self.c.execute(
            select(e, i.c.name.label("instance_name"))
            .select_from(e.outerjoin(i, e.c.instance_id == i.c.id))
            .where(*where)
            .order_by(e.c.at.desc(), e.c.id.desc())
            .offset(offset)
            .limit(limit)
        )
        events: list[AuditEvent] = []
        for row in rows:
            m = row._asdict()  # pyright: ignore[reportPrivateUsage]
            events.append(
                AuditEvent(
                    id=int(m["id"]),
                    at=_dt(m["at"]),
                    actor=str(m["actor"]),
                    instance_id=str(m["instance_id"]),
                    instance_name=str(m["instance_name"] or m["instance_id"]),
                    kind=str(m["kind"]),
                    summary=str(m["summary"]),
                    subject=m["subject"],
                )
            )
        return events

    def count_events(self) -> int:
        return int(self.c.execute(select(func.count()).select_from(t.audit_event)).scalar_one())

    # ── settings ────────────────────────────────────────────────────────────
    def get_setting(self, key: str) -> str | None:
        value = self.c.execute(
            select(t.setting.c.value).where(t.setting.c.key == key)
        ).scalar_one_or_none()
        return None if value is None else str(value)

    def set_setting(self, key: str, value: str, by: Attribution) -> None:
        values = {
            "value": value,
            "updated_at": _ts(by.at),
            "updated_by": by.actor,
            "instance_id": by.instance_id,
        }
        done = self.c.execute(update(t.setting).where(t.setting.c.key == key).values(**values))
        if done.rowcount == 0:
            self.c.execute(t.setting.insert().values(key=key, **values))

    def delete_setting(self, key: str) -> None:
        self.c.execute(delete(t.setting).where(t.setting.c.key == key))

    # ── a user's own settings (SET-005) ─────────────────────────────────────
    def get_user_setting(self, user: str, key: str) -> str | None:
        value = self.c.execute(
            select(t.user_setting.c.value).where(
                t.user_setting.c.user_name == user, t.user_setting.c.key == key
            )
        ).scalar_one_or_none()
        return None if value is None else str(value)

    def set_user_setting(self, user: str, key: str, value: str, by: Attribution) -> None:
        mine = (t.user_setting.c.user_name == user, t.user_setting.c.key == key)
        values = {
            "value": value,
            "updated_at": _ts(by.at),
            "updated_by": by.actor,
            "instance_id": by.instance_id,
        }
        done = self.c.execute(update(t.user_setting).where(*mine).values(**values))
        if done.rowcount == 0:
            self.c.execute(t.user_setting.insert().values(user_name=user, key=key, **values))

    def delete_user_setting(self, user: str, key: str) -> None:
        self.c.execute(
            delete(t.user_setting).where(
                t.user_setting.c.user_name == user, t.user_setting.c.key == key
            )
        )

    # ── job runs ────────────────────────────────────────────────────────────
    def start_job_run(
        self, job: str, actor: str, instance_id: str, started_by: str | None, at: datetime
    ) -> int:
        result = self.c.execute(
            t.job_run.insert().values(
                job=job,
                actor=actor,
                instance_id=instance_id,
                started_by=started_by,
                started_at=_ts(at),
                status=JobStatus.RUNNING.value,
                message="",
            )
        )
        key = result.inserted_primary_key
        assert key is not None  # noqa: S101 - an INSERT always has one
        return int(key[0])

    def finish_job_run(self, run_id: int, status: JobStatus, message: str, at: datetime) -> None:
        self.c.execute(
            update(t.job_run)
            .where(t.job_run.c.id == run_id)
            .values(status=status.value, message=message, finished_at=_ts(at))
        )

    def abandon_running_runs(self, message: str, at: datetime) -> int:
        """Mark runs left ``running`` by a stopped process as failed."""
        result = self.c.execute(
            update(t.job_run)
            .where(t.job_run.c.status == JobStatus.RUNNING.value)
            .values(status=JobStatus.FAILED.value, message=message, finished_at=_ts(at))
        )
        return int(result.rowcount)

    def list_job_runs(self) -> list[JobRun]:
        rows = self.c.execute(select(t.job_run).order_by(t.job_run.c.started_at, t.job_run.c.id))
        return [_run(r) for r in rows]

    def job_histories(self) -> dict[str, JobHistory]:
        histories: dict[str, JobHistory] = {}
        for run in self.list_job_runs():
            if run.status is JobStatus.SKIPPED:
                continue  # it did nothing; the run it yielded to is recorded on its own
            h = histories.get(run.job, JobHistory(None, None))
            latest, success, running = h.latest, h.last_success, h.running
            if run.status is JobStatus.RUNNING:
                running = run
            else:
                latest = run
                if run.status is JobStatus.SUCCEEDED:
                    success = run
            start = (
                run.started_at if h.latest_start is None else max(h.latest_start, run.started_at)
            )
            histories[run.job] = JobHistory(latest, success, running, start)
        return histories

    # ── LLM gateway (CON, LLM, MSC; design D4) ──────────────────────────────
    def add_connection(
        self, fields: ConnectionFields, api_key: str | None, tied: str | None, by: Attribution
    ) -> int:
        result = self.c.execute(
            t.llm_connection.insert().values(
                **_connection_values(fields),
                api_key=api_key,
                tied_instance_id=tied,
                created_at=_ts(by.at),
                created_by=by.actor,
                instance_id=by.instance_id,
                updated_at=_ts(by.at),
                updated_by=by.actor,
                last_test_message="",
            )
        )
        key = result.inserted_primary_key
        assert key is not None  # noqa: S101 - an INSERT always has one
        return int(key[0])

    def update_connection(
        self, connection_id: int, fields: ConnectionFields, api_key: str | None, by: Attribution
    ) -> None:
        values: dict[str, Any] = {
            **_connection_values(fields),
            "updated_at": _ts(by.at),
            "updated_by": by.actor,
        }
        if api_key is not None:
            values["api_key"] = api_key
        self.c.execute(
            update(t.llm_connection).where(t.llm_connection.c.id == connection_id).values(**values)
        )

    def remove_connection(self, connection_id: int, at: datetime) -> None:
        self.c.execute(
            update(t.llm_connection)
            .where(t.llm_connection.c.id == connection_id)
            .values(removed_at=_ts(at))
        )

    def set_connection_enabled(self, connection_id: int, enabled: bool, by: Attribution) -> None:
        self.c.execute(
            update(t.llm_connection)
            .where(t.llm_connection.c.id == connection_id)
            .values(enabled=int(enabled), updated_at=_ts(by.at), updated_by=by.actor)
        )

    def get_connection(self, connection_id: int) -> LlmConnection | None:
        row = self.c.execute(
            select(t.llm_connection).where(t.llm_connection.c.id == connection_id)
        ).one_or_none()
        return None if row is None else _connection(row)

    def list_connections(self, include_removed: bool = False) -> list[LlmConnection]:
        query = select(t.llm_connection).order_by(t.llm_connection.c.name, t.llm_connection.c.id)
        if not include_removed:
            query = query.where(t.llm_connection.c.removed_at.is_(None))
        return [_connection(r) for r in self.c.execute(query)]

    def record_test(self, connection_id: int, at: datetime, ok: bool, message: str) -> None:
        self.c.execute(
            update(t.llm_connection)
            .where(t.llm_connection.c.id == connection_id)
            .values(last_test_at=_ts(at), last_test_ok=int(ok), last_test_message=message)
        )

    def get_policy(self, workload: str) -> StoredPolicy | None:
        row = self.c.execute(
            select(t.workload_policy).where(t.workload_policy.c.workload == workload)
        ).one_or_none()
        if row is None:
            return None
        m = row._asdict()  # pyright: ignore[reportPrivateUsage]
        return StoredPolicy(
            workload=str(m["workload"]),
            mode=m["mode"],
            cloud_start=m["cloud_start"],
            threshold_pm=m["threshold_pm"],
            without_local_redaction=m["without_local_redaction"],
            budget_micro=m["budget_micro"],
            judge_rate_pm=m["judge_rate_pm"],
            updated_at=_dt(m["updated_at"]),
            updated_by=str(m["updated_by"]),
            profile=m["profile"],
            thinking=m["thinking"],
        )

    def set_policy(self, policy: StoredPolicy, instance_id: str) -> None:
        values = {
            "mode": policy.mode,
            "cloud_start": policy.cloud_start,
            "threshold_pm": policy.threshold_pm,
            "without_local_redaction": policy.without_local_redaction,
            "budget_micro": policy.budget_micro,
            "judge_rate_pm": policy.judge_rate_pm,
            "profile": policy.profile,
            "thinking": policy.thinking,
            "updated_at": _ts(policy.updated_at),
            "updated_by": policy.updated_by,
            "instance_id": instance_id,
        }
        done = self.c.execute(
            update(t.workload_policy)
            .where(t.workload_policy.c.workload == policy.workload)
            .values(**values)
        )
        if done.rowcount == 0:
            self.c.execute(t.workload_policy.insert().values(workload=policy.workload, **values))

    def add_attempts(self, attempts: list[Attempt]) -> None:
        for a in attempts:
            self.c.execute(
                t.llm_attempt.insert().values(
                    call_id=a.call_id,
                    number=a.number,
                    workload=a.workload,
                    billed_workload=a.billed_workload,
                    connection_id=a.connection_id,
                    connection_name=a.connection_name,
                    host=a.host,
                    model=a.model,
                    model_class=a.model_class.value,
                    outcome=a.outcome,
                    schema_valid=int(a.schema_valid),
                    confidence_pm=a.confidence_pm,
                    latency_ms=a.latency_ms,
                    tokens_in=a.tokens_in,
                    tokens_out=a.tokens_out,
                    cost_micro=a.cost_micro,
                    escalated=int(a.escalated),
                    egress=int(a.egress),
                    fields=",".join(a.fields),
                    body_sha256=a.body_sha256,
                    entities_redacted=None
                    if a.entities_redacted is None
                    else int(a.entities_redacted),
                    masked=a.masked,
                    actor=a.actor,
                    instance_id=a.instance_id,
                    at=_ts(a.at),
                )
            )

    def _attempt_query(
        self, egress_only: bool, workload: str | None, connection_id: int | None
    ) -> Any:
        query = select(t.llm_attempt)
        if egress_only:
            query = query.where(t.llm_attempt.c.egress == 1)
        if workload:
            query = query.where(t.llm_attempt.c.workload == workload)
        if connection_id is not None:
            query = query.where(t.llm_attempt.c.connection_id == connection_id)
        return query

    def list_attempts(
        self,
        since: datetime | None = None,
        egress_only: bool = False,
        workload: str | None = None,
        connection_id: int | None = None,
        offset: int = 0,
        limit: int | None = None,
    ) -> list[Attempt]:
        query = self._attempt_query(egress_only, workload, connection_id)
        if since is not None:
            query = query.where(t.llm_attempt.c.at >= _ts(since))
        query = query.order_by(t.llm_attempt.c.at.desc(), t.llm_attempt.c.id.desc())
        query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
        return [_attempt(r) for r in self.c.execute(query)]

    def attempts_for(self, call_ids: list[str]) -> list[Attempt]:
        """The attempts of these calls, in order (ACT-004)."""
        if not call_ids:
            return []
        query = self._attempt_query(False, None, None).where(t.llm_attempt.c.call_id.in_(call_ids))
        query = query.order_by(t.llm_attempt.c.at, t.llm_attempt.c.id)
        return [_attempt(r) for r in self.c.execute(query)]

    def count_egress(self, workload: str | None = None, connection_id: int | None = None) -> int:
        query = self._attempt_query(True, workload, connection_id).subquery()
        return int(self.c.execute(select(func.count()).select_from(query)).scalar_one())

    def cost_since(self, billed_workload: str, since: datetime) -> int:
        total = self.c.execute(
            select(func.coalesce(func.sum(t.llm_attempt.c.cost_micro), 0)).where(
                t.llm_attempt.c.billed_workload == billed_workload,
                t.llm_attempt.c.at >= _ts(since),
            )
        ).scalar_one()
        return int(total)

    def add_wait(
        self, call_id: str, workload: str, reason: str, actor: str, instance_id: str, at: datetime
    ) -> None:
        self.c.execute(
            t.llm_wait.insert().values(
                call_id=call_id,
                workload=workload,
                reason=reason,
                actor=actor,
                instance_id=instance_id,
                at=_ts(at),
            )
        )

    def waits_since(self, since: datetime) -> dict[str, WaitSummary]:
        rows = self.c.execute(
            select(t.llm_wait.c.workload, t.llm_wait.c.reason)
            .where(t.llm_wait.c.at >= _ts(since))
            .order_by(t.llm_wait.c.at, t.llm_wait.c.id)
        )
        found: dict[str, WaitSummary] = {}
        for workload, reason in rows:
            previous = found.get(workload)
            found[workload] = WaitSummary((previous.count if previous else 0) + 1, str(reason))
        return found

    def add_eval_result(self, result: EvalResult, job_run_id: int | None) -> None:
        self.c.execute(
            t.llm_eval_result.insert().values(
                connection_id=result.connection_id,
                workload=result.workload,
                cases=result.cases,
                accuracy_pm=result.accuracy_pm,
                schema_valid_pm=result.schema_valid_pm,
                median_latency_ms=result.median_latency_ms,
                job_run_id=job_run_id,
                at=_ts(result.at),
                accuracy_by_language=(
                    json.dumps(dict(result.accuracy_by_language), sort_keys=True)
                    if result.accuracy_by_language
                    else None
                ),
            )
        )

    def latest_eval_results(self) -> dict[tuple[int, str], EvalResult]:
        rows = self.c.execute(
            select(t.llm_eval_result).order_by(t.llm_eval_result.c.at, t.llm_eval_result.c.id)
        )
        found: dict[tuple[int, str], EvalResult] = {}
        for row in rows:
            m = row._asdict()  # pyright: ignore[reportPrivateUsage]
            result = EvalResult(
                connection_id=int(m["connection_id"]),
                workload=str(m["workload"]),
                cases=int(m["cases"]),
                accuracy_pm=int(m["accuracy_pm"]),
                schema_valid_pm=int(m["schema_valid_pm"]),
                median_latency_ms=int(m["median_latency_ms"]),
                at=_dt(m["at"]),
                accuracy_by_language=tuple(
                    sorted(
                        (str(k), int(v))
                        for k, v in json.loads(m["accuracy_by_language"] or "{}").items()
                    )
                ),
            )
            found[(result.connection_id, result.workload)] = result
        return found

    def add_judgement(self, judgement: Judgement) -> None:
        self.c.execute(
            t.llm_judgement.insert().values(
                call_id=judgement.call_id,
                connection_id=judgement.connection_id,
                workload=judgement.workload,
                rating_pm=judgement.rating_pm,
                skip_reason=judgement.skip_reason,
                at=_ts(judgement.at),
            )
        )

    def list_judgements(self, since: datetime) -> list[Judgement]:
        rows = self.c.execute(
            select(t.llm_judgement)
            .where(t.llm_judgement.c.at >= _ts(since))
            .order_by(t.llm_judgement.c.at, t.llm_judgement.c.id)
        )
        found: list[Judgement] = []
        for row in rows:
            m = row._asdict()  # pyright: ignore[reportPrivateUsage]
            found.append(
                Judgement(
                    call_id=str(m["call_id"]),
                    connection_id=int(m["connection_id"]),
                    workload=str(m["workload"]),
                    rating_pm=m["rating_pm"],
                    skip_reason=m["skip_reason"],
                    at=_dt(m["at"]),
                )
            )
        return found


def _connection_values(fields: ConnectionFields) -> dict[str, Any]:
    return {
        "name": fields.name,
        "kind": fields.kind,
        "base_url": fields.base_url,
        "host": fields.host,
        "model": fields.model,
        "model_class": fields.model_class.value,
        "price_in_micro": fields.price_in_micro,
        "price_out_micro": fields.price_out_micro,
        "embedding": int(fields.embedding),
    }


def _optional_dt(value: str | None) -> datetime | None:
    return None if value is None else _dt(value)


def _connection(row: Row[Any]) -> LlmConnection:
    m = row._asdict()  # pyright: ignore[reportPrivateUsage]
    ok = m["last_test_ok"]
    return LlmConnection(
        id=int(m["id"]),
        name=str(m["name"]),
        kind=str(m["kind"]),
        base_url=str(m["base_url"]),
        host=str(m["host"]),
        model=str(m["model"]),
        model_class=ModelClass(m["model_class"]),
        api_key=m["api_key"],
        price_in_micro=m["price_in_micro"],
        price_out_micro=m["price_out_micro"],
        tied_instance_id=m["tied_instance_id"],
        created_at=_dt(m["created_at"]),
        created_by=str(m["created_by"]),
        last_test_at=_optional_dt(m["last_test_at"]),
        last_test_ok=None if ok is None else bool(ok),
        last_test_message=str(m["last_test_message"]),
        removed_at=_optional_dt(m["removed_at"]),
        enabled=bool(m["enabled"]),
        embedding=bool(m["embedding"]),
    )


def _attempt(row: Row[Any]) -> Attempt:
    m = row._asdict()  # pyright: ignore[reportPrivateUsage]
    redacted = m["entities_redacted"]
    fields = str(m["fields"])
    return Attempt(
        call_id=str(m["call_id"]),
        number=int(m["number"]),
        workload=str(m["workload"]),
        billed_workload=str(m["billed_workload"]),
        connection_id=int(m["connection_id"]),
        connection_name=str(m["connection_name"]),
        host=str(m["host"]),
        model=str(m["model"]),
        model_class=ModelClass(m["model_class"]),
        outcome=str(m["outcome"]),
        schema_valid=bool(m["schema_valid"]),
        confidence_pm=m["confidence_pm"],
        latency_ms=int(m["latency_ms"]),
        tokens_in=int(m["tokens_in"]),
        tokens_out=int(m["tokens_out"]),
        cost_micro=int(m["cost_micro"]),
        escalated=bool(m["escalated"]),
        egress=bool(m["egress"]),
        fields=tuple(fields.split(",")) if fields else (),
        body_sha256=str(m["body_sha256"]),
        entities_redacted=None if redacted is None else bool(redacted),
        actor=str(m["actor"]),
        instance_id=str(m["instance_id"]),
        at=_dt(m["at"]),
        masked=int(m["masked"]),
    )
