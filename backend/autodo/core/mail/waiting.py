"""Mail you sent that waits for an answer (MTR-036 to MTR-039; issue #48).

The ``mail.awaits_reply`` workload, how an answer is recognised, and the follow-up todo's wording.
Nothing here knows IMAP or a store.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from email.utils import getaddresses
from typing import Any

from autodo.core.llm.workloads import Workload, confidence_schema
from autodo.core.todos.rules import TITLE_MAX

SETTING = "mail.follow_up_days"
OFF = "off"
DAYS: tuple[str, ...] = ("3", "5", "7", "14")
OPTIONS: tuple[str, ...] = (OFF, *DAYS)
DEFAULT = "5"
"""``mail.follow_up_days``: after how many days without an answer a follow-up todo is made."""

CHECK, WAITING, NONE, ANSWERED, NOT_NEEDED = "check", "waiting", "none", "answered", "not_needed"
"""The states of a sent mail's wait: still to read, waiting, asks nothing, or ended."""
ENDED: tuple[str, ...] = (ANSWERED, NOT_NEEDED)
BATCH = 50
"""At most this many sent mails are read per connection per run."""

MAIL_AWAITS_REPLY = Workload(
    name="mail.awaits_reply",
    description=(
        "Reads a mail the user sent and says whether it asks its recipients for something, so "
        "autodo can remind the user when no answer comes."
    ),
    instructions=(
        "The user sent this mail. Say whether it asks the recipients for something the user is "
        "now waiting for: an answer to a question, a decision, a signature, a document or a "
        "payment. A thank-you, an answer to their question, a confirmation or a note that asks "
        "nothing does not. When it asks something, give the ask: a short phrase that says what "
        "the user asked, like 'whether they need the glazier's quote'. Give a one-line reason."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "mail": {
                "type": "object",
                "properties": {
                    "from": {"type": "string"},
                    "to": {"type": "string"},
                    "cc": {"type": "string"},
                    "subject": {"type": "string"},
                    "date": {"type": "string"},
                    "attachments": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "type": {"type": "string"},
                            },
                            "required": ["name", "type"],
                        },
                    },
                    "text": {"type": "string"},
                },
                "required": ["from", "to", "cc", "subject", "date", "attachments", "text"],
            },
            "scope_context": {"type": "string"},
        },
        "required": ["mail", "scope_context"],
        "additionalProperties": False,
    },
    output_schema=confidence_schema(
        {"asks": {"type": "boolean"}, "ask": {"type": "string"}, "reason": {"type": "string"}},
        ["asks", "reason"],
    ),
    context_tokens=1500,
    eval_fields=("asks",),
    writes_for_people=True,
)

_PREFIX = re.compile(r"^\s*((re|fw|fwd|antw|aw)\s*(\[\d+\])?\s*:\s*)+", re.I)
_ID = re.compile(r"<[^<>\s]+>")


def days(value: object) -> int | None:
    """The days of a ``mail.follow_up_days`` value; ``None`` when it is off."""
    text = str(value or DEFAULT)
    return int(text) if text in DAYS else None


def subject_key(subject: str) -> str:
    """A subject without its leading Re:, Fw:, Fwd:, Antw: or Aw:, spaces and case folded."""
    return " ".join(_PREFIX.sub("", subject).split()).casefold()


def addresses(*headers: str) -> set[str]:
    """The lower-cased addresses in address headers."""
    return {a.lower() for _, a in getaddresses(list(headers)) if "@" in a}


def message_ids(*headers: str | None) -> set[str]:
    """The Message-IDs named in In-Reply-To or References."""
    return {m for h in headers if h for m in _ID.findall(h)}


def answers(
    *,
    sent_id: str | None,
    sent_subject: str,
    sent_to: set[str],
    sent_at: datetime,
    reply_refs: set[str],
    reply_subject: str,
    reply_from: set[str],
    reply_at: datetime,
    known: set[str],
) -> bool:
    """Whether a mail answers a sent mail (MTR-037): in its thread, else by subject and sender.

    ``known`` holds the Message-IDs autodo has of this connection: a reply whose thread names one
    of them belongs to that thread and is not matched by subject.
    """
    if reply_at < sent_at:
        return False
    if sent_id and sent_id in reply_refs:
        return True
    if reply_refs & known:
        return False
    key = subject_key(sent_subject)
    return bool(key) and subject_key(reply_subject) == key and bool(reply_from & sent_to)


def follow_up_due(sent_on: date, today: date, after: int) -> bool:
    return today >= sent_on + timedelta(days=after)


_WORDS: dict[str, dict[str, Any]] = {
    "en": {
        "title": "Follow up: {subject}",
        "why": "You asked on {sent}. No answer in {days} days.",
        "steps": [
            "Read what you asked in your mail.",
            "Ask again: reply to it in your mail app, or call them.",
            "Your new mail starts a new wait. If they stay quiet, I'll remind you again.",
        ],
        "open_words": "What you asked",
        "done_words": "I've followed up",
    },
    "nl": {
        "title": "Navragen: {subject}",
        "why": "Je vroeg het op {sent}. Al {days} dagen geen antwoord.",
        "steps": [
            "Lees wat je vroeg in je mail.",
            "Vraag het nog eens: beantwoord je mail in je mailapp, of bel ze.",
            "Je nieuwe mail begint een nieuwe wachttijd. Blijft het stil, dan herinner ik je weer.",
        ],
        "open_words": "Wat je vroeg",
        "done_words": "Ik heb het nagevraagd",
    },
}


def follow_up(subject: str, sent_on: date, after: int, language: str) -> dict[str, Any]:
    """The follow-up todo's title and details for ``todo.create`` (MTR-038): plain steps."""
    words = _WORDS.get(language, _WORDS["en"])
    return {
        "title": words["title"].format(subject=subject or "(no subject)")[:TITLE_MAX],
        "details": {
            "why": words["why"].format(sent=sent_on.isoformat(), days=after),
            "steps": list(words["steps"]),
            "open_words": words["open_words"],
            "done_words": words["done_words"],
        },
    }
