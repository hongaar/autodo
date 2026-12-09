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


class MailDetail(Model):
    row: MailRow
    folder: Folder
    address: str
    """The reply address: a reply starts in the person's own mail app (``mailto:``, D5)."""
    subject: str
    """The reply's subject, ``Re: <subject>``."""
    in_short: str
    card: str | None
    """The title of its card on Today."""
    body: str
    """The mail's text as on its page, never HTML (MIN-008)."""
    attachments: list[Attachment]
    where: WhereAndWhy | None
    can_put_away: bool
    """``False`` while the mail has a card: that happens on the card."""


ENDPOINTS = [
    Endpoint("mail.list", "GET", "/mail", MailList, query=MailQuery),
    Endpoint("mail.get", "GET", "/mail/{mail}", MailDetail),
    Endpoint("mail.put_away", "POST", "/mail/{mail}/put-away", Done),
    Endpoint("mail.undo", "POST", "/mail/{mail}/undo", Done),
]
