"""The receipt: one timeline of what autodo did, with Put it back (ACT-009 to ACT-012).

A query over the action log. Lines are data and codes; the
frontend writes the sentences (ADR 0018).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import TYPE_CHECKING

from autodo.assistant import GONE, STEPPED_DOWN, UNDO_FAILED
from autodo.core.ledger import fetches
from autodo.core.mail import triage
from autodo.ledger import IMPORT
from autodo.ports.assistant import ASSISTANT, Action, State
from autodo.reconciliation import MATCH
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.instance import Instance

OWN, ASKED = "own", "asked"
CAN, DONE, NEVER = "can", "done", "never"
LIMIT = 5000
PLACES = ("mail", "papers", "money")
BANK_FETCH = "bank_fetch"
"""The code of a line for payments fetched from a bank, which no statement file brought."""
NAMES = ("title", "name", "fact")
"""The facts of an action that name what it is about."""
ON_A_MAIL = (triage.MARK_READ, triage.LABEL, triage.MOVE)


def start_of_yesterday(now: datetime) -> datetime:
    return datetime.combine(now.date() - timedelta(days=1), time(), now.tzinfo)


def per_place(applied: Iterable[tuple[Action, str]]) -> dict[str, int]:
    """How much the actions did in each place: under Mail the mails they touched, each once and
    without the todos made from them, under Money the payments matched for sure, and under Papers
    every action (ACT-020, BRF-014)."""
    counts: dict[str, int] = dict.fromkeys(PLACES, 0)
    mails: set[int | None] = set()
    for action, place in applied:
        if place == "papers":
            counts[place] += 1
        elif action.tool == MATCH:
            counts[place] += int((action.result or {}).get("confirmed", 0))
        elif action.tool in ON_A_MAIL:
            mails.add(action.item_id)
    return {**counts, "mail": len(mails)}


def _fetched(action: Action) -> bool:
    return action.tool == IMPORT and isinstance(action.inputs.get("connection_id"), int)


def _payments(action: Action) -> int:
    """How many payments an import brought in that were not known yet."""
    return sum(int(a["new"]) for a in (action.result or {}).get("accounts", ()))


@dataclass(frozen=True, slots=True)
class Member:
    """One action of a line, with what it touched."""

    action: Action
    current: Action
    """The action that holds its effect now: itself, or the newest one that applied it again."""
    title: str

    @property
    def at(self) -> datetime:
        return self.action.decided_at or self.action.created_at


@dataclass(frozen=True, slots=True)
class ReceiptLine:
    id: str
    at: datetime
    place: str | None
    scope_id: int | None
    how: str
    """``own`` or ``asked``: applied on its own, or after a user approved it."""
    code: str
    """The tool's name code, or ``stepped_down``."""
    titles: tuple[str, ...]
    count: int
    reason: str
    undo: str
    """``can`` (Put it back), ``done`` (put back) or ``never`` (nothing to put back)."""
    error: str | None
    """``put_back_failed`` or ``gone`` when the last press on the line did not work."""
    members: tuple[Member, ...] = ()
    payments: int | None = None
    """For a bank fetch: how many new payments it brought in."""


def _error(members: Sequence[Member]) -> str | None:
    for m in members:
        for found in (m.action.error, m.current.error):
            if found and found.startswith(UNDO_FAILED):
                return "put_back_failed"
            if found and found.startswith(GONE):
                return GONE
    return None


