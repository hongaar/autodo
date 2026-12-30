"""Today: everything that waits for the person, the weather word, the outlook and Put away
(assistant/briefing BRF-006 to BRF-015, change ``redesign-today``).

The rules (headline, order, when a put-off card is back) are in :mod:`autodo.core.assistant.today`.
This service gathers cards from the services that already hold them, and maps each press on a
card to what already exists: a todo's state, a question's answer, a proposal's approval, a link's
confirmation (design D4). Every press is recorded with the user as actor and can be undone.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any, Protocol

from autodo.assistant import ActionRefused as AssistantRefused
from autodo.core import health as health_rules
from autodo.core import reasons as rs
from autodo.core.assistant import today as rules
from autodo.core.assistant.links import PROPOSED
from autodo.core.assistant.today import Answer, Card, Place, Proposal, Until, Weather
from autodo.core.generations import SYNC_MAX_AGE
from autodo.core.generations import warnings as job_warnings
from autodo.core.health import HealthReport, Status
from autodo.core.ledger.interest import PAYMENT
from autodo.core.llm.gateway import Answered, GatewayError
from autodo.core.mail.offers import named_site, same_site, step_actions
from autodo.core.mail.reading import site
from autodo.core.mail.triage import LABEL, MAIL_EXTRACT_ACTIONS, MARK_READ, MOVE
from autodo.core.memory.update import PATTERNS
from autodo.core.reconciliation import PAYS
from autodo.core.todos import words as wd
from autodo.core.todos.how import TODO_HOW, how_input
from autodo.core.todos.rules import NOT_NEEDED, NOT_WANTED, TodoRejected, check_details, comes_up
from autodo.core.tuning import address
from autodo.find import sender_name
from autodo.interest import INTEREST, standings
from autodo.mail import SWEEP_JOB, AreaAnswer
from autodo.ports.assistant import ASSISTANT, State
from autodo.ports.events import Event, EventState
from autodo.ports.todos import ActionKind, CardDetails, StepAction, Todo, TodoState
from autodo.receipt import per_place, start_of_yesterday
from autodo.scopes import MEMORY_CHANGE
from autodo.todos import ActionRefused as TodoGone
from autodo.todos import Choice

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.assistant import ActionView
    from autodo.instance import Instance

LATER, DONE, ANSWER, DROP, SKIP = "later", "done", "answer", "drop", "skip"
YES, NO, NOT_NOW = "yes", "no", "not_now"
PLACES: dict[str, Place] = {"mail": "mail", "document": "papers", "transaction": "money"}
"""The place an item of a kind lives in, for a card's sources."""
MAIL_REVIEW = 200
"""Mails that need review considered at most."""
MAIL_STEPS = "mailsteps"
"""The card of a mail's proposed mailbox steps (BRF-022)."""
STEP_ORDER = (MOVE, MARK_READ, LABEL)
"""A mail's mailbox steps, the one its card asks about first (BRF-022)."""


class CardGone(Exception):
    """The card's thing is gone or no longer waits (design D3: the frontend refreshes)."""


class PressRefused(Exception):
    """This press does not fit this card. The message is for the log, not the person."""


class View(Protocol):
    """The area in view: which scopes are in it, and the area of a scope (API-005)."""

    def keeps(self, scope_id: int | None) -> bool: ...
    def area_of(self, scope_id: int | None) -> int | None: ...


@dataclass(frozen=True, slots=True)
class Everywhere:
    """All areas, each scope its own area: for callers without an area filter."""

    def keeps(self, scope_id: int | None) -> bool:
        return True

    def area_of(self, scope_id: int | None) -> int | None:
        return scope_id


@dataclass(frozen=True, slots=True)
class Coming:
    """One line of the outlook (BRF-013)."""

    day: date
    title: str
    kind: str
    """``todo``, ``deadline``, ``vat`` or ``event``."""
    area: int | None
    what: str | None = None
    """For a deadline: what is due ("Inspection due"); for the VAT return: the period's key
    (``2026-Q4``, ``2026-11`` or ``2026``)."""
    key: str | None = None
    """For a deadline: its fact's key, by which the frontend names a well-known one."""
    item_id: int | None = None
    vat_minor: int | None = None
    """For the VAT return: the VAT of the period so far, in cents."""
    link: tuple[Place, int, str] | None = None
    """The mail or paper it comes from, which its words link to (BRF-013)."""


@dataclass(frozen=True, slots=True)
class PutAway:
    """What autodo applied since the start of yesterday, per place (BRF-014)."""

    mail: int = 0
    papers: int = 0
    money: int = 0
    noise: int = 0


@dataclass(frozen=True, slots=True)
class Report:
    today: date
    weather: Weather
    without_fog: Weather | None
    cards: list[Card]
    outlook: list[Coming]
    outlook_more: int
    put_away: PutAway
    events: list[Event]
    """Today's events (BRF-020)."""


@dataclass(frozen=True, slots=True)
class Offer:
    """One button on a step of an opened card (BRF-026)."""

    kind: ActionKind
    value: str
    """The address, the value to copy, the number, the mail address, or the paper's item."""
    label: str
    """What the button names: the site, the value, or the paper's title."""
    came_from: str | None = None
    """The sender's site, when a link goes to another one."""


@dataclass(frozen=True, slots=True)
class Step:
    text: str
    offers: tuple[Offer, ...] = ()


@dataclass(frozen=True, slots=True)
class Opened:
    """An opened card's details (BRF-012, TDO-011)."""

    body: str | None = None
    facts: tuple[tuple[str, str], ...] = ()
    steps: tuple[Step, ...] = ()
    link: str | None = None
    link_label: str | None = None
    copy: tuple[tuple[str, str], ...] = ()
    draft: str | None = None
    draft_to: str | None = None
    draft_subject: str = ""
    sources: tuple[tuple[Place, int, str], ...] = ()


