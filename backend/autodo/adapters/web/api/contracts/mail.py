"""Mail (screens.md 4): four folders, a mail opened, read and put away. No compose, no send."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model
from autodo.adapters.web.api.contracts._common import Block, EventLine, Webmail, WhereAndWhy
from autodo.adapters.web.api.contracts.today import Card

Folder = Literal["needs_you", "for_reading", "waiting", "put_away"]


class MailQuery(Model):
    area: int | None = None
    folder: Folder = "needs_you"


class MailRow(Model):
    id: str
    area: int | None
    sender: str
    at: datetime
    subject: str
    summary: str
    on_today: bool
    """It has a card on Today now."""
    on_today_from: date | None = None
    """No card on Today yet: the day its todo comes there (MTR-045)."""
    sent: bool = False
    """A mail the person sent: ``sender`` names its recipient (MTR-039)."""


class Counts(Model):
    needs_you: int
    for_reading: int
    waiting: int
    put_away: int


class MailList(Model):
    counts: Counts
    rows: list[MailRow]
    noise: int
    """Newsletters and other noise put away, only counted; the sentence links to the receipt."""


class Waits(Model):
    """A sent mail that waits for an answer (MTR-039)."""

    since: datetime
    ask: str | None
    """What it asks, in a short phrase from ``mail.awaits_reply``."""
    follow_up_days: int | None
    """After how many days without an answer a follow-up todo comes; ``None``: off."""


Ended = Literal["answered", "not_needed"]


class EndWait(Model):
    """They answered, or no answer needed (MTR-039)."""

    ended: Ended


class Attachment(Model):
    name: str
    paper: str | None
    """The paper it became in Papers."""


NoTodo = Literal["nothing", "not_found", "unread", "off"]
"""It asks nothing; it seems to need the user but no todo was found; what it asks is not read
(yet); or todos from mail are off in its area."""


class MailDetail(Model):
    row: MailRow
    folder: Folder
    address: str
    """The reply address: a reply starts in the person's own mail app (``mailto:``, D5)."""
    subject: str
    """The reply's subject, ``Re: <subject>``."""
    in_short: str | None
    """The gist; ``None`` when triage gave none (MTR-022.b)."""
    todos: list[Card]
    """The cards of the open todos that follow it up, shown on the mail (MTR-030.a)."""
    events: list[EventLine]
    """The events that follow it up: planned, Maybe or cancelled, by date (MTR-043.a)."""
    questions: list[Card]
    """The question cards on Today about it, answered on the mail (BRF-025, MTR-035)."""
    asks_kind: bool
    """Its card asks which kind of mail it is; ``mail.kind`` answers it (MTR-030.b)."""
    body: list[Block]
    """The mail for reading, never HTML (MIN-014)."""
    webmail: Webmail | None
    """Where the mail opens on the web, when its mailbox names a web mail (MTR-026)."""
    attachments: list[Attachment]
    where: WhereAndWhy | None
    can_put_away: bool
    """``False`` while the mail has a card: that happens on the card."""
    can_make_todo: bool
    """No open or done todo and no question: ``Make a todo from this`` is offered (MTR-033)."""
    no_todo: NoTodo
    """Why it has no todo, told where one can be made (MTR-053)."""
    waits: Waits | None = None
    """It waits for an answer: They answered and No answer needed are offered (MTR-039)."""


Kind = Literal["action", "fyi", "noise"]
"""The answers to ``Which kind of mail is this?``: something to do, for reading, nothing."""


class MailKind(Model):
    """The answer to a mail's review question; it corrects the category (MTR-030.b, MTR-008)."""

    kind: Kind


class MadeTodo(Model):
    """A todo made from a mail on request (MTR-033); sent back as is to undo it."""

    action: int
    """The ``todo.create`` action in the action log."""
    was: str | None
    """The mail's category before."""
    events: list[int]
    """The actions that put its events on the Calendar."""


class AlwaysAway(Model):
    """A mail put away for good as noise (MTR-044, MTR-047); sent back as is to undo it."""

    was: str | None
    """The mail's category before; ``None`` when it asked which kind of mail it is."""
    before: list[int]
    """The mail's actions before the press; the newer ones are the press's own."""
    had_example: bool
    """Whether the mail was an example before; if not, Undo forgets the one the press stored."""
    review: str | None = None
    """Why it needed review before (MTR-047)."""
    reason: str | None = None
    """The reason it showed then."""


class Answered(Model):
    """What a mail's question became."""

    undo: AlwaysAway | None = None
    """Only after ``noise``: what ``mail.always_away_undo`` takes to undo it (MTR-047)."""


class MoveArea(Model):
    """Move a mail to another area, with its open todos and papers (MTR-028, SCP-016)."""

    area: int
    back: bool = False
    """Undo a move: no correction is recorded."""


class MovedArea(Model):
    came_from_area: int
    """The area it was in, to move it back with ``back``."""


class MailIds(Model):
    """The mails to put away or take back at once (MTR-042): the ones the list showed."""

    mails: list[str]


class PutAway(Model):
    put_away: list[str]
    """The mails that were put away; a mail that was not for reading is skipped."""


ENDPOINTS = [
    Endpoint("mail.put_all_away", "POST", "/mail/put-away", PutAway, body=MailIds),
    Endpoint("mail.take_all_back", "POST", "/mail/take-back", Done, body=MailIds),
    Endpoint("mail.list", "GET", "/mail", MailList, query=MailQuery),
    Endpoint("mail.get", "GET", "/mail/{mail}", MailDetail),
    Endpoint("mail.put_away", "POST", "/mail/{mail}/put-away", Done),
    Endpoint("mail.undo", "POST", "/mail/{mail}/undo", Done),
    Endpoint("mail.move", "PUT", "/mail/{mail}/area", MovedArea, body=MoveArea),
    Endpoint("mail.kind", "PUT", "/mail/{mail}/kind", Answered, body=MailKind),
    Endpoint("mail.make_todo", "POST", "/mail/{mail}/todo", MadeTodo),
    Endpoint("mail.unmake_todo", "POST", "/mail/{mail}/todo/undo", Done, body=MadeTodo),
    Endpoint("mail.always_away", "POST", "/mail/{mail}/always-away", AlwaysAway),
    Endpoint(
        "mail.always_away_undo", "POST", "/mail/{mail}/always-away/undo", Done, body=AlwaysAway
    ),
    Endpoint("mail.end_wait", "PUT", "/mail/{mail}/wait", Done, body=EndWait),
    Endpoint("mail.wait_undo", "POST", "/mail/{mail}/wait/undo", Done),
]
