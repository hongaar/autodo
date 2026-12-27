"""Events on an instance: the ``events`` module, its tools and the Calendar (tasks/events).

An event is an item of kind ``event``. Users add and change them on the Calendar; workloads find
them in mail and papers and request ``event.create`` (MTR-031, ARC-031). Every change goes through
a tool, so it is in the action log with Undo (EVT-002). An event never makes a todo (EVT-001).
"""

from __future__ import annotations

from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, date, timedelta
from typing import TYPE_CHECKING, Any, cast

from autodo.core.assistant.links import CONFIRMED, LinkRejected, LinkType
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.events import rules
from autodo.core.events.extract import CANCELLED, MOVED, NEW, Found
from autodo.core.events.rules import CHANGE, CREATE, EVENT_KIND, REMOVE, EventRejected
from autodo.core.scopes.modules import Module
from autodo.core.todos.rules import FOLLOWS_UP
from autodo.ports.events import SHOWN, AtHand, Event, EventState, EventValues, FileRef, When
from autodo.ports.scopes import Outcome
from autodo.scopes import ActionRefused
from autodo.settings.region import time_zone

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.assistant import Requested
    from autodo.instance import Instance
    from autodo.today import Coming, View

DESCRIPTION = "Events: what happens when, from mail and papers or added by hand, on the Calendar."
USER = "user"
TODO_LINK = "event_todo"
STATES = [s.value for s in EventState]
WHEN_SCHEMA: dict[str, Any] = {
    "day": {"type": "string"},
    "last_day": {"type": "string"},
    "start": {"type": "string"},
    "end": {"type": "string"},
    "place": {"type": "string", "maxLength": rules.PLACE_MAX},
    **rules.AT_HAND_SCHEMA,
}


FILE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "uid": {"type": "string"},
        "sequence": {"type": "integer"},
        "content": {"type": "string"},
    },
    "required": ["uid", "sequence", "content"],
    "additionalProperties": False,
}
"""What a calendar file knows an event by, as an input of the event tools (EVT-017)."""


def _file_input(file: FileRef) -> dict[str, Any]:
    return {"uid": file.uid, "sequence": file.sequence, "content": file.content}


def _file_ref(raw: Mapping[str, Any] | None) -> FileRef | None:
    if not raw:
        return None
    return FileRef(str(raw["uid"]), int(raw["sequence"]), str(raw["content"]))


def _refuse(exc: EventRejected) -> ActionRefused:
    return ActionRefused(str(exc), exc.code, exc.field)


def _clock(when: When) -> tuple[str, str | None, str | None]:
    """A ``When`` as the tools' inputs: the day and the local start and end (the last day of an
    all-day event is ``when.last``)."""
    if when.starts_at is None or when.ends_at is None:
        return when.day.isoformat(), None, None
    return (
        when.day.isoformat(),
        when.starts_at.isoformat(timespec="minutes"),
        when.ends_at.isoformat(timespec="minutes"),
    )


def _values(found: Event) -> EventValues:
    return EventValues(
        found.title, found.when, found.place, found.state, found.todo_id, found.at_hand, found.file
    )


def _dump(values: EventValues, scope_id: int) -> dict[str, Any]:
    day, start, end = _clock(values.when)
    return {
        "title": values.title,
        "day": day,
        "last_day": None if values.when.last is None else values.when.last.isoformat(),
        "start": start,
        "end": end,
        "zone": values.when.zone,
        "place": values.place,
        "state": values.state.value,
        "todo_id": values.todo_id,
        "scope_id": scope_id,
        "at_hand": rules.at_hand_inputs(values.at_hand),
        "file": None if values.file is None else _file_input(values.file),
    }


def _load(raw: Mapping[str, Any]) -> EventValues:
    when = rules.check_when(
        str(raw["day"]), raw.get("start"), raw.get("end"), str(raw["zone"]), raw.get("last_day")
    )
    return EventValues(
        str(raw["title"]),
        when,
        raw.get("place"),
        EventState(str(raw["state"])),
        raw.get("todo_id"),
        rules.check_at_hand(raw.get("at_hand") or {}),
        _file_ref(raw.get("file")),
    )


