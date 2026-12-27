"""Reading a raw message: headers, its text, its attachments (MIN-003, MIN-008; design 7).

Parsed on demand from the raw object, so the object stays the single source. HTML is turned
into plain text: nothing from a mail is ever rendered as HTML.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from email import policy
from email.message import EmailMessage, Message
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser

from autodo.core.mail import reading

_BLOCK = frozenset(
    {
        "p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
        "table", "ul", "ol", "blockquote", "pre", "hr", "section", "article",
    }
)  # fmt: skip
_CALENDAR = frozenset({"text/calendar", "application/ics"})
_DROP = frozenset({"script", "style", "head", "title", "noscript", "template", "svg"})


@dataclass(frozen=True, slots=True)
class Headers:
    sender: str
    recipients: str
    cc: str
    subject: str
    date: datetime | None
    message_id: str | None
    in_reply_to: str | None = None
    references: str | None = None
    """The thread headers, kept to see which sent mail a mail answers (MTR-037)."""


@dataclass(frozen=True, slots=True)
class Attachment:
    index: int
    filename: str
    mime: str
    size: int
    inline: bool = False
    """Shown in the body (a logo, a signature image) rather than attached."""


def _message(raw: bytes) -> EmailMessage:
    parsed = BytesParser(policy=policy.default).parsebytes(raw)
    return parsed  # type: ignore[return-value]


def _header(msg: Message, name: str) -> str:
    try:
        value = msg.get(name)
    except (ValueError, IndexError):
        return ""
    return " ".join(str(value).split()) if value is not None else ""


def headers(raw: bytes) -> Headers:
    msg = _message(raw)
    date: datetime | None = None
    text = _header(msg, "Date")
    if text:
        try:
            date = parsedate_to_datetime(text)
            date = date.replace(tzinfo=UTC) if date.tzinfo is None else date.astimezone(UTC)
        except (TypeError, ValueError, IndexError):
            date = None
    return Headers(
        _header(msg, "From"),
        _header(msg, "To"),
        _header(msg, "Cc"),
        _header(msg, "Subject"),
        date,
        _header(msg, "Message-ID") or None,
        _header(msg, "In-Reply-To") or None,
        _header(msg, "References") or None,
    )


def _content(part: Message) -> str:
    try:
        content = part.get_content()  # type: ignore[attr-defined]
    except (LookupError, ValueError, AssertionError):
        payload = part.get_payload(decode=True)
        return payload.decode("utf-8", "replace") if isinstance(payload, bytes) else ""
    return content if isinstance(content, str) else ""


def _is_attachment(part: Message) -> bool:
    return part.get_content_disposition() == "attachment" or (
        part.get_filename() is not None and not part.is_multipart()
    )


def _parts(raw: bytes) -> tuple[str | None, str | None]:
    """The first text part and the first HTML part that are not attachments."""
    plain: str | None = None
    html: str | None = None
    for part in _message(raw).walk():
        if part.is_multipart() or _is_attachment(part):
            continue
        kind = part.get_content_type()
        if kind == "text/plain" and plain is None:
            plain = _content(part)
        elif kind == "text/html" and html is None:
            html = _content(part)
    return plain, html


def text(raw: bytes) -> str:
    """The text part, else the HTML part as plain text, else nothing (MIN-008.a/b)."""
    plain, html = _parts(raw)
    if plain is not None and plain.strip():
        return plain.strip("\n")
    if html is not None:
        return html_to_text(html)
    return ""


def for_reading(raw: bytes) -> list[reading.Block]:
    """The mail for reading (MIN-014..016). When leaving out the clutter leaves nothing, all
    words of the HTML part, so a mail with text is never shown without it."""
    plain, html = _parts(raw)
    subject = _header(_message(raw), "Subject")
    blocks = reading.read(html, plain, subject)
    if not blocks and html is not None:
        return reading.read(None, html_to_text(html), subject)
    return blocks


def header(raw: bytes, name: str) -> str:
    """One header's value, or ``""``."""
    return _header(_message(raw), name)


def attachments(raw: bytes) -> list[Attachment]:
    found: list[Attachment] = []
    for index, part in enumerate(_message(raw).walk()):
        if part.is_multipart() or not _is_attachment(part):
            continue
        payload = part.get_payload(decode=True)
        size = len(payload) if isinstance(payload, bytes) else 0
        inline = part.get_content_disposition() == "inline" or part.get("Content-ID") is not None
        found.append(
            Attachment(
                index,
                part.get_filename() or f"part-{index}",
                part.get_content_type(),
                size,
                inline,
            )
        )
    return found


def calendars(raw: bytes) -> list[bytes]:
    """The calendar files of a mail, attached or as a part of its body: an invitation often has
    the same one twice (MTR-059)."""
    found: list[bytes] = []
    for part in _message(raw).walk():
        if part.is_multipart():
            continue
        named = (part.get_filename() or "").lower().endswith(".ics")
        if not named and part.get_content_type() not in _CALENDAR:
            continue
        payload = part.get_payload(decode=True)
        if isinstance(payload, bytes) and payload.strip() and payload not in found:
            found.append(payload)
    return found


def attachment(raw: bytes, index: int) -> tuple[Attachment, bytes] | None:
    for position, part in enumerate(_message(raw).walk()):
        if position != index or part.is_multipart() or not _is_attachment(part):
            continue
        payload = part.get_payload(decode=True)
        content = payload if isinstance(payload, bytes) else b""
        name = part.get_filename() or f"part-{index}"
        return Attachment(index, name, part.get_content_type(), len(content)), content
    return None


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0
        self.href: list[str | None] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _DROP:
            self.skip += 1
        elif tag in _BLOCK:
            self.out.append("\n")
        if tag == "a":
            self.href.append(dict(attrs).get("href"))

    def handle_endtag(self, tag: str) -> None:
        if tag in _DROP:
            self.skip = max(0, self.skip - 1)
        elif tag in _BLOCK:
            self.out.append("\n")
        if tag == "a" and self.href:
            href = self.href.pop()
            if href and href.startswith(("http://", "https://", "mailto:")):
                self.out.append(f" ({href})")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.out.append(data)


def html_to_text(html: str) -> str:
    """Readable text from HTML: blocks become lines, links keep their address, scripts vanish."""
    parser = _Text()
    parser.feed(html)
    parser.close()
    lines = [" ".join(line.split()) for line in "".join(parser.out).splitlines()]
    joined = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", joined).strip()
