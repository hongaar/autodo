"""Deadlines on an instance: the deadlines page, deadline todos and settling them (tasks/deadlines).

Deadlines are derived from the current keyed facts (TSK-001, design D2). When one comes up, the
assistant asks for ``todo.create`` through the executor, once per fact (TSK-003). When a new value
replaces a fact with an open deadline todo, the assistant marks that todo done with ``todo.done``
(TSK-005). Both go through the executor, so they follow the scope's autonomy and can be undone.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING

from autodo.core import reasons as rs
from autodo.core.todos.deadlines import Deadline, KeyedValue, derive
from autodo.core.todos.rules import CREATE, DONE, FOLLOWS_UP
from autodo.core.todos.words import FROM_DEADLINE
from autodo.ports.scopes import SUBJECT_ANCHOR, Fact
from autodo.ports.todos import Todo, TodoState

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

SOURCE = FROM_DEADLINE
"""The source of a deadline todo (TDO-001)."""
JOB = "deadlines"
REQUESTED = ("applied", "proposed")


@dataclass(frozen=True, slots=True)
class DeadlineRow:
    deadline: Deadline
    scope: str
    todo: Todo | None
    """The open todo that follows up the deadline's fact, if any."""


def source_item(fact: Fact) -> int | None:
    """The item a fact came from, when its source names one (``document:12``)."""
    _, _, number = fact.source.rpartition(":")
    return int(number) if number.isdigit() else None


class DeadlineService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def today(self) -> date:
        return self.instance.clock().date()

    # ── reading (TSK-001) ───────────────────────────────────────────────────
    def _values(self, session: SqliteSession) -> list[KeyedValue]:
        facts = session.keyed_facts()
        subjects = {s.item_id: s for s in session.subjects()}
        scopes = {s.id: s.name for s in self.instance.scopes.scopes()}
        found: list[KeyedValue] = []
        for f in facts:
            source = source_item(f)
            if f.anchor_kind == SUBJECT_ANCHOR:
                if f.anchor_id not in subjects:
                    continue
                anchor, subject_id = subjects[f.anchor_id].name, f.anchor_id
            else:
                item = session.get_item(source) if source is not None else None
                live = item is not None and item.deleted_at is None
                anchor = item.title if live and item and item.title else scopes.get(f.scope_id, "?")
                subject_id = None
            found.append(
                KeyedValue(
                    f.item_id,
                    subject_id,
                    anchor,
                    f.scope_id,
                    f.fact_key or "",
                    f.value or "",
                    f.sensitive,
                    source,
                )
            )
        return found

    def deadlines(self, scope_ids: list[int] | None = None) -> list[Deadline]:
        with self._session() as session:
            values = self._values(session)
        keys = self.instance.assistant.keys.keys
        found = derive(values, keys, self.today(), self.instance.language())
        if scope_ids is None:
            return found
        return [d for d in found if d.scope_id in scope_ids]

    def open_todos(self) -> dict[int, Todo]:
        """The open todo that follows up each fact, by fact (TSK-003, CAL-003)."""
        found: dict[int, Todo] = {}
        with self._session() as session:
            todos = {t.item_id: t for t in session.todos() if t.state is TodoState.OPEN}
            for fact_id in self._facts_with_todos(session, todos):
                for link in session.links_of(fact_id):
                    todo = todos.get(link.from_item)
                    if link.type == FOLLOWS_UP and link.to_item == fact_id and todo is not None:
                        found.setdefault(fact_id, todo)
        return found

    @staticmethod
    def _facts_with_todos(session: SqliteSession, todos: dict[int, Todo]) -> set[int]:
        facts: set[int] = set()
        for todo_id in todos:
            for link in session.links_of(todo_id):
                if link.type == FOLLOWS_UP and link.from_item == todo_id:
                    other = session.get_item(link.to_item)
                    if other is not None and other.kind == "fact":
                        facts.add(other.id)
        return facts

    def rows(self, scope_ids: list[int] | None = None) -> list[DeadlineRow]:
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        todos = self.open_todos()
        return [
            DeadlineRow(d, names.get(d.scope_id, "?"), todos.get(d.fact_id))
            for d in self.deadlines(scope_ids)
        ]

    # ── deadline todos (TSK-003, TSK-005) ───────────────────────────────────
    def check(self) -> str:
        """Settle replaced deadlines, then give each one that came up its todo, once."""
        settled = self._settle()
        with self._session() as session:
            asked = session.deadline_todos()
        made = 0
        for d in self.deadlines():
            if not d.up or d.fact_id in asked:
                continue
            follows = [d.fact_id] + ([d.source_item] if d.source_item is not None else [])
            done = self.instance.assistant.request(
                CREATE,
                d.scope_id,
                {
                    "title": d.title,
                    "due": d.due.isoformat(),
                    "lead_days": d.lead_days,
                    "follows_up": follows,
                    "source": SOURCE,
                },
                rs.reason("deadline.due", self.instance.language(), date=d.due, title=d.title),
                context_items=(d.fact_id,),
            )
            if done.state not in REQUESTED:
                continue
            todo = done.result.get("todo_id") if done.result else None
            with self._session() as session:
                session.add_deadline_todo(
                    d.fact_id,
                    int(todo) if isinstance(todo, int) else None,
                    done.action_id,
                    self.instance.clock(),
                )
            made += 1
        return f"{made} deadline todos, {settled} settled"

    def _settle(self) -> int:
        """A fact replaced by a new value settles its open deadline todo (TSK-005)."""
        settled = 0
        with self._session() as session:
            asked = session.deadline_todos()
            once = session.settled_deadlines()
            work: list[tuple[int, Fact, Todo]] = []
            for fact_id, todo_id in asked.items():
                if fact_id in once:
                    continue
                fact = session.get_fact(fact_id)
                todo = session.get_todo(todo_id) if todo_id is not None else None
                if fact is None or fact.replaced_by is None or todo is None:
                    continue
                if todo.state is TodoState.OPEN:
                    work.append((fact.replaced_by, fact, todo))
        for new_id, fact, todo in work:
            with self._session() as session:
                new = session.get_fact(new_id)
            language = self.instance.language()
            if new is None or new.sensitive:
                why = rs.reason("deadline.secret", language, title=todo.title)
            else:
                why = rs.reason(
                    "deadline.changed",
                    language,
                    title=todo.title,
                    value=rs.day(new.value, language),
                )
            done = self.instance.assistant.request(
                DONE,
                todo.scope_id,
                {"todo_id": todo.item_id},
                why,
                context_items=(fact.item_id, new_id),
            )
            if done.state in REQUESTED and done.action_id is not None:
                with self._session() as session:
                    session.settle_deadline(fact.item_id, done.action_id)
                settled += 1
        return settled
