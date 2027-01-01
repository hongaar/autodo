"""Todos on an instance: the ``todos`` module, its tool and pages (tasks/todos).

A todo is an item of kind ``todo``. Users add and change them on the todos pages; the assistant
creates them through ``todo.create`` under the scope's autonomy (TDO-003). When a user dismisses
or edits a todo that a workload proposed, that is a correction: an episode and,
for an edit, a personal eval case (TDO-005). Other modules hear when a todo is closed or
reopened, without this module knowing them (mail-followups design 4).
"""

from __future__ import annotations

from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager, suppress
from dataclasses import dataclass, replace
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from autodo.core.assistant.links import CONFIRMED, LinkRejected, LinkType
from autodo.core.assistant.today import Until, back_at
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Place, Tool
from autodo.core.events.rules import EVENT_KIND
from autodo.core.mail.offers import vouched
from autodo.core.scopes.modules import Module
from autodo.core.todos import rules
from autodo.core.todos import words as wd
from autodo.core.todos.rules import (
    CREATE,
    DISMISS_REASONS,
    DONE,
    FOLLOWS_UP,
    NO_FAULT,
    TODO_KIND,
    TodoRejected,
    check_details,
    check_every,
    check_lead,
    check_notes,
    check_repeat,
    check_title,
    nth_due,
    parse_due,
)
from autodo.core.todos.titles import without_due
from autodo.ports.scopes import Item, Outcome
from autodo.ports.todos import (
    DEFAULT_LEAD_DAYS,
    CardDetails,
    Repeat,
    RepeatUnit,
    StepAction,
    Todo,
    TodoState,
)

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.store import Attribution

LATER = "later"
"""The press that puts a card off (TDO-010, BRF-011)."""


def card_id(item_id: int) -> str:
    """The name of a todo's card on Today (design D3)."""
    return f"todo:{item_id}"


DESCRIPTION = "Todos: what needs doing, with a due date, from mail or added by hand."
USER = "user"
SUBSCRIPTION = "subscription"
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
    doc_type: str | None = None
    anchor: str | None = None
    """For a fact: its subject's or scope's name."""
    anchor_id: int | None = None
    """For a fact about a subject: the subject."""
    label: str | None = None
    """For a fact: its key's label, or the key."""
    value: str | None = None
    """For a fact with a date: the date; never the value of a sensitive fact."""


@dataclass(frozen=True, slots=True)
class TodoInput:
    """What a user enters for a todo, checked (TDO-001, TDO-006, TDO-007)."""

    title: str
    due: date | None
    notes: str | None
    lead_days: int
    unit: RepeatUnit | None
    every: int


def check_input(
    title: str,
    due: str,
    notes: str,
    lead: str | int | None,
    unit: str | None,
    every: str | int | None,
) -> TodoInput:
    try:
        clean = check_title(title)
        when = parse_due(due)
        text = check_notes(notes)
        days = check_lead(lead, when)
        repeat = check_repeat(unit, every, when)
        times = check_every(every) if repeat is not None else 1
    except TodoRejected as exc:
        raise ActionRefused(str(exc)) from None
    return TodoInput(clean, when, text, days, repeat, times)


@dataclass(frozen=True, slots=True)
class TodoView:
    todo: Todo
    scope: str
    followed: list[Followed]
    overdue: bool
    comes_up: date | None = None