def _ids(raw: object) -> list[int]:
    many: list[object] = list(raw) if isinstance(raw, list) else [raw]  # pyright: ignore[reportUnknownArgumentType]
    return [t for t in many if isinstance(t, int)]


@dataclass(frozen=True, slots=True)
class EventInput:
    """What a user or a workload gives for an event, checked (EVT-001, EVT-010)."""

    title: str
    when: When
    place: str | None
    at_hand: AtHand = field(default_factory=AtHand)


class EventService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def zone(self) -> str:
        with self._session() as session:
            return time_zone(session)

    def check(
        self,
        title: str,
        day: str,
        start: str | None,
        end: str | None,
        place: str | None,
        zone: str | None = None,
        last_day: str | None = None,
        at_hand: Mapping[str, Any] | None = None,
    ) -> EventInput:
        try:
            return EventInput(
                rules.check_title(title),
                rules.check_when(day, start, end, zone or self.zone(), last_day),
                rules.check_place(place),
                rules.check_at_hand(at_hand or {}),
            )
        except EventRejected as exc:
            raise _refuse(exc) from None

    # ── reading ─────────────────────────────────────────────────────────────
    def event(self, item_id: int) -> Event:
        with self._session() as session:
            found = session.get_calendar_event(item_id)
        if found is None:
            raise ActionRefused("there is no such event", "not_found")
        return found

    def events(self, scope_ids: list[int] | None = None) -> list[Event]:
        with self._session() as session:
            return session.calendar_events(scope_ids=scope_ids)

    def sources(self, item_id: int) -> list[int]:
        """The mail and papers an event follows up, oldest link first."""
        with self._session() as session:
            return [
                link.to_item
                for link in session.links_of(item_id)
                if link.type == FOLLOWS_UP and link.from_item == item_id
            ]

    def following(self, item_id: int) -> list[Event]:
        """The shown events that follow up the mail or paper ``item_id``, by date (MTR-043.a)."""
        with self._session() as session:
            ids = {
                link.from_item
                for link in session.links_of(item_id)
                if link.type == FOLLOWS_UP and link.to_item == item_id
            }
            found = [session.get_calendar_event(i) for i in ids]
        shown = [e for e in found if e is not None and e.state in SHOWN]
        return sorted(shown, key=_in_order)

    def todos(self, event_id: int) -> list[int]:
        """The todos that go with an event, open or not (EVT-008.d)."""
        with self._session() as session:
            return [
                link.to_item
                for link in session.links_of(event_id)
                if link.type == TODO_LINK and link.from_item == event_id
            ]

    def between(self, first: date, last: date, states: Sequence[EventState]) -> list[Event]:
        """The events of these days in the instance's time zone, all-day first, then by start. One
        made in another zone may be stored under the day before or after (EVT-010.b)."""
        day = timedelta(days=1)
        with self._session() as session:
            zone = time_zone(session)
            near = session.calendar_events(first - day, last + day, states=list(states))
        found = [replace(e, when=rules.in_zone(e.when, zone)) for e in near]
        return sorted(
            (e for e in found if e.when.day <= last and e.when.last_day >= first), key=_in_order
        )

    def week(self, view: View, monday: date) -> list[WeekDay]:
        """One ISO week of the area in view: the shown events and what is due (EVT-006)."""
        sunday = monday + timedelta(days=6)
        found = self.between(monday, sunday, SHOWN)
        due = self.instance.today.due(view, monday, sunday)
        days: list[WeekDay] = []
        for n in range(7):
            day = monday + timedelta(days=n)
            days.append(
                WeekDay(
                    day,
                    [e for e in found if e.when.spans(day) and view.keeps(e.scope_id)],
                    [c for c in due if c.day == day],
                )
            )
        return days

    # ── users' changes, each a tool call as the user (EVT-002, EVT-009) ─────
    def _as_user(self, by: str, tool: str, scope_id: int, inputs: Mapping[str, Any]) -> Requested:
        return self.instance.assistant.request(tool, scope_id, inputs, actor=f"user:{by}")

    def last_action(self, item_id: int) -> int | None:
        """The newest action on an event, for Undo."""
        with self._session() as session:
            found = session.actions(item_id=item_id, limit=50)
        return max((a.id for a in found), default=None)

    def add(
        self,
        by: str,
        scope_id: int,
        title: str,
        day: str,
        start: str | None = None,
        end: str | None = None,
        place: str | None = None,
        last_day: str | None = None,
    ) -> int:
        self.check(title, day, start, end, place, last_day=last_day)
        inputs: dict[str, Any] = {"title": title, "day": day}
        given = (("start", start), ("end", end), ("place", place), ("last_day", last_day))
        inputs |= {k: v for k, v in given if v}
        done = self._as_user(by, CREATE, scope_id, inputs)
        assert done.result is not None  # noqa: S101 - a user's call is applied or raises
        return int(done.result["event_id"])

    def change(self, by: str, item_id: int, **changes: Any) -> int | None:
        """Change an event's fields, area or state; the action's id, for Undo."""
        found = self.event(item_id)
        inputs = {"event_id": item_id} | {k: v for k, v in changes.items() if v is not None}
        done = self._as_user(by, CHANGE, found.scope_id, inputs)
        return done.action_id

    def keep(self, by: str, item_id: int) -> int | None:
        """Keep a Maybe: it is planned (EVT-004.b)."""
        if self.event(item_id).state is not EventState.PROPOSED:
            raise ActionRefused("only a Maybe can be kept")
        return self.change(by, item_id, state=EventState.PLANNED.value)

    def not_right(self, by: str, item_id: int) -> int | None:
        """Not right on a Maybe: dismissed, and a correction episode (EVT-004.c)."""
        found = self.event(item_id)
        action = self.change(by, item_id, state=EventState.DISMISSED.value)
        if found.source != USER:
            at = self.instance.attribution(f"user:{by}")
            with self._session() as session:
                session.add_episode(
                    found.scope_id,
                    item_id,
                    f"event “{found.title}”",
                    "not right, said the user",
                    Outcome.REJECTED,
                    at,
                )
        return action

    def cancel(self, by: str, item_id: int) -> int | None:
        return self.change(by, item_id, state=EventState.CANCELLED.value)

    def remove(self, by: str, item_id: int) -> int | None:
        found = self.event(item_id)
        return self._as_user(by, REMOVE, found.scope_id, {"event_id": item_id}).action_id

    # ── events from mail and papers (MTR-031, ARC-031, EVT-003, EVT-005, EVT-015)
    def from_source(self, source: Source, found: list[Found]) -> list[int]:
        """Request each event of an answer; the ids of the actions, for Put away."""
        actions: list[int] = []
        for entry in found:
            done = self._one(source, entry)
            if done is not None and done.action_id is not None:
                actions.append(done.action_id)
        return actions

    def _one(self, source: Source, entry: Found) -> Requested | None:
        timed = self._when(entry)
        if timed is None:
            return None
        entry, when = timed
        unsure = entry.confidence_pm < source.threshold_pm
        assistant = self.instance.assistant
        call_ids: Sequence[str] = source.call_ids
        context_items: Sequence[int] = (source.item_id,)
        held = self._held(source.scope_id, entry)
        if held is not None and (held.gone or not self._changes(held, entry, when)):
            return None if held.event is None else self._again(source, held.event)
        if held is not None or entry.change in (MOVED, CANCELLED):
            with self._session() as session:
                live = session.calendar_events(scope_ids=[source.scope_id])
            earlier = (
                held.event
                if held is not None
                else rules.same_happening(
                    [e for e in live if entry.file is None or e.file is None],
                    entry.title,
                    when.day,
                )
            )
            if earlier is not None:
                inputs: dict[str, Any] = {"event_id": earlier.item_id, "follows_up": source.item_id}
                if entry.change == CANCELLED:
                    inputs["state"] = EventState.CANCELLED.value
                else:
                    day, start, end = _clock(when)
                    inputs |= {"day": day} | (
                        {"start": start, "end": end} if start and end else {"all_day": True}
                    )
                    if entry.last_day:
                        inputs["last_day"] = entry.last_day
                    if entry.file and entry.place:
                        inputs["place"] = entry.place
                    if held is not None and self._called_off(earlier):
                        inputs["state"] = EventState.PLANNED.value
                if entry.file and not (held is not None and held.one_date):
                    inputs["file"] = _file_input(entry.file)
                inputs |= entry.at_hand or {}
                return assistant.request(
                    CHANGE,
                    source.scope_id,
                    inputs,
                    source.reason,
                    propose=unsure,
                    call_ids=call_ids,
                    context_items=context_items,
                )
            if entry.change == CANCELLED:
                return None
        if self._seen(rules.fingerprint(source.item_id, entry.title, when)):
            return None
        known = self._known(source.scope_id, entry, when)
        if known is not None:
            return self._again(source, known, entry.file)
        inputs = {
            "title": entry.title,
            "day": entry.day,
            "follows_up": source.item_id,
            "source": source.workload,
            "state": (EventState.PROPOSED if unsure else EventState.PLANNED).value,
        }
        inputs |= {k: v for k, v in (("start", entry.start), ("end", entry.end)) if v}
        if entry.place:
            inputs["place"] = entry.place
        if entry.last_day:
            inputs["last_day"] = entry.last_day
        inputs |= entry.at_hand or {}
        if entry.file:
            inputs["file"] = _file_input(entry.file)
        if source.call_ids:
            inputs["call_id"] = source.call_ids[-1]
        if entry.todo is not None and 0 <= entry.todo < len(source.todos):
            todo = source.todos[entry.todo]
            if todo is not None:
                inputs["todo_id"] = todo
        return assistant.request(
            CREATE,
            source.scope_id,
            inputs,
            source.reason,
            call_ids=call_ids,
            context_items=context_items,
        )

    def _when(self, entry: Found) -> tuple[Found, When] | None:
        """When an event of an answer is, on the instance's clock; an end that does not fit, such as
        one equal to the start, is left out (EVT-016). ``None``: its day or start is not usable."""
        zone = self.zone()
        for found in (entry, replace(entry, end=None)):
            try:
                own = rules.check_when(
                    found.day, found.start, found.end, found.time_zone or zone, found.last_day
                )
            except EventRejected:
                continue
            return self._on_our_clock(found, own, rules.in_zone(own, zone))
        return None

    @staticmethod
    def _on_our_clock(found: Found, own: When, when: When) -> tuple[Found, When]:
        """The event at the same moment on the instance's clock; its note keeps the time as the
        source wrote it when that differs (MTR-055)."""
        if not own.starts_at or not when.starts_at or own.starts_at.time() == when.starts_at.time():
            return found, when
        day, start, end = _clock(when)
        at_hand = found.at_hand
        if found.change != CANCELLED:
            at_hand = rules.with_own_time(at_hand or {}, own)
        return replace(found, day=day, start=start, end=end, at_hand=at_hand), when

    def _held(self, scope_id: int, entry: Found) -> _Held | None:
        """The event of the area that the entry's calendar file knows by its id (EVT-017). One
        date of a repeating event is also the event that stands on that date (MTR-060.b)."""
        if entry.file is None:
            return None
        series, _, one_date = entry.file.uid.partition("|")
        with self._session() as session:
            item_id = session.event_by_file(entry.file.uid, scope_id)
            if item_id is not None:
                return _Held(session.get_calendar_event(item_id))
            item_id = session.event_by_file(series, scope_id) if one_date else None
            event = None if item_id is None else session.get_calendar_event(item_id)
        if event is None or not one_date:
            return None
        start = event.when.starts_at
        stands = event.when.day.isoformat() if start is None else start.astimezone(UTC).isoformat()
        return _Held(event, one_date=True) if one_date.startswith(stands) else None

    @staticmethod
    def _changes(held: _Held, entry: Found, when: When) -> bool:
        """Whether a calendar file really changes the event it knows: not the same content again,
        not an older one, and not what the event already says (EVT-018)."""
        event, new = held.event, entry.file
        if event is None or event.state is EventState.DISMISSED or new is None:
            return False
        if entry.change == CANCELLED:
            return event.state is not EventState.CANCELLED
        old = event.file
        if old is not None and EventService._called_off(event):
            return new.sequence > old.sequence
        older = old is not None and new.sequence < old.sequence
        same = old is not None and new.content == old.content
        if not held.one_date and (older or same):
            return False
        same_time = (event.when.day, event.when.last, event.when.starts_at, event.when.ends_at) == (
            when.day,
            when.last,
            when.starts_at,
            when.ends_at,
        )
        return not same_time or (entry.place is not None and entry.place != event.place)

    @staticmethod
    def _called_off(event: Event) -> bool:
        """Cancelled by its organiser, in a calendar file, so a newer file can put it back."""
        return (
            event.state is EventState.CANCELLED
            and event.file is not None
            and event.file.content == CANCELLED
        )

    def _known(self, scope_id: int, entry: Found, when: When) -> Event | None:
        """The event an answer names that its area already holds (EVT-015)."""
        with self._session() as session:
            near = session.calendar_events(when.day, when.day, scope_ids=[scope_id])
        return rules.already_there(near, entry.title, entry.place, when)

    def prepared(self, scope_id: int, item_id: int, found: Sequence[Found]) -> set[int]:
        """The todos of an answer, by position, that prepare for an event which an earlier source
        already gave a todo: a reminder asks for nothing twice (MTR-050.b)."""
        done: set[int] = set()
        for entry in found:
            timed = self._when(entry)
            if entry.todo is None or timed is None or entry.change == CANCELLED:
                continue
            held = self._held(scope_id, timed[0])
            if held is None and entry.change != NEW:
                continue
            known = self._known(scope_id, *timed) if held is None else held.event
            if known is None or item_id in self.sources(known.item_id):
                continue
            if self.todos(known.item_id):
                done.add(entry.todo)
        return done

    def _again(self, source: Source, known: Event, file: FileRef | None = None) -> Requested | None:
        """A source that names an event already on the Calendar, a reminder or a second
        confirmation: link it to that event as one more source, never a second event (EVT-015). An
        event without one takes the id of the calendar ``file`` (EVT-017)."""
        if known.state is EventState.DISMISSED or source.item_id in self.sources(known.item_id):
            return None
        inputs: dict[str, Any] = {"event_id": known.item_id, "follows_up": source.item_id}
        if file is not None and known.file is None:
            inputs["file"] = _file_input(file)
        return self.instance.assistant.request(
            CHANGE,
            source.scope_id,
            inputs,
            source.reason,
            call_ids=source.call_ids,
            context_items=(source.item_id,),
        )

    def _seen(self, print_: str) -> bool:
        with self._session() as session:
            return session.event_by_fingerprint(print_) is not None

    # ── the module and its tools (EVT-002) ──────────────────────────────────
    def module(self) -> Module:
        return Module(
            "events",
            DESCRIPTION,
            tools=(self._create_tool(), self._change_tool(), self._remove_tool()),
            link_types=(
                LinkType(TODO_LINK, "The event goes with the todo.", (EVENT_KIND,), ("todo",)),
            ),
        )

    def _link(self, call: Call, item_id: int, target: int, link_type: str) -> int:
        session: SqliteSession = call.session
        other = session.get_item(target)
        if other is None or other.deleted_at is not None:
            raise ActionRefused("there is no such item to link", "not_found")
        try:
            self.instance.assistant.link_types.check(
                link_type, EVENT_KIND, other.kind, item_id == target
            )
        except LinkRejected as exc:
            raise ActionRefused(str(exc)) from None
        return session.add_link(item_id, target, link_type, 1000, CONFIRMED, call.at)

    def _create(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        i = call.inputs
        new = self.check(
            str(i["title"]),
            str(i["day"]),
            i.get("start"),
            i.get("end"),
            i.get("place"),
            time_zone(session),
            i.get("last_day"),
            i,
        )
        state = EventState(str(i.get("state") or EventState.PLANNED.value))
        if state not in (EventState.PLANNED, EventState.PROPOSED):
            raise ActionRefused("a new event is planned or a Maybe")
        sources = _ids(i.get("follows_up"))
        print_: str | None = None
        if sources:
            print_ = rules.fingerprint(sources[0], new.title, new.when)
            if session.event_by_fingerprint(print_) is not None:
                raise ActionRefused("that event is already on the Calendar", "duplicate")
        source = str(i.get("source") or USER)
        call_id = i.get("call_id")
        todo_id = i.get("todo_id")
        item_id = session.add_item(
            call.scope_id, EVENT_KIND, new.title, source, call.actor, call.at
        )
        todo = todo_id if isinstance(todo_id, int) else None
        values = EventValues(
            new.title, new.when, new.place, state, todo, new.at_hand, _file_ref(i.get("file"))
        )
        session.add_calendar_event(
            item_id, values, source, str(call_id) if call_id else None, print_, call.at
        )
        for target in sources:
            self._link(call, item_id, target, FOLLOWS_UP)
        if todo is not None:
            self._link(call, item_id, todo, TODO_LINK)
        return {"item_id": item_id, "event_id": item_id}

    def _uncreate(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        item_id = int(result["event_id"])
        for link in session.links_of(item_id):
            session.remove_link(link.id)
        session.forget_event_fingerprint(item_id)
        session.delete_item(item_id, call.at.at)

    def _found(self, call: Call) -> Event:
        session: SqliteSession = call.session
        found = session.get_calendar_event(int(call.inputs["event_id"]))
        if found is None:
            raise ActionRefused("there is no such event", "not_found")
        return found

    def _change(self, call: Call) -> dict[str, Any]:
        """``event.change``: new title, times, place, area or state; a later source (EVT-005)."""
        session: SqliteSession = call.session
        i = call.inputs
        found = self._found(call)
        day, start, end = _clock(found.when)
        timed = any(k in i for k in ("start", "end", "all_day"))
        if i.get("all_day"):
            start = end = None
        elif timed:
            start, end = i.get("start", start), i.get("end", end)
            w = found.when
            if "start" in i and "end" not in i and w.starts_at and w.ends_at:
                moved = self.check(found.title, str(i.get("day", day)), start, None, None)
                assert moved.when.starts_at is not None  # noqa: S101 - a start was given
                end = (moved.when.starts_at + (w.ends_at - w.starts_at)).isoformat()
        new_day = str(i.get("day", day))
        last_day = self._last_day(found, i, new_day, start)
        hand = rules.at_hand_inputs(found.at_hand)
        hand |= {k: i[k] for k in rules.AT_HAND_FIELDS if k in i}
        new = self.check(
            str(i.get("title", found.title)),
            new_day,
            start,
            end,
            i.get("place", found.place),
            found.when.zone if not timed and "day" not in i else time_zone(session),
            last_day,
            hand,
        )
        state = EventState(str(i.get("state", found.state.value)))
        before = _dump(_values(found), found.scope_id)
        file = _file_ref(i.get("file")) or found.file
        values = EventValues(
            new.title, new.when, new.place, state, found.todo_id, new.at_hand, file
        )
        session.change_calendar_event(found.item_id, values, call.at)
        scope_id = i.get("area")
        if isinstance(scope_id, int) and scope_id != found.scope_id:
            self.instance.scopes.scope(scope_id)
            session.set_item_scope(found.item_id, scope_id)
        links = [self._link(call, found.item_id, t, FOLLOWS_UP) for t in _ids(i.get("follows_up"))]
        return {
            "item_id": found.item_id,
            "event_id": found.item_id,
            "before": before,
            "links": links,
        }

    @staticmethod
    def _last_day(found: Event, i: Mapping[str, Any], day: str, start: str | None) -> str | None:
        """The last day after a change: the one given, none for a timed event, else the same
        number of days from the (new) first day (EVT-013)."""
        if "last_day" in i:
            return i["last_day"] or None
        if start or found.when.last is None:
            return None
        try:
            first = rules.parse_day(day)
        except EventRejected:
            return None
        return (first + timedelta(days=found.when.days - 1)).isoformat()

    def _unchange(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        before = result["before"]
        item_id = int(result["event_id"])
        session.change_calendar_event(item_id, _load(before), call.at)
        session.set_item_scope(item_id, int(before["scope_id"]))
        links = cast("list[int]", result.get("links") or [])
        for link_id in links:
            session.remove_link(link_id)

    def _remove(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        found = self._found(call)
        session.delete_item(found.item_id, call.at.at)
        return {"item_id": found.item_id, "event_id": found.item_id}

    def _unremove(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        session.restore_item(int(result["event_id"]))

    def _describe(self, call: Call) -> dict[str, str | None]:
        title = call.inputs.get("title") or self.instance.scopes.title(call.inputs.get("event_id"))
        return {"title": str(title or ""), "day": call.inputs.get("day")}

    def _create_tool(self) -> Tool:
        return Tool(
            CREATE,
            "Adds an event: a title, a day, a start and end time unless it lasts all day, and the "
            "mail or paper it comes from. A Maybe (state proposed) when unsure.",
            {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "minLength": 1, "maxLength": rules.TITLE_MAX},
                    **WHEN_SCHEMA,
                    "state": {"enum": [EventState.PLANNED.value, EventState.PROPOSED.value]},
                    "follows_up": {
                        "anyOf": [
                            {"type": "integer"},
                            {"type": "array", "items": {"type": "integer"}, "maxItems": 5},
                        ]
                    },
                    "todo_id": {"type": "integer"},
                    "source": {"type": "string"},
                    "file": FILE_SCHEMA,
                    "call_id": {"type": "string"},
                },
                "required": ["title", "day"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._create,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._uncreate,
            describe=self._describe,
        )

    def _change_tool(self) -> Tool:
        return Tool(
            CHANGE,
            "Changes an event: its title, day, times, place, area or state (planned, a Maybe, "
            "cancelled, dismissed), with the later mail or paper that changed it.",
            {
                "type": "object",
                "properties": {
                    "event_id": {"type": "integer"},
                    "title": {"type": "string", "minLength": 1, "maxLength": rules.TITLE_MAX},
                    **WHEN_SCHEMA,
                    "all_day": {"type": "boolean"},
                    "area": {"type": "integer"},
                    "state": {"enum": STATES},
                    "file": FILE_SCHEMA,
                    "follows_up": {
                        "anyOf": [
                            {"type": "integer"},
                            {"type": "array", "items": {"type": "integer"}, "maxItems": 5},
                        ]
                    },
                },
                "required": ["event_id"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._change,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._unchange,
            describe=self._describe,
        )

    def _remove_tool(self) -> Tool:
        return Tool(
            REMOVE,
            "Removes an event from the Calendar.",
            {
                "type": "object",
                "properties": {"event_id": {"type": "integer"}},
                "required": ["event_id"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._remove,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._unremove,
            describe=self._describe,
        )


def _in_order(e: Event) -> tuple[date, bool, str, int]:
    """All-day first, then by start, as the Calendar lists a day (EVT-006)."""
    start = e.when.starts_at
    return (e.when.day, start is not None, start.isoformat() if start else "", e.item_id)


@dataclass(frozen=True, slots=True)
class Source:
    """Where extracted events come from: a mail or a paper, the answer's reason and call."""

    scope_id: int
    item_id: int
    workload: str
    reason: str
    call_ids: tuple[str, ...]
    threshold_pm: int
    todos: tuple[int | None, ...] = ()
    """The todos made from the same answer, in its order, for an event's ``todo`` (MTR-031.c)."""


@dataclass(frozen=True, slots=True)
class _Held:
    """The event a calendar file knows by its id (EVT-017)."""

    event: Event | None
    """``None`` when it was removed."""
    one_date: bool = False
    """The file changes one date of a repeating event, and the event stands on that date."""

    @property
    def gone(self) -> bool:
        return self.event is None


@dataclass(frozen=True, slots=True)
class WeekDay:
    """One day of a week on the Calendar (EVT-006)."""

    day: date
    events: list[Event]
    due: list[Coming]