@dataclass(frozen=True, slots=True)
class Choices:
    """What ``Improve this`` offers on the card of a todo made from mail (BRF-029)."""

    sender: str
    """The address of the mail it was made from."""


MUTE, FORGET = "mute", "forget"
CHANGES = (MUTE, FORGET)
"""The choice of BRF-029, and ``forget`` to take back the line it added."""


Health = Callable[[bool], HealthReport | None]
"""The health report: a cached one, or a fresh one with ``True`` (HLT-012)."""


FIXED_IN_CONNECTIONS = (
    "mail:",
    "model:",
    "newest",
    "check:cloud-storage",
    "job:sync",
    f"job:{SWEEP_JOB}",
    "job:bank-fetch",
)
"""Problems fixed in Connections: mailboxes, models, and the sync (JOB-004.b)."""


def _no_health(_fresh: bool) -> HealthReport | None:
    return None


def _was(was: AreaAnswer) -> dict[str, Any]:
    """What undoes an answer of which area a mail is for (MTR-035)."""
    return {"area": was.scope_id, "placed_by": was.placed_by, "mark": was.mark}


class TodayService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    # ── reading ────────────────────────────────────────────────────────────
    def report(self, view: View | None = None, health: Health = _no_health) -> Report:
        """Everything Today shows for the area in view, in one read (BRF-006)."""
        view = view or Everywhere()
        now = self.instance.clock()
        today = now.date()
        found = self.cards(view, health(False))
        weather, without = rules.headline(found, today, self._dues(view, today))
        coming = self.outlook(view)
        return Report(
            today,
            weather,
            without,
            found,
            coming[: rules.OUTLOOK_MAX],
            max(0, len(coming) - rules.OUTLOOK_MAX),
            self.put_away(view),
            self.events_today(view),
        )

    def cards(
        self, view: View | None = None, report: HealthReport | None = None, only_view: bool = True
    ) -> list[Card]:
        """The cards that wait, most urgent first (BRF-008, BRF-009)."""
        view = view or Everywhere()
        instance = self.instance
        now = instance.clock()
        with instance.store.session() as session:
            hidden = {
                p.card
                for p in session.card_presses()
                if p.press == LATER and p.until is not None and p.until > now
            }
        found: list[tuple[int | None, Card]] = []
        found += self._todo_cards(view)
        found += self._question_cards(view)
        found += self._action_cards(view)
        found += self._link_cards(view)
        found += self._subject_cards(view)
        found += self._mail_cards(view)
        found += self._area_cards(view)
        found += self._interest_cards(view)
        kept = [
            card
            for scope_id, card in found
            if card.id not in hidden and (not only_view or view.keeps(scope_id))
        ]
        kept += self._problem_cards(report)
        return rules.order(kept)

    def card(self, card_id: str, health: Health = _no_health) -> Card:
        """One card, whatever the area in view; :class:`CardGone` when it no longer waits."""
        for card in self.cards(Everywhere(), health(False), only_view=False):
            if card.id == card_id:
                return card
        kind, _, key = card_id.partition(":")
        if kind == "todo" and key.isdigit():
            return self._later_card(int(key))
        raise CardGone(card_id)

    def asking(self, item_id: int) -> list[Card]:
        """The question cards about an item that wait on Today, whatever the area (BRF-025)."""
        return [c for c in self.cards(only_view=False) if c.asks_about(item_id)]

    def _later_card(self, item_id: int) -> Card:
        """An open todo that is not on Today yet, with the day it comes (MTR-045)."""
        todos = self.instance.todos
        try:
            todo = todos.todo(item_id)
        except TodoGone:
            raise CardGone(f"todo:{item_id}") from None
        later = todos.on_today_from(todo)
        if todo.state is not TodoState.OPEN or later is None:
            raise CardGone(f"todo:{item_id}")
        return self._todo_card(Everywhere(), todo, later)

    def _todo_cards(self, view: View) -> list[tuple[int | None, Card]]:
        instance = self.instance
        today = instance.clock().date()
        found: list[tuple[int | None, Card]] = []
        for todo in instance.todos.todos():
            if todo.state is not TodoState.OPEN:
                continue
            up = comes_up(todo)
            if up is not None and up > today:
                continue
            found.append((todo.scope_id, self._todo_card(view, todo)))
        return found

    def _todo_card(self, view: View, todo: Todo, later: date | None = None) -> Card:
        d = todo.details
        choice = self.instance.todos.choice(todo)
        if choice is not None:
            return self._choice_card(view, todo, choice, later)
        own = self.instance.todos.words(todo)
        open_words = d.open_words or (own.open if own else None)
        done_words = d.done_words or (own.done if own else None)
        return Card(
            f"todo:{todo.item_id}",
            "do",
            view.area_of(todo.scope_id),
            todo.title,
            d.why,
            todo.due,
            todo.created_at,
            open_words=open_words,
            done_words=done_words,
            stamp=rules.stamp_for(done_words),
            can_skip=True,
            details={"todo": todo.item_id},
            later=later,
        )

    def _choice_card(self, view: View, todo: Todo, choice: Choice, later: date | None) -> Card:
        """A todo that asks for a choice: two answers, and a link to what it is about (BRF-028)."""
        language = self.instance.language()
        goes_to: tuple[Place, str] | None = None
        if choice.item is not None:
            kind, item_id = choice.item
            goes_to = (
                ("papers", str(item_id)) if kind == "document" else ("money", f"plan-{item_id}")
            )
        return Card(
            f"todo:{todo.item_id}",
            "question",
            view.area_of(todo.scope_id),
            todo.title,
            todo.details.why,
            todo.due,
            todo.created_at,
            open_words=rs.reason(f"todo.look.{choice.look}", language),
            answers=tuple(Answer(a, text) for a, text in wd.answers(choice.kind, language)),
            stamp="noted",
            goes_to=goes_to,
            details={"todo": todo.item_id},
            later=later,
        )

    def _question_cards(self, view: View) -> list[tuple[int | None, Card]]:
        return [
            (
                q.scope_id,
                Card(
                    f"question:{q.id}",
                    "question",
                    view.area_of(q.scope_id),
                    q.text,
                    None,
                    None,
                    q.at,
                    answers=tuple(Answer(a, a) for a in q.answers),
                    stamp="noted",
                    about=frozenset() if q.item_id is None else frozenset({q.item_id}),
                ),
            )
            for q in self.instance.chat.questions()
        ]

    def _action_cards(self, view: View) -> list[tuple[int | None, Card]]:
        assistant = self.instance.assistant
        with self.instance.store.session() as session:
            proposed = session.actions(states=[State.PROPOSED], limit=500)
            steps = [a.id for a in proposed if a.tool in STEP_ORDER]
            mails = session.mails_of_actions(steps)
            context = {i for a in proposed for i in a.context_items}
            items = {i: session.get_item(i) for i in context}
        is_mail = {i for i, item in items.items() if item is not None and item.kind == "mail"}
        from_mail = {
            a.id: next((i for i in a.context_items if i in is_mail), None) for a in proposed
        }
        views = assistant.views(proposed)
        found: list[tuple[int | None, Card]] = []
        grouped: dict[int, list[ActionView]] = {}
        for v in views:
            mail = mails.get(v.action.id)
            if mail is None:
                card_id = f"action:{v.action.id}"
                card = self._action_card(view, card_id, [v], from_mail.get(v.action.id))
                found.append((v.action.scope_id, card))
            else:
                grouped.setdefault(mail, []).append(v)
        for mail, group in grouped.items():
            lead = min(group, key=lambda v: STEP_ORDER.index(v.action.tool))
            card_id = f"{MAIL_STEPS}:{mail}" if len(group) > 1 else f"action:{lead.action.id}"
            steps_of = [lead, *(v for v in group if v is not lead)]
            found.append((lead.action.scope_id, self._action_card(view, card_id, steps_of, mail)))
        return found

    def _action_card(
        self, view: View, card_id: str, group: Sequence[ActionView], mail: int | None
    ) -> Card:
        """The card of one proposed action, or of a mail's steps with the one it names first."""
        v = group[0]
        about = {i for g in group for i in g.action.context_items}
        about |= {i for g in group for i in rules.items_named(g.action.inputs)}
        learned = v.action.tool == MEMORY_CHANGE and v.facts.get("case") in PATTERNS
        return Card(
            card_id,
            "question",
            view.area_of(v.action.scope_id),
            v.code,
            v.action.reason or None,
            None,
            v.action.created_at,
            answers=(Answer(YES), Answer(NOT_NOW if learned else NO)),
            can_drop=not learned,
            stamp="noted",
            proposal=Proposal(v.code, v.facts),
            goes_to=None if mail is None else ("mail", str(mail)),
            about=frozenset(about if mail is None else about | {mail}),
        )

    def _mail_steps(self, item_id: int) -> list[int]:
        """The proposed mailbox steps of a mail, its card's actions (BRF-022)."""
        with self.instance.store.session() as session:
            ids = session.mail_action_ids(item_id)
            proposed = {a.id: a for a in session.actions(states=[State.PROPOSED], limit=500)}
        return [i for i in ids if i in proposed and proposed[i].tool in STEP_ORDER]

    def _link_cards(self, view: View) -> list[tuple[int | None, Card]]:
        found: list[tuple[int | None, Card]] = []
        with self.instance.store.session() as session:
            for link in session.proposed_links():
                start, end = session.get_item(link.from_item), session.get_item(link.to_item)
                if start is None or end is None or start.deleted_at or end.deleted_at:
                    continue
                found.append(
                    (
                        start.scope_id,
                        Card(
                            f"link:{link.id}",
                            "question",
                            view.area_of(start.scope_id),
                            start.title,
                            None,
                            None,
                            link.created_at,
                            answers=(Answer(YES), Answer(NO)),
                            stamp="noted",
                            asks=rules.Ask("belongs_with", start.title, end.title),
                            about=frozenset({start.id, end.id}),
                        ),
                    )
                )
        return found

    def _subject_cards(self, view: View) -> list[tuple[int | None, Card]]:
        found: list[tuple[int | None, Card]] = []
        with self.instance.store.session() as session:
            subjects = session.subjects()
        by_id = {s.item_id: s for s in subjects}
        for s in subjects:
            other = by_id.get(s.possible_duplicate_of or -1)
            if other is None or s.merged_into is not None:
                continue
            found.append(
                (
                    s.scope_id,
                    Card(
                        f"subject:{s.item_id}",
                        "question",
                        view.area_of(s.scope_id),
                        s.name,
                        None,
                        None,
                        s.created_at,
                        answers=(Answer(YES), Answer(NO)),
                        stamp="noted",
                        asks=rules.Ask("same", s.name, other.name),
                    ),
                )
            )
        return found

    def _area_cards(self, view: View) -> list[tuple[int | None, Card]]:
        """Which area is this mail for (MTR-034): every area an answer, the mail's own last."""
        instance = self.instance
        areas = instance.scopes.areas()
        found: list[tuple[int | None, Card]] = []
        for mail, triage in instance.mail.unsure_of_area(MAIL_REVIEW):
            ordered = [a for a in areas if a.id != mail.scope_id]
            ordered += [a for a in areas if a.id == mail.scope_id]
            found.append(
                (
                    mail.scope_id,
                    Card(
                        f"mailarea:{mail.item_id}",
                        "question",
                        view.area_of(mail.scope_id),
                        mail.subject or mail.sender,
                        triage.gist,
                        None,
                        triage.triaged_at or mail.sent_at or instance.clock(),
                        answers=tuple(Answer(str(a.id), a.name) for a in ordered),
                        stamp="noted",
                        asks=rules.Ask("area", sender_name(mail.sender), ""),
                        about=frozenset({mail.item_id}),
                    ),
                )
            )
        return found

    def _interest_cards(self, view: View) -> list[tuple[int | None, Card]]:
        """Whether what a balance has too much is interest, for an account nobody spoke about yet
        at a bank that can add it without a payment (LED-041)."""
        instance = self.instance
        found: list[tuple[int | None, Card]] = []
        with instance.store.session() as session:
            asked = [a for a in session.bank_accounts() if a.interest_in is None]
            stands = standings(session, asked) if asked else {}
        for a in asked:
            if a.id not in stands:
                continue
            connection, now = stands[a.id]
            if (
                now.difference is None
                or not now.fits
                or not instance.banks.adds_interest(connection)
            ):
                continue
            name = a.called or a.last4
            found.append(
                (
                    a.scope_id,
                    Card(
                        f"interest:{a.id}",
                        "question",
                        view.area_of(a.scope_id),
                        name,
                        None,
                        None,
                        connection.last_fetch_at or instance.clock(),
                        answers=(Answer(YES), Answer(NO)),
                        can_drop=False,
                        stamp="noted",
                        asks=rules.Ask(
                            "interest",
                            name,
                            connection.bank,
                            (now.difference.minor, a.currency),
                        ),
                    ),
                )
            )
        return found

    def _mail_cards(self, view: View) -> list[tuple[int | None, Card]]:
        found: list[tuple[int | None, Card]] = []
        with self.instance.store.session() as session:
            for mail in session.mails(None, None, 0, MAIL_REVIEW, category="review"):
                triage = session.triage(mail.item_id)
                if triage is None or triage.state != "done" or triage.review is None:
                    continue
                found.append(
                    (
                        mail.scope_id,
                        Card(
                            f"mail:{mail.item_id}",
                            "do",
                            view.area_of(mail.scope_id),
                            mail.subject or mail.sender,
                            None,
                            None,
                            triage.triaged_at or mail.sent_at or self.instance.clock(),
                            can_drop=False,
                            goes_to=("mail", str(mail.item_id)),
                        ),
                    )
                )
        return found

    def _problem_cards(self, report: HealthReport | None) -> list[Card]:
        """Problems are fog, each cause once (BRF-015, JOB-006, HLT-013)."""
        instance = self.instance
        now = instance.clock()
        found: list[Card] = []

        def problem(key: str, cause: rules.Cause, since: datetime | None) -> Card:
            return Card(
                f"problem:{key}",
                "do",
                None,
                cause.name,
                None,
                None,
                since or now,
                problem=True,
                stamp="fixed",
                can_later=False,
                can_drop=False,
                fix="connections" if key.startswith(FIXED_IN_CONNECTIONS) else "installation",
                since=since,
                cause=cause,
            )

        mailboxes = instance.mail.unreachable()
        for c in mailboxes:
            found.append(
                problem(
                    f"mail:{c.id}",
                    rules.Cause("mailbox", c.user),
                    c.last_success_at or c.last_attempt_at,
                )
            )
        for m in instance.llm.services():
            if instance.llm.here(m) and m.last_test_ok is False:
                found.append(problem(f"model:{m.id}", rules.Cause("model", m.name), m.last_test_at))
        histories = instance.histories()
        warnings = [
            w
            for w in job_warnings(histories, now, instance.cloud.connected())
            if w.kind == "job" and not (mailboxes and w.job == SWEEP_JOB)
        ]  # a failed sweep with a mailbox that refuses is one cause, shown as the mailbox
        for w in warnings:
            latest = histories[w.job].latest
            since = None if latest is None else latest.finished_at or latest.started_at
            found.append(problem(f"job:{w.job}", rules.Cause("job", w.job), since))
        for p in instance.paper_copy.problems():  # ARC-035.b, ARC-037.a
            found.append(
                problem(f"copy:{p.kind}:{p.name}", rules.Cause(p.kind, p.name, p.until), p.at)
            )
        newest = self._newest_too_old(now)
        if newest is not None:
            at, machine = newest
            found.append(problem("newest", rules.Cause("newest", machine), at))
        if report is not None:
            # No cloud storage at all is a choice made in First run, not fog.
            skip = {"jobs"} if instance.cloud.connected() else {"jobs", "cloud-storage"}
            for r in health_rules.unlisted(report.results, warnings):
                if r.status is Status.FAIL and r.name not in skip:
                    found.append(
                        problem(f"check:{r.name}", rules.Cause("check", r.name), report.ran_at)
                    )
        return found

    def _newest_too_old(self, now: datetime) -> tuple[datetime, str] | None:
        """On a reader: the newest generation in the cloud folder, when older than 48 hours
        (STO-012.c). Unknown until the first lease step is in: Today does not wait for it."""
        instance = self.instance
        if not instance.cloud.connected() or instance.sharing.holds_lease_if_known() is not False:
            return None
        newest = instance.sharing.newest()
        return newest if newest is not None and now - newest[0] > SYNC_MAX_AGE else None

    def _dues(self, view: View, today: date) -> list[date]:
        """Due dates of open todos and of deadlines without a todo, in view (BRF-007)."""
        instance = self.instance
        dues = [
            t.due
            for t in instance.todos.todos()
            if t.state is TodoState.OPEN and t.due is not None and view.keeps(t.scope_id)
        ]
        with_todo = instance.deadlines.open_todos()
        dues += [
            d.due
            for d in instance.deadlines.deadlines()
            if d.fact_id not in with_todo and view.keeps(d.scope_id)
        ]
        return [d for d in dues if d >= today]

    def outlook(self, view: View | None = None) -> list[Coming]:
        """What is coming in the next 14 days that is not a card yet, by date (BRF-013)."""
        view = view or Everywhere()
        today = self.instance.clock().date()
        last = today + timedelta(days=rules.OUTLOOK_DAYS)
        later = {
            t.item_id
            for t in self.instance.todos.todos()
            if (up := comes_up(t)) is not None and up > today
        }
        found = [c for c in self._todos_due(view, today, last) if c.item_id in later]
        found += self._deadlines(view, today, last)
        found += self._vat(view, today, last)
        found += self._events(view, today + timedelta(days=1), last)
        return sorted(found, key=lambda c: (c.day, c.title))

    def due(self, view: View, first: date, last: date) -> list[Coming]:
        """What is due from ``first`` to ``last``: open todos, deadlines without a todo and the
        ends of VAT periods, by date (EVT-011)."""
        found = self._todos_due(view, first, last)
        found += self._deadlines(view, first, last)
        found += self._vat(view, first, last)
        return sorted(found, key=lambda c: (c.day, c.title))

    def _todos_due(self, view: View, first: date, last: date) -> list[Coming]:
        return [
            Coming(
                t.due,
                t.title,
                "todo",
                view.area_of(t.scope_id),
                item_id=t.item_id,
                link=self._link_of_todo(t.item_id),
            )
            for t in self.instance.todos.todos()
            if t.state is TodoState.OPEN
            and t.due is not None
            and first <= t.due <= last
            and view.keeps(t.scope_id)
        ]

    def _deadlines(self, view: View, first: date, last: date) -> list[Coming]:
        deadlines = self.instance.deadlines
        with_todo = deadlines.open_todos()
        return [
            Coming(
                d.due,
                d.subject_name,
                "deadline",
                view.area_of(d.scope_id),
                what=d.label,
                key=d.key,
                item_id=d.subject_id,
                link=self._link_of_item(d.source_item),
            )
            for d in deadlines.deadlines()
            if d.fact_id not in with_todo and first <= d.due <= last and view.keeps(d.scope_id)
        ]

    def _events(self, view: View, first: date, last: date) -> list[Coming]:
        """Planned events in the outlook (BRF-013.c); a stay under way is not coming (EVT-013)."""
        found = self.instance.events.between(first, last, [EventState.PLANNED])
        return [
            Coming(
                e.when.day,
                e.title,
                "event",
                view.area_of(e.scope_id),
                item_id=e.item_id,
                link=self._link_of_event(e.item_id),
            )
            for e in found
            if view.keeps(e.scope_id) and e.when.day >= first
        ]

    def events_today(self, view: View | None = None) -> list[Event]:
        """Today's planned events and Maybes in view, all-day first, then by start (BRF-020)."""
        view = view or Everywhere()
        today = self.instance.clock().date()
        shown = [EventState.PLANNED, EventState.PROPOSED]
        found = self.instance.events.between(today, today, shown)
        return [e for e in found if view.keeps(e.scope_id)]

    def _link_of_event(self, event_id: int) -> tuple[Place, int, str] | None:
        for item_id in self.instance.events.sources(event_id):
            link = self._link_of_item(item_id)
            if link is not None:
                return link
        return None

    def _link_of_todo(self, todo_id: int) -> tuple[Place, int, str] | None:
        """The first mail, paper or payment a todo follows up."""
        for followed in self.instance.todos.view(todo_id).followed:
            place = PLACES.get(followed.item.kind)
            if place is not None:
                return place, followed.item.id, followed.item.title
        return None

    def _link_of_item(self, item_id: int | None) -> tuple[Place, int, str] | None:
        if item_id is None:
            return None
        with self.instance.store.session() as session:
            item = session.get_item(item_id)
        if item is None or item.deleted_at is not None:
            return None
        place = PLACES.get(item.kind)
        return None if place is None else (place, item.id, item.title)

    def _vat(self, view: View, first: date, last: date) -> list[Coming]:
        vat = self.instance.vat
        found: list[Coming] = []
        for filer in vat.filers():
            if not view.keeps(filer.scope.id):
                continue
            period = vat.period(filer, None)
            if not first <= period.end <= last:
                continue
            prepared = vat.prepare(filer.scope.id, period.key)
            total = prepared.result["5g"].vat_whole
            found.append(
                Coming(
                    period.end,
                    filer.scope.name,
                    "vat",
                    view.area_of(filer.scope.id),
                    what=period.key,
                    vat_minor=None if total is None else total * 100,
                )
            )
        return found

    def put_away(self, view: View | None = None) -> PutAway:
        """What autodo applied since the start of yesterday and is not put back, per place,
        and the mails it found that did not need the person (BRF-014)."""
        view = view or Everywhere()
        instance = self.instance
        now = instance.clock()
        since = start_of_yesterday(now)
        noise = 0
        tools = instance.assistant.tools
        with instance.store.session() as session:
            applied = session.actions(
                states=[State.APPLIED], actor=ASSISTANT, since=since, limit=10000
            )
            counts = per_place(
                (action, tool.place.value)
                for action in applied
                if (tool := tools.get(action.tool)) is not None
                and tool.place is not None
                and view.keeps(action.scope_id)
            )
            for mail in session.mails(None, None, 0, 10000, category="noise"):
                triage = session.triage(mail.item_id)
                at = None if triage is None else triage.triaged_at
                if at is not None and at >= since and view.keeps(mail.scope_id):
                    noise += 1
        return PutAway(counts["mail"], counts["papers"], counts["money"], noise)

    def opened(self, card: Card) -> Opened:
        """What an opened card shows (BRF-012): its details and the items it came from."""
        todo_id = card.details.get("todo")
        if not isinstance(todo_id, int):
            return Opened()
        view = self.instance.todos.view(todo_id)
        d = view.todo.details
        facts: list[tuple[str, str]] = []
        sources: list[tuple[Place, int, str]] = []
        for followed in view.followed:
            place = PLACES.get(followed.item.kind)
            if place is not None:
                sources.append((place, followed.item.id, followed.item.title))
            if followed.label and followed.value:
                facts.append((followed.label, followed.value))
            elif followed.sender:
                facts.append(("From", sender_name(followed.sender)))
        if view.todo.due is not None:
            facts.append(("Due", view.todo.due.isoformat()))
        mail = next((f.item.id for f in view.followed if f.item.kind == "mail"), None)
        steps = self._steps(d, mail)
        offered = {(o.kind, o.value) for step in steps for o in step.offers}
        link = None if (ActionKind.OPEN, d.link) in offered else d.link
        return Opened(
            d.explanation,
            tuple(facts),
            steps,
            link,
            d.link_label if link else None,
            tuple(c for c in d.copy if (ActionKind.COPY, c[1]) not in offered),
            d.draft,
            d.draft_to,
            view.todo.title,
            tuple(sources),
        )

    def _steps(self, d: CardDetails, mail_id: int | None) -> tuple[Step, ...]:
        """A todo's steps with their buttons (BRF-026); a step without any opens the site it
        names when the mail names it too, also on a todo from before (TDO-015)."""
        instance = self.instance
        with instance.store.session() as session:
            record = None if mail_id is None else session.get_mail(mail_id)
        mail = None if record is None else instance.mail.offers(record)
        papers = [] if record is None else instance.archive.documents_from(record.item_id)

        def offer(a: StepAction) -> Offer | None:
            if a.kind is ActionKind.PAPER:
                paper = next((p for p in papers if p.file_key.startswith(f"{a.value}:")), None)
                return None if paper is None else Offer(a.kind, str(paper.item_id), paper.title)
            if a.kind is not ActionKind.OPEN:
                return Offer(a.kind, a.value, a.value)
            host = site(a.value)
            elsewhere = mail is not None and mail.sender and not same_site(host, mail.sender)
            return Offer(a.kind, a.value, host, mail.sender if mail and elsewhere else None)

        found: list[Step] = []
        for i, text in enumerate(d.steps):
            actions = d.actions[i] if i < len(d.actions) else ()
            if not actions and mail is not None:
                named = named_site(text, mail)
                actions = () if named is None else (named,)
            offers = (offer(a) for a in actions)
            found.append(Step(text, tuple(o for o in offers if o is not None)))
        return tuple(found)

    def writes_how(self, card: Card) -> bool:
        """Whether an opened card's todo has no steps yet, so they are written (TDO-012); one
        that asks for a choice gets them once there is something to do (BRF-028)."""
        todo_id = card.details.get("todo")
        if card.answers or not isinstance(todo_id, int):
            return False
        return not self.instance.todos.todo(todo_id).details.steps

    def write_how(self, card_id: str) -> bool:
        """Steps for a todo without them, from one ``todo.how`` call, kept on the todo
        (TDO-012). ``False`` when they could not be written."""
        card = self.card(card_id)
        todo_id = card.details.get("todo")
        if card.answers or not isinstance(todo_id, int):
            raise PressRefused("only a thing to do has steps")
        instance = self.instance
        view = instance.todos.view(todo_id)
        todo = view.todo
        if todo.details.steps:
            return True
        mail = next((f.item.id for f in view.followed if f.item.kind == "mail"), None)
        summary, offers = (None, None) if mail is None else instance.mail.told_with_links(mail)
        context = instance.scopes.context(
            todo.scope_id, TODO_HOW.context_tokens, TODO_HOW.name
        ).text
        data = how_input(todo.title, todo.due, todo.details.explanation, summary, context)
        try:
            outcome = instance.llm.gateway.call(TODO_HOW.name, data, ASSISTANT)
        except GatewayError:
            return False
        if not isinstance(outcome, Answered):
            return False
        try:
            steps = check_details({"steps": outcome.output.get("steps")}).steps
        except TodoRejected:
            return False
        if not steps:
            return False
        raw = outcome.output["steps"]
        actions = () if offers is None else step_actions(raw, outcome.output.get("actions"), offers)
        instance.todos.set_steps(todo_id, steps, ASSISTANT, actions if any(actions) else ())
        return True

    def choices(self, card: Card) -> Choices | None:
        """What ``Improve this`` offers on a todo's card; else ``None`` (BRF-029)."""
        todo_id = card.details.get("todo")
        if not isinstance(todo_id, int):
            return None
        view = self.instance.todos.view(todo_id)
        sender = next((f.sender for f in view.followed if f.item.kind == "mail" and f.sender), None)
        if view.todo.source != MAIL_EXTRACT_ACTIONS.name or sender is None:
            return None
        return Choices(address(sender))

    def change(self, user: str, card_id: str, what: str, value: str) -> tuple[str, str]:
        """One choice of ``Improve this`` (BRF-029); answers the change that undoes it."""
        if what not in CHANGES:
            raise PressRefused("there is no such choice")
        card = self.card(card_id)
        found = self.choices(card)
        if found is None:
            raise PressRefused("this card has no choices")
        instance = self.instance
        todo = instance.todos.todo(int(card.details["todo"]))  # pyright: ignore[reportArgumentType]
        scope = todo.scope_id
        workload = MAIL_EXTRACT_ACTIONS.name
        if what == FORGET:
            line_id = int(value) if value.isdigit() else -1
            item = instance.scopes.item(line_id)
            if item.kind != "rule" or item.scope_id != scope:
                raise PressRefused("that line is not of this area")
            instance.scopes.delete(user, line_id)
            return FORGET, ""
        line = f"Mail from {found.sender} needs no todo: return no todos for it."
        return FORGET, str(instance.tuning.add_line(user, scope, workload, line))

    # ── presses (BRF-011, design D4) ──────────────────────────────────────
    def _record(
        self, session: SqliteSession, user: str, card: str, press: str, **data: Any
    ) -> None:
        at = self.instance.attribution(f"user:{user}")
        session.set_card_press(card, press, at, data=data or None)

    def _remember(self, user: str, card: str, press: str, **data: Any) -> None:
        with self.instance.store.session() as session:
            self._record(session, user, card, press, **data)

    def done(self, user: str, card_id: str, health: Health = _no_health) -> bool:
        """Done on a card: a todo becomes done; a problem is checked again. ``False`` when the
        problem is still there (BRF-011, BRF-015)."""
        card = self.card(card_id, health)
        kind, _, key = card_id.partition(":")
        if card.problem:
            return self._check_again(user, key, health)
        if kind != "todo":
            raise PressRefused("only a thing to do can be done")
        self.instance.todos.set_state(user, int(key), TodoState.DONE)
        self._remember(user, card_id, DONE)
        return True

    def _check_again(self, user: str, key: str, health: Health) -> bool:
        what, _, name = key.partition(":")
        instance = self.instance
        if what == "copy":  # seen: autodo already put the copy back (ARC-035, ARC-037)
            kind, _, named = name.partition(":")
            instance.paper_copy.dismiss(kind, named)
        elif what == "mail":
            instance.mail.test_connection(user, int(name))
        elif what == "model":
            instance.llm.check_service(user, int(name))
        elif what == "job" and (name == "sync" or instance.holds_lease()):
            # a failed job is checked by running it again; a reader runs only sync (BRF-015.c)
            instance.run_job(name, started_by=f"user:{user}")
        report = health(True)
        return all(c.id != f"problem:{key}" for c in self._problem_cards(report))

    def answer(self, user: str, card_id: str, answer: str) -> None:
        """An answer on a question card (BRF-010, BRF-011, ACT-008, LNK-003, SBJ-006)."""
        card = self.card(card_id)
        if answer not in {a.id for a in card.answers}:
            raise PressRefused("that is not one of the card's answers")
        kind, _, key = card_id.partition(":")
        instance = self.instance
        if kind == "question":
            question = instance.chat.question(int(key))
            instance.chat.pick(user, int(key), answer)
            made: dict[str, Any] = {}
            if question.item_id is not None and wd.cancels(answer):
                made = self._cancel(user, question.item_id)
            self._remember(user, card_id, ANSWER, answer=answer, **made)
        elif kind == "todo":
            self._answer_todo(user, int(key), answer)
        elif kind == "action":
            if answer == YES:
                instance.assistant.approve(user, int(key))
            elif answer == NOT_NOW:
                instance.assistant.dismiss(user, int(key))
            else:
                instance.assistant.reject(user, int(key))
            self._remember(user, card_id, ANSWER, answer=answer)
        elif kind == MAIL_STEPS:
            actions = self._mail_steps(int(key))
            for action_id in actions:
                if answer == YES:
                    instance.assistant.approve(user, action_id)
                else:
                    instance.assistant.reject(user, action_id)
            self._remember(user, card_id, ANSWER, answer=answer, actions=actions)
        elif kind == "link":
            self._answer_link(user, int(key), answer == YES)
        elif kind == "subject":
            self._answer_subject(user, int(key), answer == YES)
        elif kind == "mailarea":
            was = instance.mail.answer_area(user, int(key), int(answer))
            self._remember(user, card_id, ANSWER, answer=answer, **_was(was))
        elif kind == "interest":
            yes = answer == YES
            action = instance.ledger.say_interest(
                user, int(key), None if yes else PAYMENT, INTEREST if yes else None
            )
            self._remember(user, card_id, ANSWER, answer=answer, action=action)
        else:
            raise PressRefused("this card has no answers")

    def _cancel(self, user: str, item_id: int) -> dict[str, Any]:
        """I'll cancel it, on a question about a subscription, leaves a todo for it (SUB-017)."""
        with self.instance.store.session() as session:
            if session.subscription(item_id) is None:
                return {}
        return self.instance.subscriptions.cancel_todo(user, item_id)

    def _answer_todo(self, user: str, todo_id: int, answer: str) -> None:
        """A choice on a todo (BRF-028): keeping finishes it, else it becomes what to do."""
        todos = self.instance.todos
        if answer == wd.TURN:
            was = todos.turn(user, todo_id)
            self._remember(user, f"todo:{todo_id}", ANSWER, answer=answer, was=was)
            return
        todos.set_state(user, todo_id, TodoState.DONE)
        self._remember(user, f"todo:{todo_id}", ANSWER, answer=answer)

    def _answer_link(self, user: str, link_id: int, yes: bool) -> None:
        if yes:
            self.instance.subjects.confirm(user, link_id)
            self._remember(user, f"link:{link_id}", ANSWER, answer=YES)
            return
        with self.instance.store.session() as session:
            link = session.get_link(link_id)
        if link is not None and link.type == PAYS:
            # No on a payment's match with a paper dismisses it for good (REC-003.b).
            action = self.instance.reconciliation.dismiss(user, link_id)
            self._remember(user, f"link:{link_id}", ANSWER, answer=NO, action=action)
            return
        with self.instance.store.session() as session:
            self._record(session, user, f"link:{link_id}", ANSWER, answer=NO)
            session.set_link_state(link_id, "rejected")
            session.add_event(
                self.instance.attribution(f"user:{user}"),
                "link",
                "link.rejected",
                {"link": link_id},
                str(link_id),
            )

    def _answer_subject(self, user: str, subject_id: int, same: bool) -> None:
        subject = self.instance.subjects.subject(subject_id)
        other = subject.possible_duplicate_of
        if same and other is not None:
            self.instance.subjects.merge(user, subject_id, other)
        elif not same:
            self.instance.subjects.not_same(user, subject_id)
        with self.instance.store.session() as session:
            self._record(
                session, user, f"subject:{subject_id}", ANSWER, answer=YES if same else NO, of=other
            )

    def later(self, user: str, card_id: str, until: Until) -> datetime:
        """Tomorrow or Next week: the card is off Today until then (TDO-010, BRF-011.c)."""
        card = self.card(card_id)
        if not card.can_later:
            raise PressRefused("this card cannot be put off")
        kind, _, key = card_id.partition(":")
        if kind == "todo":
            return self.instance.todos.put_off(user, int(key), until)
        at = self.instance.attribution(f"user:{user}")
        when = rules.back_at(at.at, until)
        with self.instance.store.session() as session:
            session.set_card_press(card_id, LATER, at, until=when)
            session.add_event(
                at, "today", "card.later", {"card": card_id, "until": when.date().isoformat()}
            )
        return when

    def not_needed(self, user: str, card_id: str) -> None:
        """Not needed: the todo is closed, and nothing is learned from it (BRF-030)."""
        if not self.card(card_id).can_skip:
            raise PressRefused("this card has something to answer or to fix")
        todo_id = int(card_id.partition(":")[2])
        self.instance.todos.set_state(user, todo_id, TodoState.DISMISSED, NOT_NEEDED)
        self._remember(user, card_id, SKIP)

    def not_for_me(self, user: str, card_id: str) -> None:
        """This isn't for me: a todo is dismissed, a question dismissed, a proposal rejected
        (BRF-011.d, TDO-009)."""
        card = self.card(card_id)
        if not card.can_drop:
            raise PressRefused("this card cannot be dropped")
        kind, _, key = card_id.partition(":")
        if kind == "todo":
            self.instance.todos.set_state(user, int(key), TodoState.DISMISSED, NOT_WANTED)
            self._remember(user, card_id, DROP)
        elif kind == "question":
            self.instance.chat.dismiss(user, int(key))
            self._remember(user, card_id, DROP)
        elif kind == "mailarea":
            was = self.instance.mail.answer_area(user, int(key), None)
            self._remember(user, card_id, DROP, **_was(was))
        elif kind in ("action", MAIL_STEPS, "link", "subject"):
            self.answer(user, card_id, NO)
        else:
            raise PressRefused("this card cannot be dropped")

    def undo(self, user: str, card_id: str) -> None:
        """Undo the last press on a card: the thing and its card are back (BRF-011)."""
        with self.instance.store.session() as session:
            press = session.card_press(card_id)
        if press is None:
            raise CardGone(card_id)
        kind, _, key = card_id.partition(":")
        instance = self.instance
        if press.press == LATER and kind == "todo":
            instance.todos.take_back_put_off(user, int(key))
        elif kind == "todo" and "was" in press.data:
            instance.todos.turn_back(user, int(key), str(press.data["was"]))
        elif kind == "todo":
            instance.todos.set_state(user, int(key), TodoState.OPEN)
        elif kind == "question":
            instance.subscriptions.undo_cancel_todo(user, press.data)
            instance.chat.reopen(user, int(key))
        elif kind == "action" and press.press != LATER:
            self._undo_action(user, int(key))
        elif kind == MAIL_STEPS and press.press != LATER:
            for action_id in reversed(press.data.get("actions", [])):
                self._undo_action(user, int(action_id))
        elif kind == "link" and press.press != LATER and isinstance(press.data.get("action"), int):
            instance.reconciliation.undismiss(user, int(press.data["action"]))
        elif kind == "link" and press.press != LATER:
            with instance.store.session() as session:
                session.set_link_state(int(key), PROPOSED)
        elif kind == "subject" and press.press != LATER:
            self._undo_subject(user, int(key), press.data)
        elif kind == "interest" and press.press != LATER:
            instance.ledger.undo_change(user, int(press.data["action"]))
        elif kind == "mailarea" and press.press != LATER:
            instance.mail.take_back_area(
                user,
                int(key),
                AreaAnswer(
                    int(press.data["area"]), str(press.data["placed_by"]), str(press.data["mark"])
                ),
            )
        with instance.store.session() as session:
            session.remove_card_press(card_id)
            session.add_event(
                instance.attribution(f"user:{user}"), "today", "card.undone", {"card": card_id}
            )

    def _undo_action(self, user: str, action_id: int) -> None:
        assistant = self.instance.assistant
        action = assistant.action(action_id)
        if action.state is State.APPLIED:
            assistant.undo(user, action_id)
            return
        if action.state in (State.REJECTED, State.DISMISSED):
            assistant.reopen(user, action_id)
            return
        raise AssistantRefused("this answer can no longer be undone")

    def _undo_subject(self, user: str, subject_id: int, data: dict[str, Any]) -> None:
        other = data.get("of")
        if data.get("answer") == YES:
            with self.instance.store.session() as session:
                merges = session.actions(
                    tool="subject.merge", states=[State.APPLIED], actor=f"user:{user}", limit=50
                )
            for action in merges:
                if action.inputs.get("subject_id") == subject_id:
                    self.instance.assistant.undo(user, action.id)
                    break
            return
        if isinstance(other, int):
            self.instance.subjects.same_again(user, subject_id, other)
