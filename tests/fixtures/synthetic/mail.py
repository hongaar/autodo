"""Synthetic mail, built at runtime (example.com only; constitution P2)."""

from __future__ import annotations

from datetime import UTC, datetime
from email.message import EmailMessage
from email.utils import format_datetime


def message(
    subject: str = "Hello",
    *,
    sender: str = "Sam Example <sam@example.com>",
    to: str = "Alex Example <alex@example.com>",
    message_id: str | None = "<m1@example.com>",
    date: datetime | None = None,
    text: str | None = "Hello Alex,\n\nThis is a synthetic message.\n",
    html: str | None = None,
    attachments: tuple[tuple[str, str, bytes], ...] = (),
    inline: tuple[tuple[str, str, bytes], ...] = (),
    headers: dict[str, str] | None = None,
) -> bytes:
    """A raw RFC 5322 message with CRLF line ends, as a server would return it."""
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to
    msg["Subject"] = subject
    msg["Date"] = format_datetime(date or datetime(2026, 12, 1, 8, 30, tzinfo=UTC))
    if message_id is not None:
        msg["Message-ID"] = message_id
    for name, value in (headers or {}).items():
        msg[name] = value
    if text is not None:
        msg.set_content(text)
        if html is not None:
            msg.add_alternative(html, subtype="html")
    elif html is not None:
        msg.set_content(html, subtype="html")
    for filename, mime, content in attachments:
        maintype, subtype = mime.split("/", 1)
        msg.add_attachment(content, maintype=maintype, subtype=subtype, filename=filename)
    for number, (filename, mime, content) in enumerate(inline):
        maintype, subtype = mime.split("/", 1)
        msg.add_attachment(
            content,
            maintype=maintype,
            subtype=subtype,
            filename=filename,
            disposition="inline",
            cid=f"<image{number}@example.com>",
        )
    return msg.as_bytes(policy=msg.policy.clone(linesep="\r\n"))


def numbered(count: int, prefix: str = "m", start: int = 1, **kwargs: object) -> list[bytes]:
    return [
        message(
            f"Message {i}",
            message_id=f"<{prefix}{i}@example.com>",
            **kwargs,  # type: ignore[arg-type]
        )
        for i in range(start, start + count)
    ]
