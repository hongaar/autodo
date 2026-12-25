"""The receipt: one timeline of what autodo did, with Put it back (ACT-009 to ACT-012).

A query over the action log and the job runs (design D5). Lines are data and codes; the
frontend writes the sentences (ADR 0018).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import TYPE_CHECKING

from autodo.assistant import GONE, STEPPED_DOWN, UNDO_FAILED
from autodo.core.generations import PUBLISHED
from autodo.core.mail import triage
from autodo.core.scheduler import SYNC_JOB
from autodo.ports.assistant import ASSISTANT, Action, State
from autodo.ports.jobs import JobStatus
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.instance import Instance

BACKUP = "backup"
"""The name code of a ``sync`` run that made a backup."""
OWN, ASKED = "own", "asked"
CAN, DONE, NEVER = "can", "done", "never"
LIMIT = 5000
PLACES = ("mail", "papers", "money")
ON_A_MAIL = (triage.MARK_READ, triage.LABEL, triage.MOVE)


def start_of_yesterday(now: datetime) -> datetime:
    return datetime.combine(now.date() - timedelta(days=1), time(), now.tzinfo)


def per_place(applied: Iterable[tuple[Action, str]]) -> dict[str, int]:
    """How much the actions did in each place: under Mail the mails they touched, each once and
    without the todos made from them, and elsewhere every action (ACT-020, BRF-014)."""
    counts: dict[str, int] = dict.fromkeys(PLACES, 0)
    mails: set[int | None] = set()
    for action, place in applied:
        if place != "mail":
            counts[place] += 1
        elif action.tool in ON_A_MAIL:
            mails.add(action.item_id)
    return {**counts, "mail": len(mails)}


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
    """The tool's name code, ``backup``, or ``stepped_down``."""
    titles: tuple[str, ...]
    count: int
    reason: str
    undo: str
    """``can`` (Put it back), ``done`` (put back) or ``never`` (nothing to put back)."""
    error: str | None
    """``put_back_failed`` or ``gone`` when the last press on the line did not work."""
    members: tuple[Member, ...] = ()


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
        found = [*self._action_lines(), *self._job_lines(), *self._step_lines()]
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
            if m.current.state is State.APPLIED and m.at >= since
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
        again = {a.restores: a for a in actions if a.restores is not None}

        def current(action: Action) -> Action:
            while action.id in again:
                action = again[action.id]
            return action

        groups: dict[tuple[str, int, int] | int, list[Action]] = {}
        for action in sorted(actions, key=lambda a: a.id):
            tool = self.assistant.tools.get(action.tool)
            if action.actor != ASSISTANT or action.restores is not None:
                continue
            if tool is None or not tool.kind_of_action:
                continue
            key = (
                (action.tool, action.scope_id, action.job_run_id)
                if action.job_run_id is not None
                else action.id
            )
            groups.setdefault(key, []).append(action)
        lines: list[ReceiptLine] = []
        for group in groups.values():
            first = group[0]
            tool = self.assistant.tool(first.tool)
            members = tuple(
                Member(a, current(a), titles.get(a.item_id, "") if a.item_id else "") for a in group
            )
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
                    tool.name_code,
                    tuple(m.title for m in members[:1] if m.title),
                    len(group),
                    first.reason,
                    undo,
                    _error(members),
                    members,
                )
            )
        return lines

    def _job_lines(self) -> list[ReceiptLine]:
        """Each run that made a backup; one that found nothing changed is no line (ACT-009.d)."""
        with self.instance.store.session() as session:
            runs = session.list_job_runs()
        return [
            ReceiptLine(
                f"j{run.id}",
                run.finished_at or run.started_at,
                None,
                None,
                OWN,
                BACKUP,
                (),
                1,
                "",
                NEVER,
                None,
            )
            for run in runs
            if run.job == SYNC_JOB
            and run.status is JobStatus.SUCCEEDED
            and run.message.startswith(PUBLISHED)
        ]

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
