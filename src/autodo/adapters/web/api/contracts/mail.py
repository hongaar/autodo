"""Mail (screens.md 4): three folders, a mail opened, read and put away. No compose, no send."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model
from autodo.adapters.web.api.contracts._common import WhereAndWhy

Folder = Literal["needs_you", "for_reading", "put_away"]


class MailQuery(Model):
    area: int | None = None
    folder: Folder = "needs_you"


class MailRow(Model):
    id: str
    area: int | None
    sender: str
    at: datetime
    summary: str
    on_today: bool


class Counts(Model):
    needs_you: int
    for_reading: int
    put_away: int


class MailList(Model):
    counts: Counts
    rows: list[MailRow]
    noise: int
    """Newsletters and other noise put away, only counted; the sentence links to the receipt."""


class Attachment(Model):
    name: str
    paper: str | None
    """The paper it became in Papers."""


class Run(Model):
    """Words, or a link's own words with its address."""

    text: str
    href: str | None = None


class Block(Model):
    """One block of a mail for reading (MIN-014): shown as text, never as HTML."""

    kind: Literal["heading", "paragraph", "item", "quote", "pair"]
    runs: list[Run]
    label: str = ""
    """The label of a ``pair``; its runs are the value."""


class Webmail(Model):
    """Where the mail opens on the web (MTR-026)."""

    name: Literal["Proton Mail", "Gmail"]
    url: str


class MailDetail(Model):
    row: MailRow
    folder: Folder
    address: str
    """The reply address: a reply starts in the person's own mail app (``mailto:``, D5)."""
    subject: str
    """The reply's subject, ``Re: <subject>``."""
    in_short: str | None
    """The gist; ``None`` when triage gave none (MTR-022.b)."""
    card: str | None
    """The title of its card on Today."""
    card_id: str | None
    """The id of its todo's card, which ``Go to todo`` opens on Today (MTR-024.b); ``None``
    when its card asks which kind of mail it is."""
    body: list[Block]
    """The mail for reading, never HTML (MIN-014)."""
    webmail: Webmail | None
    """Where the mail opens on the web, when its mailbox names a web mail (MTR-026)."""
    attachments: list[Attachment]
    where: WhereAndWhy | None
    can_put_away: bool
    """``False`` while the mail has a card: that happens on the card."""


class MoveArea(Model):
    """Move a mail to another area, with its open todos and papers (MTR-028, SCP-016)."""

    area: int
    back: bool = False
    """Undo a move: no correction is recorded."""


class MovedArea(Model):
    came_from_area: int
    """The area it was in, to move it back with ``back``."""


ENDPOINTS = [
    Endpoint("mail.list", "GET", "/mail", MailList, query=MailQuery),
    Endpoint("mail.get", "GET", "/mail/{mail}", MailDetail),
    Endpoint("mail.put_away", "POST", "/mail/{mail}/put-away", Done),
    Endpoint("mail.undo", "POST", "/mail/{mail}/undo", Done),
    Endpoint("mail.move", "PUT", "/mail/{mail}/area", MovedArea, body=MoveArea),
]
