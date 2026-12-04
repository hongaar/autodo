"""Todos on an instance: the ``todos`` module, its tool and pages (tasks/todos).

A todo is an item of kind ``todo``. Users add and change them on the todos pages; the assistant
creates them through ``todo.create`` under the scope's autonomy (TDO-003). When a user dismisses
or edits a todo that a workload proposed, that is a correction: an episode, model feedback and,
for an edit, a personal eval case (TDO-005). Other modules hear when a todo is closed or
reopened, without this module knowing them (mail-followups design 4).
"""

from __future__ import annotations

from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.assistant.links import CONFIRMED, LinkRejected, LinkType
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.scopes.modules import Module
from autodo.core.todos import rules
from autodo.core.todos.rules import (
    CREATE,
    FOLLOWS_UP,
    TODO_KIND,
    TodoRejected,
    check_notes,
    check_title,
    parse_due,
)
from autodo.ports.scopes import Item, Outcome
from autodo.ports.todos import Todo, TodoState

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.store import Attribution

DESCRIPTION = "Todos: what needs doing, with a due date, from mail or added by hand."
USER = "user"
Listener = Callable[[int, bool], None]
"""``listener(todo_id, closed)`` after a todo is closed (``True``) or reopened (``False``)."""


class ActionRefused(Exception):
    """A todo change a user may not make. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class Followed:
    """An item a todo follows up, as its page shows it inline (TDO-004)."""

    item: Item
    scope: str
    sender: str | None = None
    sent: str | None = None


@dataclass(frozen=True, slots=True)
class TodoView:
    todo: Todo
    scope: str
    followed: list[Followed]
    overdue: bool


@dataclass(frozen=True, slots=True)
class TodoList:
    open: list[tuple[Todo, str, bool]]
    """Open todos in due order, with their scope and whether they are overdue (TDO-002.a)."""
    closed: list[tuple[Todo, str]]
    """Done and dismissed todos, newest first."""


class TodoService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.listeners: list[Listener] = []

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _at(self, actor: str) -> Attribution:
        return self.instance.attribution(actor)

    def listen(self, listener: Listener) -> None:
        self.listeners.append(listener)

    def _tell(self, item_id: int, closed: bool) -> None:
        for listener in self.listeners:
            listener(item_id, closed)

    def today(self) -> date:
        return self.instance.clock().date()

    # ── reading (TDO-002, TDO-004, BRF-004) ─────────────────────────────────
    def todo(self, item_id: int) -> Todo:
        with self._session() as session:
            found = session.get_todo(item_id)
        if found is None:
            raise ActionRefused("there is no such todo")
        return found

    def todos(self, scope_ids: list[int] | None = None) -> list[Todo]:
        with self._session() as session:
            return session.todos(scope_ids)

    def listing(self, scope_ids: list[int] | None = None) -> TodoList:
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        today = self.today()
        found = self.todos(scope_ids)
        open_ = [
            (t, names.get(t.scope_id, "?"), rules.overdue(t, today))
            for t in rules.open_order(found)
        ]
        closed = sorted(
            (t for t in found if t.closed),
            key=lambda t: (t.closed_at or t.created_at, t.item_id),
            reverse=True,
        )
        return TodoList(open_, [(t, names.get(t.scope_id, "?")) for t in closed])

    def due_soon(self) -> list[Todo]:
        return rules.due_soon(self.todos(), self.today())

    def view(self, item_id: int) -> TodoView:
        found = self.todo(item_id)
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        followed: list[Followed] = []
        with self._session() as session:
            for link in session.links_of(item_id):
                if link.type != FOLLOWS_UP or link.from_item != item_id:
                    continue
                other = session.get_item(link.to_item)
                if other is None or other.deleted_at is not None:
                    continue
                mail = session.get_mail(other.id) if other.kind == "mail" else None
                if mail is not None:
                    when = mail.sent_at or mail.internal_date
                    followed.append(
                        Followed(
                            other,
                            names.get(other.scope_id, "?"),
                            mail.sender,
                            when.date().isoformat() if when else None,
                        )
                    )
                else:
                    followed.append(Followed(other, names.get(other.scope_id, "?")))
        return TodoView(
            found, names.get(found.scope_id, "?"), followed, rules.overdue(found, self.today())
        )

    def following(self, item_id: int) -> list[Todo]:
        """The live todos that follow up ``item_id`` (MTR-012)."""
        with self._session() as session:
            ids = [
                link.from_item
                for link in session.links_of(item_id)
                if link.type == FOLLOWS_UP and link.to_item == item_id
            ]
            found = [session.get_todo(i) for i in ids]
        return [t for t in found if t is not None]

    def followed_items(self, todo_id: int) -> list[int]:
        with self._session() as session:
            return [
                link.to_item
                for link in session.links_of(todo_id)
                if link.type == FOLLOWS_UP and link.from_item == todo_id
            ]

    # ── users' changes (TDO-001, TDO-002, TDO-005) ──────────────────────────
    def add(self, by: str, scope_id: int, title: str, due: str = "", notes: str = "") -> int:
        try:
            clean = check_title(title)
            when = parse_due(due)
            text = check_notes(notes)
        except TodoRejected as exc:
            raise ActionRefused(str(exc)) from None
        self.instance.scopes.scope(scope_id)
        at = self._at(f"user:{by}")
        with self._session() as session:
            item_id = session.add_item(scope_id, TODO_KIND, clean, USER, at.actor, at)
            session.add_todo(item_id, clean, text, when, USER, None, at)
            session.add_event(at, "todo", f"{by} added the todo “{clean}”", str(item_id))
        return item_id

    def edit(self, by: str, item_id: int, title: str, due: str = "", notes: str = "") -> None:
        found = self.todo(item_id)
        try:
            clean = check_title(title)
            when = parse_due(due)
            text = check_notes(notes)
        except TodoRejected as exc:
            raise ActionRefused(str(exc)) from None
        if (clean, when, text) == (found.title, found.due, found.notes):
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.edit_todo(item_id, clean, text, when, at)
            session.add_event(
                at,
                "todo",
                f"{by} changed the todo “{found.title}”: title “{clean}”, due "
                f"{when.isoformat() if when else 'none'}",
                str(item_id),
            )
            if (clean, when) != (found.title, found.due):
                self._corrected(session, found, by, at, Outcome.CORRECTED, (clean, when))

    def set_state(self, by: str, item_id: int, state: TodoState) -> None:
        found = self.todo(item_id)
        if found.state is state:
            return
        at = self._at(f"user:{by}")
        words = {TodoState.DONE: "marked done", TodoState.OPEN: "reopened"}
        with self._session() as session:
            session.set_todo_state(item_id, state, at)
            word = words.get(state, "dismissed")
            session.add_event(at, "todo", f"{by} {word} the todo “{found.title}”", str(item_id))
            if state is TodoState.DISMISSED:
                self._corrected(session, found, by, at, Outcome.REJECTED, None)
        self._tell(item_id, state is not TodoState.OPEN)

    def _corrected(
        self,
        session: SqliteSession,
        found: Todo,
        by: str,
        at: Attribution,
        outcome: Outcome,
        edited: tuple[str, date | None] | None,
    ) -> None:
        """A user's change to a workload's todo teaches the assistant (TDO-005)."""
        if found.source == USER:
            return
        what = f"todo “{found.title}”"
        why = "dismissed by the user" if outcome is Outcome.REJECTED else "edited by the user"
        session.add_episode(found.scope_id, found.item_id, what, why, outcome, at)
        if found.call_id is None:
            return
        session.set_feedback(found.call_id, by, "disagree", at.at)
        if edited is None:
            return
        same = [
            t
            for t in session.todos()
            if t.call_id == found.call_id and t.state is not TodoState.DISMISSED
        ]
        todos = [
            {
                "title": edited[0] if t.item_id == found.item_id else t.title,
                "due": (
                    (edited[1].isoformat() if edited[1] else "")
                    if t.item_id == found.item_id
                    else (t.due.isoformat() if t.due else "")
                ),
            }
            for t in same
        ]
        self.instance.llm.keep_case(session, found.call_id, {"todos": todos}, at.at)

    # ── the module and its tool (TDO-003) ───────────────────────────────────
    def module(self) -> Module:
        return Module(
            "todos",
            DESCRIPTION,
            tools=(self._tool(),),
            link_types=(
                LinkType(FOLLOWS_UP, "The todo follows up the other item.", (TODO_KIND,), None),
            ),
        )

    def _create(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        inputs = call.inputs
        try:
            title = check_title(str(inputs["title"]))
            due = parse_due(str(inputs.get("due") or ""))
            notes = check_notes(str(inputs.get("notes") or ""))
        except TodoRejected as exc:
            raise ActionRefused(str(exc)) from None
        source = str(inputs.get("source") or USER)
        call_id = inputs.get("call_id")
        item_id = session.add_item(call.scope_id, TODO_KIND, title, source, call.actor, call.at)
        session.add_todo(
            item_id, title, notes, due, source, str(call_id) if call_id else None, call.at
        )
        target = inputs.get("follows_up")
        if isinstance(target, int):
            other = session.get_item(target)
            if other is None or other.deleted_at is not None:
                raise ActionRefused("there is no such item to follow up")
            try:
                self.instance.assistant.link_types.check(
                    FOLLOWS_UP, TODO_KIND, other.kind, item_id == target
                )
            except LinkRejected as exc:
                raise ActionRefused(str(exc)) from None
            session.add_link(item_id, target, FOLLOWS_UP, 1000, CONFIRMED, call.at)
        return {"item_id": item_id, "todo_id": item_id}

    def _remove(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        item_id = int(result["todo_id"])
        for link in session.links_of(item_id):
            session.remove_link(link.id)
        session.delete_item(item_id, call.at.at)

    @staticmethod
    def _describe(call: Call) -> str:
        due = call.inputs.get("due")
        return f"Add the todo “{call.inputs.get('title', '')}”" + (f", due {due}" if due else "")

    def _tool(self) -> Tool:
        return Tool(
            CREATE,
            "Adds a todo, optionally with a due date and the item it follows up.",
            {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "minLength": 1, "maxLength": rules.TITLE_MAX},
                    "due": {"type": "string"},
                    "notes": {"type": "string"},
                    "follows_up": {"type": "integer"},
                    "source": {"type": "string"},
                    "call_id": {"type": "string"},
                },
                "required": ["title"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._create,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._remove,
            describe=self._describe,
        )