class Receipt:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.assistant = instance.assistant

    # ── lines (ACT-009, ACT-010) ────────────────────────────────────────────
    def lines(self) -> list[ReceiptLine]:
        """Every line, newest first."""
        found = [*self._action_lines(), *self._step_lines()]
        return sorted(found, key=lambda line: (line.at, line.id), reverse=True)

    def view(
        self, keep: Callable[[int | None], bool], place: str | None, how: str | None
    ) -> tuple[dict[str, int], dict[str, int], list[tuple[date, list[ReceiptLine]]]]:
        """Per place what was put away and not put back, in all and since the start of yesterday;
        and the lines kept for the area in view and ``how``, by day, narrowed to ``place``
        (ACT-009)."""
        lines = [line for line in self.lines() if keep(line.scope_id) and how in (None, line.how)]
        counts: dict[str, int] = dict.fromkeys(PLACES, 0)
        for line in lines:
            if line.place in counts and line.undo != DONE:
                counts[line.place] += line.count
        since = start_of_yesterday(self.instance.clock())
        recent = per_place(
            (m.action, line.place)
            for line in lines
            if line.place is not None
            for m in line.members
            if m.current.state is State.APPLIED and m.at >= since and m.action.actor == ASSISTANT
        )
        days: dict[date, list[ReceiptLine]] = {}
        for line in lines:
            if place in (None, line.place):
                days.setdefault(line.at.date(), []).append(line)
        return counts, recent, list(days.items())

    def line(self, line_id: str) -> ReceiptLine:
        found = next((line for line in self.lines() if line.id == line_id), None)
        if found is None:
            raise ActionRefused("there is no such line")
        return found

    def _action_lines(self) -> list[ReceiptLine]:
        with self.instance.store.session() as session:
            actions = session.actions(states=[State.APPLIED, State.UNDONE], limit=LIMIT)
            titles = {
                a.item_id: (item.title if (item := session.get_item(a.item_id)) else "")
                for a in actions
                if a.item_id is not None
            }
        titles_of = {
            a.id: (titles[a.item_id] if a.item_id is not None else "") or self._named(a)
            for a in actions
        }
        again = {a.restores: a for a in actions if a.restores is not None}

        def current(action: Action) -> Action:
            while action.id in again:
                action = again[action.id]
            return action

        groups: dict[tuple[str, int, int, bool] | int, list[Action]] = {}
        for action in sorted(actions, key=lambda a: a.id):
            tool = self.assistant.tools.get(action.tool)
            if action.actor.startswith("user:") or action.restores is not None:
                continue
            if tool is None:
                continue
            key = (
                (action.tool, action.scope_id, action.job_run_id, _fetched(action))
                if action.job_run_id is not None
                else action.id
            )
            groups.setdefault(key, []).append(action)
        lines: list[ReceiptLine] = []
        for group in groups.values():
            first = group[0]
            tool = self.assistant.tool(first.tool)
            members = tuple(Member(a, current(a), titles_of[a.id]) for a in group)
            fetched = _fetched(first)
            if not tool.undoable:
                undo = NEVER
            elif any(m.current.state is State.APPLIED for m in members):
                undo = CAN
            else:
                undo = DONE
            lines.append(
                ReceiptLine(
                    f"a{first.id}",
                    max(m.at for m in members),
                    tool.place.value if tool.place else None,
                    first.scope_id,
                    ASKED if first.decided_by is not None else OWN,
                    BANK_FETCH if fetched else tool.name_code,
                    tuple(m.title for m in members[:1] if m.title),
                    len(group),
                    first.reason,
                    undo,
                    _error(members),
                    members,
                    sum(_payments(a) for a in group) if fetched else None,
                )
            )
        return lines

    def _named(self, action: Action) -> str:
        """What an action without an item is about: its bank, its file, or what its tool names."""
        if _fetched(action):
            return fetches.bank_of(str(action.inputs["filename"]))
        facts = self.assistant.describe(action)
        return next((facts[name] for name in NAMES if facts.get(name)), "")

    def _step_lines(self) -> list[ReceiptLine]:
        """A step down after put backs is a line (AUT-007)."""
        with self.instance.store.session() as session:
            events = session.list_events(0, LIMIT, kind=STEPPED_DOWN)
        lines: list[ReceiptLine] = []
        for event in events:
            name, _, area = (event.subject or "").partition("@")
            tool = self.assistant.tools.get(name)
            lines.append(
                ReceiptLine(
                    f"s{event.id}",
                    event.at,
                    tool.place.value if tool and tool.place else None,
                    int(area) if area else None,
                    OWN,
                    STEPPED_DOWN,
                    (tool.name_code if tool else name,),
                    1,
                    "",
                    NEVER,
                    None,
                )
            )
        return lines

    # ── Put it back, and back again (ACT-011, ACT-012) ──────────────────────
    def put_back(self, by: str, line_id: str) -> None:
        line = self.line(line_id)
        if line.undo != CAN:
            raise ActionRefused("there is nothing to put back")
        ids = [m.current.id for m in line.members if m.current.state is State.APPLIED]
        self.assistant.put_back(by, ids)

    def undo(self, by: str, line_id: str) -> None:
        line = self.line(line_id)
        if line.undo != DONE:
            raise ActionRefused("this line is not put back")
        ids = [m.current.id for m in line.members if m.current.state is State.UNDONE]
        self.assistant.restore(by, ids)