@dataclass(frozen=True, slots=True)
class Choice:
    """What a todo asks its user to choose (TDO-016)."""

    kind: str
    name: str
    """What it is about: the subscription's or the contract's name."""
    look: str
    """Which words the link to that has: ``payments``, ``subscription`` or ``contract``."""
    item: tuple[str, int] | None
    """The kind and id of the item it is about."""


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

    # ── reading (TDO-002, TDO-004) ──────────────────────────────────────────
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
                followed.append(self._followed(session, other, names))
        return TodoView(
            found,
            names.get(found.scope_id, "?"),
            followed,
            rules.overdue(found, self.today()),
            rules.comes_up(found),
        )

    def _followed(self, session: SqliteSession, other: Item, names: Mapping[int, str]) -> Followed:
        """How a followed item is shown inline: mail, document or fact (TDO-004)."""
        scope = names.get(other.scope_id, "?")
        if other.kind == "mail":
            mail = session.get_mail(other.id)
            if mail is not None:
                when = mail.sent_at or mail.internal_date
                return Followed(
                    other, scope, mail.sender, when.date().isoformat() if when else None
                )
        if other.kind == "document":
            doc = session.get_document(other.id)
            if doc is not None:
                return Followed(
                    other,
                    scope,
                    doc_type=doc.doc_type,
                    sent=doc.date.isoformat() if doc.date else None,
                )
        if other.kind == "fact":
            fact = session.get_fact(other.id)
            if fact is not None:
                return self._fact_followed(session, other, fact, scope, names)
        return Followed(other, scope)

    def _fact_followed(
        self, session: SqliteSession, other: Item, fact: Any, scope: str, names: Mapping[int, str]
    ) -> Followed:
        from autodo.ports.scopes import SUBJECT_ANCHOR

        key = self.instance.assistant.keys.get(fact.fact_key or "")
        label = key.named(self.instance.language()) if key is not None else fact.fact_key
        anchor_id: int | None = None
        if fact.anchor_kind == SUBJECT_ANCHOR:
            subject = session.get_item(fact.anchor_id)
            anchor, anchor_id = (subject.title if subject else "?"), fact.anchor_id
        else:
            anchor = names.get(fact.anchor_id, scope)
        shown = None
        if key is not None and key.value_type.value == "date" and not fact.sensitive:
            shown = fact.value
        return Followed(other, scope, anchor=anchor, anchor_id=anchor_id, label=label, value=shown)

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

    # ── the buttons that fit it (TDO-016, TDO-017) ──────────────────────────
    def choice(self, todo: Todo) -> Choice | None:
        """What an open todo asks its user to choose, until they chose to do something."""
        by_rule = (wd.FROM_SUBSCRIPTIONS, wd.FROM_DEADLINE)
        if todo.source not in by_rule or todo.details.done_words:
            return None
        with self._session() as session:
            key, items = self._about(session, todo.item_id)
            kind = wd.choice(todo.source, key)
            if kind is None:
                return None
            sub = next((s for i in items if (s := session.subscription(i.id))), None)
            paper = next((i for i in items if i.kind == "document"), None)
        if sub is not None and kind == wd.SWITCH:
            contracts = self.instance.subscriptions.contracts(sub)
            if contracts:
                return Choice(kind, sub.called, "contract", ("document", contracts[0]))
        if sub is not None:
            look = "payments" if todo.source == wd.FROM_SUBSCRIPTIONS else "subscription"
            return Choice(kind, sub.called, look, (SUBSCRIPTION, sub.item_id))
        name = paper.title if paper is not None else todo.title.partition(": ")[2]
        return Choice(kind, name or todo.title, "contract", paper and ("document", paper.id))

    def words(self, todo: Todo) -> wd.Words | None:
        """The words of a todo with one thing to do, when its kind has its own."""
        if todo.source not in (wd.FROM_BANK, wd.FROM_DEADLINE):
            return None
        with self._session() as session:
            key, _ = self._about(session, todo.item_id)
        kind = wd.one_thing(todo.source, key)
        return None if kind is None else wd.words(kind, self.instance.language())

    @staticmethod
    def _about(session: SqliteSession, todo_id: int) -> tuple[str | None, list[Item]]:
        """The key of the fact a todo follows up, and the items it is about: those it follows
        up, and the subscription that keeps the fact."""
        key: str | None = None
        items: list[Item] = []
        for link in session.links_of(todo_id):
            if link.type != FOLLOWS_UP or link.from_item != todo_id:
                continue
            item = session.get_item(link.to_item)
            if item is None or item.deleted_at is not None:
                continue
            items.append(item)
            fact = session.get_fact(item.id) if item.kind == "fact" else None
            if fact is None:
                continue
            key = key or fact.fact_key
            kind, _, owner = item.source.partition(":")
            kept_by = session.get_item(int(owner)) if kind == SUBSCRIPTION else None
            if kept_by is not None:
                items.append(kept_by)
        return key, items

    def turn(self, by: str, item_id: int) -> str:
        """The user chose to do something: the todo becomes that, with its date and what it
        follows up. Answers the title it had, for :meth:`turn_back`."""
        found = self.todo(item_id)
        choice = self.choice(found)
        if choice is None or found.closed:
            raise ActionRefused("this todo asks for no choice")
        new = wd.turned(choice.kind, choice.name, self.instance.language())
        words = replace(
            found.details,
            steps=(),
            actions=(),
            open_words=new.words.open,
            done_words=new.words.done,
        )
        self._reword(by, found, new.title, words)
        return found.title

    def turn_back(self, by: str, item_id: int, title: str) -> None:
        """Undo :meth:`turn`: the todo asks again."""
        found = self.todo(item_id)
        asks = replace(found.details, steps=(), actions=(), open_words=None, done_words=None)
        self._reword(by, found, title, asks)

    def _reword(self, by: str, found: Todo, title: str, details: CardDetails) -> None:
        at = self._at(f"user:{by}")
        due = found.due
        with self._session() as session:
            session.edit_todo(
                found.item_id, title, found.notes, due, at, found.lead_days, found.repeat
            )
            session.set_todo_details(found.item_id, details, at)
            facts = {
                "old": found.title,
                "title": title,
                "due": due.isoformat() if due else None,
            }
            session.add_event(at, "todo", "todo.changed", facts, str(found.item_id))

    # ── users' changes (TDO-001, TDO-002, TDO-005) ──────────────────────────
    def add(
        self,
        by: str,
        scope_id: int,
        title: str,
        due: str = "",
        notes: str = "",
        lead: str | int | None = None,
        repeat: str | None = None,
        every: str | int | None = None,
    ) -> int:
        new = check_input(title, due, notes, lead, repeat, every)
        self.instance.scopes.scope(scope_id)
        at = self._at(f"user:{by}")
        series = (
            Repeat(new.unit, new.every, new.due)
            if new.unit is not None and new.due is not None
            else None
        )
        with self._session() as session:
            item_id = session.add_item(scope_id, TODO_KIND, new.title, USER, at.actor, at)
            session.add_todo(
                item_id, new.title, new.notes, new.due, USER, None, at, new.lead_days, series
            )
            session.add_event(at, "todo", "todo.added", {"title": new.title}, str(item_id))
        return item_id

    def edit(
        self,
        by: str,
        item_id: int,
        title: str,
        due: str = "",
        notes: str = "",
        lead: str | int | None = None,
        repeat: str | None = None,
        every: str | int | None = None,
    ) -> None:
        found = self.todo(item_id)
        new = check_input(title, due, notes, lead, repeat, every)
        clean, when, text = new.title, new.due, new.notes
        series = found.repeat
        old_rule = (series.unit, series.every) if series is not None else None
        new_rule = (new.unit, new.every) if new.unit is not None else None
        if new_rule is None or when is None:
            series = None
        elif old_rule != new_rule or when != found.due or series is None:
            series = Repeat(new_rule[0], new_rule[1], when)
        if (clean, when, text, new.lead_days, series) == (
            found.title,
            found.due,
            found.notes,
            found.lead_days,
            found.repeat,
        ):
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.edit_todo(item_id, clean, text, when, at, new.lead_days, series)
            session.add_event(
                at,
                "todo",
                "todo.changed",
                {
                    "old": found.title,
                    "title": clean,
                    "due": when.isoformat() if when else None,
                },
                str(item_id),
            )
            changed = (clean, when) != (found.title, found.due)
            if changed:
                self._corrected(session, found, at, Outcome.CORRECTED, (clean, when))
        if changed:
            self._teach(found, at)

    def set_steps(
        self,
        item_id: int,
        steps: tuple[str, ...],
        actor: str,
        actions: tuple[tuple[StepAction, ...], ...] = (),
    ) -> None:
        """Keep steps written for a todo and what they offer, by ``actor`` (TDO-012, TDO-013)."""
        found = self.todo(item_id)
        at = self._at(actor)
        with self._session() as session:
            details = replace(found.details, steps=steps, actions=actions)
            session.set_todo_details(item_id, details, at)
            facts = {"title": found.title, "count": len(steps)}
            session.add_event(at, "todo", "todo.steps", facts, str(item_id))

    def set_state(self, by: str, item_id: int, state: TodoState, reason: str | None = None) -> None:
        """Mark done, reopen, or dismiss with an optional reason (TDO-002, TDO-009)."""
        found = self.todo(item_id)
        if reason and reason not in DISMISS_REASONS:
            raise ActionRefused(f"there is no reason {reason}")
        reason = (reason or None) if state is TodoState.DISMISSED else None
        if found.state is state and found.dismiss_reason == reason:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            self.change_state(session, found, state, at, reason)
            facts = {"title": found.title, "reason": reason}
            session.add_event(at, "todo", f"todo.{state.value}", facts, str(item_id))
            if state is TodoState.DISMISSED:
                self._corrected(session, found, at, Outcome.REJECTED, None, reason)
        if state is TodoState.DISMISSED and reason not in NO_FAULT:
            self._teach(found, at)
        elif found.state is TodoState.DISMISSED and found.dismiss_reason not in NO_FAULT:
            self._teach(found, at)  # undone: what stands again (MTR-025.b)
        self._tell(item_id, state is not TodoState.OPEN)

    # ── putting off (TDO-010) ───────────────────────────────────────────────
    def put_off(self, by: str, item_id: int, until: Until) -> datetime:
        """Put an open todo off until tomorrow or next week; it keeps its due date (TDO-010)."""
        found = self.todo(item_id)
        if found.state is not TodoState.OPEN:
            raise ActionRefused("only an open todo can be put off")
        at = self._at(f"user:{by}")
        when = back_at(at.at, until)
        with self._session() as session:
            session.set_card_press(card_id(item_id), LATER, at, until=when)
            session.add_event(
                at,
                "todo",
                "todo.later",
                {"title": found.title, "until": when.date().isoformat()},
                str(item_id),
            )
        return when

    def take_back_put_off(self, by: str, item_id: int) -> None:
        """Undo putting a todo off: it is a card again (TDO-010.b)."""
        found = self.todo(item_id)
        at = self._at(f"user:{by}")
        with self._session() as session:
            press = session.card_press(card_id(item_id))
            if press is None or press.press != LATER:
                return
            session.remove_card_press(card_id(item_id))
            session.add_event(at, "todo", "todo.later_undone", {"title": found.title}, str(item_id))

    def put_off_until(self, item_id: int) -> datetime | None:
        """Until when the todo is put off, if it still is (TDO-010)."""
        with self._session() as session:
            press = session.card_press(card_id(item_id))
        if press is None or press.press != LATER or press.until is None:
            return None
        return press.until if press.until > self.instance.clock() else None

    def on_today_from(self, todo: Todo) -> date | None:
        """The day an open todo comes on Today, when that is after today: the day it comes up
        (TDO-006) or the day it is put off until (TDO-010), whichever is later."""
        today = self.today()
        until = self.put_off_until(todo.item_id)
        days = [d for d in (rules.comes_up(todo), until and until.date()) if d and d > today]
        return max(days, default=None)

    def _teach(self, found: Todo, at: Attribution) -> None:
        """What stands for the item a workload's todo follows up becomes that workload's
        example, when the workload is tunable (MTR-025, TUN-004)."""
        if found.source == USER:
            return
        tunable = self.instance.llm.registry.get(found.source)
        if tunable is None or tunable.tuning is None:
            return
        for item_id in self.followed_items(found.item_id):
            self.instance.tuning.relearn(at.actor, found.source, item_id)

    def change_state(
        self,
        session: SqliteSession,
        found: Todo,
        state: TodoState,
        at: Attribution,
        reason: str | None = None,
    ) -> None:
        """Change a todo's state and keep its series going or take it back (TDO-007, TDO-008)."""
        session.set_todo_state(found.item_id, state, at, reason)
        if state is TodoState.DONE and found.repeat is not None:
            self._next(session, found, at)
        elif state is TodoState.OPEN and found.next_todo is not None:
            self._take_back(session, found, at)

    def _next(self, session: SqliteSession, found: Todo, at: Attribution) -> None:
        """Marking a repeating todo done creates the next todo of its series (TDO-007)."""
        assert found.repeat is not None  # noqa: S101 - only called for a repeating todo
        n = found.repeat.n + 1
        due = nth_due(found.repeat, n)
        series = Repeat(found.repeat.unit, found.repeat.every, found.repeat.start, n)
        item_id = session.add_item(
            found.scope_id, TODO_KIND, found.title, found.source, at.actor, at
        )
        session.add_todo(
            item_id,
            found.title,
            found.notes,
            due,
            found.source,
            found.call_id,
            at,
            found.lead_days,
            series,
        )
        for link in session.links_of(found.item_id):
            if link.type == FOLLOWS_UP and link.from_item == found.item_id:
                session.add_link(item_id, link.to_item, FOLLOWS_UP, 1000, CONFIRMED, at)
        session.set_next_todo(found.item_id, item_id)
        session.add_event(
            at, "todo", "todo.next", {"title": found.title, "due": due.isoformat()}, str(item_id)
        )

    def _take_back(self, session: SqliteSession, found: Todo, at: Attribution) -> None:
        """Reopening removes the next todo of the series if no one touched it (TDO-008)."""
        assert found.next_todo is not None  # noqa: S101 - only called with a next todo
        following = session.get_todo(found.next_todo)
        session.set_next_todo(found.item_id, None)
        if following is None or following.state is not TodoState.OPEN:
            return
        if following.updated_at is not None and following.updated_at != following.created_at:
            return
        for link in session.links_of(following.item_id):
            session.remove_link(link.id)
        session.delete_item(following.item_id, at.at)
        session.add_event(
            at,
            "todo",
            "todo.next_undone",
            {
                "title": following.title,
                "due": following.due.isoformat() if following.due else None,
            },
            str(following.item_id),
        )

    def _corrected(
        self,
        session: SqliteSession,
        found: Todo,
        at: Attribution,
        outcome: Outcome,
        edited: tuple[str, date | None] | None,
        reason: str | None = None,
    ) -> None:
        """A user's change to a workload's todo teaches the assistant (TDO-005, TDO-009)."""
        if found.source == USER:
            return
        what = f"todo “{found.title}”"
        why = "dismissed by the user" if outcome is Outcome.REJECTED else "edited by the user"
        if reason:
            why = f"{why} as {DISMISS_REASONS[reason]}"
        session.add_episode(found.scope_id, found.item_id, what, why, outcome, at)

    # ── the module and its tool (TDO-003) ───────────────────────────────────
    def module(self) -> Module:
        return Module(
            "todos",
            DESCRIPTION,
            tools=(self._tool(), self._done_tool()),
            link_types=(
                LinkType(
                    FOLLOWS_UP,
                    "The todo or event follows up the other item.",
                    (TODO_KIND, EVENT_KIND),
                    None,
                ),
            ),
        )

    def _create(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        inputs = call.inputs
        try:
            due = parse_due(str(inputs.get("due") or ""))
            title = without_due(check_title(str(inputs["title"])), due)
            notes = check_notes(str(inputs.get("notes") or ""))
            lead = check_lead(inputs.get("lead_days"), due) if due else DEFAULT_LEAD_DAYS
            details = check_details(inputs.get("details") or {})
        except TodoRejected as exc:
            raise ActionRefused(str(exc)) from None
        source = str(inputs.get("source") or USER)
        call_id = inputs.get("call_id")
        item_id = session.add_item(call.scope_id, TODO_KIND, title, source, call.actor, call.at)
        session.add_todo(
            item_id,
            title,
            notes,
            due,
            source,
            str(call_id) if call_id else None,
            call.at,
            lead,
            details=details,
        )
        raw: object = inputs.get("follows_up")
        many: list[object] = list(raw) if isinstance(raw, list) else [raw]  # pyright: ignore[reportUnknownArgumentType]
        targets = [t for t in many if isinstance(t, int)]
        if details.actions:
            details = replace(details, actions=self._vouched(session, details, targets))
            session.set_todo_details(item_id, details, call.at)
        for target in targets:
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

    def _vouched(
        self, session: SqliteSession, details: CardDetails, followed: list[int]
    ) -> tuple[tuple[StepAction, ...], ...]:
        """The steps' actions that come from a mail the todo follows up, whoever asks (TDO-014)."""
        records = [session.get_mail(i) for i in followed]
        mails = [self.instance.mail.offers(m) for m in records if m is not None]
        kept = tuple(
            tuple(a for a in actions if any(vouched(a, step, m) for m in mails))
            for step, actions in zip(details.steps, details.actions, strict=False)
        )
        return kept if any(kept) else ()

    def _remove(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        item_id = int(result["todo_id"])
        for link in session.links_of(item_id):
            session.remove_link(link.id)
        session.delete_item(item_id, call.at.at)

    def _mark_done(self, call: Call) -> dict[str, Any]:
        """``todo.done``: an open todo becomes done (TSK-005)."""
        session: SqliteSession = call.session
        found = session.get_todo(int(call.inputs["todo_id"]))
        if found is None:
            raise ActionRefused("there is no such todo")
        if found.state is not TodoState.OPEN:
            raise ActionRefused("the todo is not open")
        self.change_state(session, found, TodoState.DONE, call.at)
        return {"item_id": found.item_id, "todo_id": found.item_id}

    def _reopen(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        found = session.get_todo(int(result["todo_id"]))
        if found is not None and found.state is TodoState.DONE:
            self.change_state(session, found, TodoState.OPEN, call.at)

    def _done_still_applies(self, call: Call) -> str | None:
        with self._session() as session:
            found = session.get_todo(int(call.inputs["todo_id"]))
        if found is None or found.state is not TodoState.OPEN:
            return "the todo is no longer open"
        return None

    def _done_tool(self) -> Tool:
        return Tool(
            DONE,
            "Marks an open todo done.",
            {
                "type": "object",
                "properties": {"todo_id": {"type": "integer"}},
                "required": ["todo_id"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._mark_done,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._reopen,
            describe=lambda call: {"title": self.instance.scopes.title(call.inputs.get("todo_id"))},
            still_applies=self._done_still_applies,
        )

    @staticmethod
    def _describe(call: Call) -> dict[str, str | None]:
        due = call.inputs.get("due")
        title = str(call.inputs.get("title", ""))
        if not due:
            return {"title": title}
        with suppress(TodoRejected):  # the call itself is refused for its due date
            title = without_due(" ".join(title.split()), parse_due(str(due)))
        return {"case": "due", "title": title, "due": str(due)}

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
                    "lead_days": {"type": "integer", "minimum": 0, "maximum": rules.LEAD_MAX},
                    "follows_up": {
                        "anyOf": [
                            {"type": "integer"},
                            {"type": "array", "items": {"type": "integer"}, "maxItems": 5},
                        ]
                    },
                    "source": {"type": "string"},
                    "call_id": {"type": "string"},
                    "details": {
                        "type": "object",
                        "properties": rules.DETAILS_SCHEMA,
                        "additionalProperties": False,
                    },
                },
                "required": ["title"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._create,
            effect=Effect.INTERNAL,
            place=Place.MAIL,
            code="make_card",
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._remove,
            describe=self._describe,
        )
