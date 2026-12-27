"""A mail as the app shows it, in Mail and inside the todo that follows it up (BRF-019)."""

from __future__ import annotations

from email.utils import parseaddr
from urllib.parse import quote

from autodo.adapters.web.api.contracts._common import Block, FromMail, Run, Webmail
from autodo.find import sender_name
from autodo.instance import Instance
from autodo.mail import MailView

PROTON = "https://mail.proton.me/u/0/all-mail"
"""Proton Mail on the web; a mail is found by the second it arrived (MTR-026.a).

No address opens the mail itself: with conversations grouped, Proton Mail wants a conversation's
id, and Bridge gives only the mail's (``X-Pm-Internal-Id``)."""
GMAIL = "https://mail.google.com/mail/"
"""Gmail on the web; a message is found by its Message-ID (MTR-026.b)."""


def sender(raw: str) -> tuple[str, str]:
    """The sender's name (or the site of the address) and the address."""
    return sender_name(raw), parseaddr(raw)[1]


def webmail(view: MailView, instance: Instance) -> Webmail | None:
    """The address that opens the mail in its mailbox's web mail (MTR-026)."""
    if view.webmail == "proton" and view.mail.internal_date:
        at = int(view.mail.internal_date.timestamp())
        return Webmail(name="Proton Mail", url=f"{PROTON}#begin={at - 1}&end={at + 1}")
    if view.webmail == "gmail" and view.mail.message_id:
        message_id = view.mail.message_id.strip().removeprefix("<").removesuffix(">")
        return Webmail(
            name="Gmail",
            url=f"{GMAIL}?authuser={quote(view.account, safe='')}"
            f"#search/{quote('rfc822msgid:' + message_id, safe='')}",
        )
    return None


def blocks(view: MailView) -> list[Block]:
    """The mail for reading, never HTML (MIN-014)."""
    return [
        Block(kind=b.kind, runs=[Run(text=r.text, href=r.href) for r in b.runs], label=b.label)
        for b in view.reading
    ]


def from_mail(instance: Instance, item_id: int) -> FromMail:
    """The mail a todo follows up, for the todo's sheet (BRF-019)."""
    view = instance.mail.view(item_id)
    name, address = sender(view.mail.sender)
    return FromMail(
        id=str(item_id),
        sender=name,
        address=address,
        at=view.mail.internal_date or view.mail.sent_at or view.mail.imported_at,
        subject=view.mail.subject or "",
        body=blocks(view),
        webmail=webmail(view, instance),
    )
