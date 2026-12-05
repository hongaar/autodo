"""The briefing: the page a user lands on (BRF, assistant-core design D8).

What the assistant did since the user's last visit, what is behind or unreachable, upcoming
deadlines, and what waits for the user. Every entry carries its scope (constitution P11).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

from autodo.assistant import RAISE_TOOL, ActionView
from autodo.core.assistant.tools import Level
from autodo.core.jobs import JobStatus
from autodo.core.todos.deadlines import Deadline
from autodo.core.todos.rules import overdue
from autodo.ports.assistant import ASSISTANT, Question, State
from autodo.ports.llm import Connection
from autodo.ports.mail import MailConnectionRecord
from autodo.ports.store import AuditEvent
from autodo.ports.todos import Todo
from autodo.subjects import SubjectRow

if TYPE_CHECKING:
    from autodo.instance import Instance

WAIT_WINDOW = timedelta(days=7)
EVENTS = 1000


@dataclass(frozen=True, slots=True)
class ScopeActions:
    scope: str
    undoable: list[ActionView]
    """``act_with_undo`` actions, each with Undo (BRF-002)."""
    others: int
    """Other applied actions, counted and linked to the action log."""


@dataclass(frozen=True, slots=True)
class Waits:
    workload: str
    count: int
    reason: str


@dataclass(frozen=True, slots=True)
class DeadlineRow:
    deadline: Deadline
    scope: str


@dataclass(frozen=True, slots=True)
class TodoRow:
    """An open todo whose lead time has started (BRF-004, TDO-006)."""

    todo: Todo
    scope: str
    overdue: bool


@dataclass(frozen=True, slots=True)
class Briefing:
    previous: datetime | None
    since: list[ScopeActions]
    autonomy: list[AuditEvent]
    unreachable: list[Connection]
    waiting: list[Waits]
    failed_jobs: list[tuple[str, str]]
    deadlines: list[DeadlineRow]
    proposals: list[tuple[str, int]]
    raises: list[ActionView]
    questions: list[tuple[Question, str]]
    subjects: list[SubjectRow]
    unreachable_mail: list[MailConnectionRecord] = field(default_factory=list[MailConnectionRecord])
    todos: list[TodoRow] = field(default_factory=list[TodoRow])

    @property
    def upcoming(self) -> list[DeadlineRow | TodoRow]:
        """Deadlines and due todos together, by date (BRF-004)."""
        rows: list[DeadlineRow | TodoRow] = [*self.deadlines, *self.todos]
        return sorted(rows, key=_due)

    @property
    def nothing_since(self) -> bool:
        return not self.since and not self.autonomy

    @property
    def nothing_behind(self) -> bool:
        return not (self.unreachable or self.unreachable_mail or self.waiting or self.failed_jobs)

    @property
    def nothing_waiting(self) -> bool:
        return not (self.proposals or self.raises or self.questions or self.subjects)


def _due(row: DeadlineRow | TodoRow) -> date:
    if isinstance(row, DeadlineRow):
        return row.deadline.due
    return row.todo.due or date.max


class BriefingService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    def _deadlines(self, names: dict[int, str]) -> list[DeadlineRow]:
        """Deadlines that came up; one with an open todo is listed as that todo (BRF-004.c)."""
        with_todo = self.instance.deadlines.open_todos()
        return [
            DeadlineRow(d, names.get(d.scope_id, "?"))
            for d in self.instance.deadlines.deadlines()
            if d.up and d.fact_id not in with_todo
        ]

    def visit(self, user: str) -> Briefing:
        """Build the briefing of ``user`` and record the visit (BRF-001, BRF-002)."""
        instance = self.instance
        now = instance.clock()
        with instance.store.session() as session:
            previous = session.visit_briefing(user, now)
        return self.build(previous)

    def build(self, previous: datetime | None) -> Briefing:
        instance = self.instance
        assistant = instance.assistant
        names = {s.id: s.name for s in instance.scopes.scopes()}
        now = instance.clock()
        with instance.store.session() as session:
            applied = session.actions(
                states=[State.APPLIED], actor=ASSISTANT, since=previous, limit=1000
            )
            proposed = session.actions(states=[State.PROPOSED], limit=1000)
            events = session.list_events(0, EVENTS)
            connections = session.list_connections()
            attempts = session.list_attempts(since=now - WAIT_WINDOW)
            waits = session.waits_since(now - WAIT_WINDOW)
            histories = session.job_histories()
        since: dict[str, ScopeActions] = {}
        for view in assistant.views(
            [a for a in applied if previous is None or a.created_at > previous]
        ):
            group = since.setdefault(view.scope, ScopeActions(view.scope, [], 0))
            if view.action.level == Level.ACT_WITH_UNDO.value and view.undoable:
                group.undoable.append(view)
            else:
                since[view.scope] = ScopeActions(group.scope, group.undoable, group.others + 1)
        autonomy = [
            e
            for e in events
            if e.kind == "autonomy"
            and e.actor == ASSISTANT
            and (previous is None or e.at > previous)
        ]
        latest: dict[int, str] = {}
        for attempt in sorted(attempts, key=lambda a: a.at):
            latest[attempt.connection_id] = attempt.outcome
        here = [c for c in connections if instance.llm.here(c)]
        unreachable = [
            c for c in here if c.last_test_ok is False or latest.get(c.id) == "unreachable"
        ]
        failed = [
            (job, h.latest.message)
            for job, h in sorted(histories.items())
            if h.latest is not None and h.latest.status is JobStatus.FAILED
        ]
        counts: dict[str, int] = {}
        for a in proposed:
            if a.tool != RAISE_TOOL:
                counts[names.get(a.scope_id, "?")] = counts.get(names.get(a.scope_id, "?"), 0) + 1
        raises = assistant.views([a for a in proposed if a.tool == RAISE_TOOL])
        questions = [(q, names.get(q.scope_id, "?")) for q in instance.chat.questions()]
        subjects = [r for r in instance.subjects.subject_rows() if r.recent]
        return Briefing(
            previous,
            sorted(since.values(), key=lambda g: g.scope),
            autonomy,
            unreachable,
            [Waits(w, s.count, s.last_reason) for w, s in sorted(waits.items()) if s.count],
            failed,
            self._deadlines(names),
            sorted(counts.items()),
            raises,
            questions,
            subjects,
            unreachable_mail=instance.mail.unreachable(),
            todos=[
                TodoRow(todo, names.get(todo.scope_id, "?"), overdue(todo, now.date()))
                for todo in instance.todos.due_soon()
            ],
        )
