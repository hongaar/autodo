"""Triage and the end state of each category (MTR-002, MTR-003, MTR-006; mail-triage design 1, 5).

What a model is sent about a mail, the ``mail.triage`` workload, and which mailbox actions each
category leads to. Nothing here knows IMAP or a store; label names come from scope names (data,
P11) and three fixed category labels.
"""

from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from autodo.core.events.extract import EVENTS_SCHEMA
from autodo.core.events.extract import INSTRUCTIONS as EVENT_INSTRUCTIONS
from autodo.core.llm.workloads import (
    Workload,
    confidence_schema,
)
from autodo.core.mail.offers import Offers
from autodo.core.todos.rules import ACTION_INSTRUCTIONS, WRITTEN_DETAILS_SCHEMA
from autodo.core.tuning import EXTRACTION, Bar, Choice, Option, Stop, Tunable, tunable_schema

NOISE, FYI, ACTION, DOCUMENT = "noise", "fyi", "action", "document"
CATEGORIES: tuple[str, ...] = (NOISE, FYI, ACTION, DOCUMENT)
REVIEW = "needs review"
IN_WORDS: dict[str, str] = {
    NOISE: "the person does not need it, so it is put away",
    FYI: "for reading, nothing to do",
    ACTION: "it needs the person, there is something to do",
    DOCUMENT: "a paper to keep",
    REVIEW: "autodo did not know what to do with it",
}
"""A category in everyday words, for what a correction tells ``memory.update`` (MEM-016)."""
TEXT_LIMIT = 2000
GIST_LIMIT = 160
"""A gist is one sentence of at most this many characters (MTR-020)."""
BATCH = 50
"""At most this many mails are triaged per connection per run (MTR-005)."""
ACTION_LABEL, DOCUMENT_LABEL, NOISE_LABEL = "Action", "Document", "Noise"
COMPLETED, AS_NOISE = "completed", "noise"
"""Why a mail moves to the completed folder: it is dealt with, or it is noise."""
MARK_READ, LABEL, MOVE, CREATE = (
    "mail.mark_read",
    "mail.label",
    "mail.move",
    "mail.create_mailbox",
)
KEYWORDS, LABEL_MAILBOXES, LABELS_OFF = "keywords", "label mailboxes", "off"
LABEL_MODES: tuple[str, ...] = (KEYWORDS, LABEL_MAILBOXES, LABELS_OFF)
_ATOM = re.compile(r'[\x00-\x20\x7f()\[\]{}%*"\\]+')

MAIL_TRIAGE = Workload(
    name="mail.triage",
    description=(
        "Sorts a new mail into noise, fyi, action or document, from a summary of the mail and "
        "its scope's context."
    ),
    instructions=(
        "A mail arrived. Choose one category: noise (newsletters, promotions, notifications "
        "nobody needs), fyi (worth knowing, nothing to do), action (someone must reply, pay, "
        "sign, decide or do something) or document (a record to keep: an invoice, contract, "
        "statement, policy or receipt). Use the scope's context. Give a one-line reason. Also "
        "give a gist: one sentence of at most 160 characters that tells the reader what the "
        "mail is about for them. Set record to true when the mail's own text is a bill, a "
        "receipt or an order confirmation with what was bought and its price, whatever its "
        "category; a mail that only mentions an order or links to an invoice is no record."
    ),
    input_schema=tunable_schema(
        {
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
        }
    ),
    output_schema=confidence_schema(
        {
            "category": {"type": "string", "enum": list(CATEGORIES)},
            "reason": {"type": "string"},
            "gist": {"type": "string"},
            "record": {"type": "boolean"},
        },
        ["category", "reason"],
    ),
    context_tokens=3000,
    eval_fields=("category",),
    writes_for_people=True,
    tuning=Tunable(
        field="category",
        names={
            NOISE: "Put away",
            FYI: "For reading",
            ACTION: "Needs you",
            DOCUMENT: "For reading, with a paper to keep",
        },
        bars=(
            Bar(
                ACTION,
                Stop.BALANCED,
                FYI,
                (
                    "I'm not sure this mail asks anything of you.",
                    "Ik weet niet zeker of deze mail iets van je vraagt.",
                ),
            ),
            Bar(
                NOISE,
                Stop.STRICT,
                FYI,
                (
                    "I'm not sure this mail can go unread.",
                    "Ik weet niet zeker of deze mail ongelezen weg kan.",
                ),
            ),
        ),
        example_fields=("mail.from", "mail.subject"),
        sender_field="mail.from",
    ),
)

MAX_TODOS = 3
TODO_MODE, TODO_MAX = "todos", "max"
CLEAR, EVERY, NEVER = "clear", "every", "never"
TODOS_OFF = "todos from mail are off"
"""Why a mail got no todo when ``Todos from mail`` is ``Never`` (MTR-016)."""
UNREAD = "the answer could not be read"
"""Why a mail got no todo when no answer about it was usable (MTR-053)."""
READINGS = 2
"""How often a mail is read for todos and events in one run before that counts (MTR-053)."""
REASONS: dict[str, dict[str, str]] = {
    "en": {
        "none": "No reason given.",
        "done": "You've done everything this mail asked.",
        "folder": "The folder {mailbox} isn't in your mailbox yet. I need it to put mail away.",
        "answered": "An answer came to “{subject}”.",
        "no_answer": "No answer to “{subject}” in {days} days.",
        "needs": "The mail “{subject}” asks for it.",
        "calendar": "The calendar file in “{subject}” says so.",
        "asked": "You asked for a todo from “{subject}”.",
        "the_mail": "the mail",
        "unsure": "I could not tell from the mail where it belongs.",
        "set.noise": "You said this mail is nothing to do.",
        "set.fyi": "You said this mail is for reading.",
        "set.action": "You said this mail has something to do.",
        "set.document": "You said this mail is a paper to keep.",
    },
    "nl": {
        "none": "Geen reden gegeven.",
        "done": "Alles wat deze mail vroeg, is gedaan.",
        "folder": (
            "De map {mailbox} staat nog niet in je mailbox. Die heb ik nodig om mail op te bergen."
        ),
        "answered": "Er kwam antwoord op “{subject}”.",
        "no_answer": "Al {days} dagen geen antwoord op “{subject}”.",
        "needs": "De mail “{subject}” vraagt erom.",
        "calendar": "Dat staat in het agendabestand van “{subject}”.",
        "asked": "Je vroeg om een todo uit “{subject}”.",
        "the_mail": "de mail",
        "unsure": "Ik kon niet uit de mail opmaken waar hij hoort.",
        "set.noise": "Je zei dat er niets te doen is met deze mail.",
        "set.fyi": "Je zei dat deze mail om te lezen is.",
        "set.action": "Je zei dat er iets te doen is met deze mail.",
        "set.document": "Je zei dat deze mail een papier is om te bewaren.",
    },
}
"""The reasons autodo itself gives on mail actions, in the person's language: they show on
Today's cards, so they name no tool or category."""


def reason(key: str, language: str, **values: object) -> str:
    """One of :data:`REASONS` in ``language``, English when it has none."""
    words = REASONS.get(language, REASONS["en"])
    if "subject" in values and not values["subject"]:
        values["subject"] = words["the_mail"]
    return words[key].format(**values)


WANTED = (
    "The user wants a todo from this mail: give the one thing to do in it.",
    "De gebruiker wil een todo uit deze mail: geef het ene dat erin te doen is.",
)
"""The sentence of ``Make a todo from this``, in English and Dutch (MTR-033)."""

TODO_CHOICES = (
    Choice(
        TODO_MODE,
        "Todos from mail",
        (
            Option(
                CLEAR,
                "Only clear requests",
                (
                    "Make a todo only when the mail clearly asks the reader to reply, pay, sign, "
                    "decide or do something. Automated reminders, announcements and things that "
                    "happen by themselves, like a direct debit, need no todo: then return no "
                    "todos. A reminder that asks the reader to bring, fill in or prepare "
                    "something does need one, due on the day itself. What the reader only has to "
                    "do in case something happens, like cancelling when they can't come, needs "
                    "no todo. Events are listed either way.",
                    "Maak alleen een taak als de mail de lezer duidelijk vraagt te antwoorden, "
                    "betalen, tekenen, beslissen of iets te doen. Automatische herinneringen, "
                    "aankondigingen en dingen die vanzelf gebeuren, zoals een incasso, hoeven geen "
                    "taak: geef dan geen taken. Een herinnering die de lezer vraagt iets mee te "
                    "nemen, in te vullen of voor te bereiden krijgt er wel een, voor de dag zelf. "
                    "Wat de lezer alleen hoeft te doen als er iets gebeurt, zoals afzeggen als "
                    "die niet kan komen, krijgt geen taak. "
                    "Geef de events in beide gevallen.",
                ),
            ),
            Option(
                EVERY,
                "Every mail that needs you",
                (
                    "Make at least one todo for this mail.",
                    "Maak minstens één taak voor deze mail.",
                ),
            ),
            Option(NEVER, "Never"),
        ),
        CLEAR,
    ),
    Choice(
        TODO_MAX,
        "At most per mail",
        tuple(Option(str(n), str(n)) for n in range(1, MAX_TODOS + 1)),
        "2",
    ),
)
"""The choices of ``mail.extract_actions`` (MTR-016)."""


def _with_links(schema: dict[str, Any]) -> dict[str, Any]:
    """The request's schema with the mail's links as a numbered list (MTR-046)."""
    found = deepcopy(schema)
    mail = found["properties"]["mail"]["properties"]
    mail["attachments"]["items"]["properties"]["n"] = {"type": "integer"}
    mail["links"] = {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "n": {"type": "integer"},
                "words": {"type": "string"},
                "site": {"type": "string"},
            },
            "required": ["n", "words", "site"],
        },
    }
    return found


_ENTRIES: dict[str, Any] = {"type": "array", "items": {"type": "object"}}

MAIL_EXTRACT_ACTIONS = Workload(
    name="mail.extract_actions",
    description=(
        "Turns an action mail, or a mail with a date, into up to three todos, each with a due "
        "date when the mail implies one, and the events it names."
    ),
    instructions=(
        "This mail may need someone to do something. List what must be done as zero to three "
        "todos. Make one todo of everything the mail asks for one purpose, such as a list of "
        "checks for one account or the papers for one claim: its title names the whole, and what "
        "is asked are its steps, small ones joined in one step. Make another todo only for "
        "something with its own due date, or that has nothing to do with the first. "
        "Each todo has a short title that starts with a verb, and a due date "
        "(YYYY-MM-DD) only when the mail gives or clearly implies one, else an empty string. "
        "The title never holds that due date, which is shown beside it: Renew the bank "
        "connection, not Renew the bank connection before 11 January. "
        "Use the mail's date to resolve dates like 'within two weeks'. Every todo carries "
        "details with 1 to 5 steps: short, concrete sentences that say how to get it done, "
        "using what the mail says (where to go, what to fill in, by when) and the area's facts "
        "and rules in scope_context. Give why, one line of at most 120 characters that says when "
        "and where to do it, when the mail tells; never repeat the title. Give copy, at most five "
        "values the person must fill in somewhere, such as an amount, an account or a reference: "
        "each with a short label, and the value exactly as the mail writes it. Give each todo "
        "done_words, the words of its done button: at most five, what this person says once it "
        "is done, such as I've paid it, I've signed it or I've booked it. "
        + ACTION_INSTRUCTIONS
        + "Follow the guidance and "
        "the examples: they show what these people wanted from similar mail. Give a one-line "
        "reason; with no todos, say why none is needed. " + EVENT_INSTRUCTIONS.format(source="mail")
    ),
    input_schema=_with_links(MAIL_TRIAGE.input_schema),
    output_schema=confidence_schema(
        {
            "todos": {
                "type": "array",
                "minItems": 0,
                "maxItems": MAX_TODOS,
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "due": {"type": "string"},
                        "details": WRITTEN_DETAILS_SCHEMA,
                    },
                    "required": ["title", "due", "details"],
                },
            },
            "events": EVENTS_SCHEMA,
            "reason": {"type": "string"},
        },
        ["todos", "events", "reason"],
    ),
    accepts=confidence_schema({"todos": _ENTRIES, "events": _ENTRIES}, ["todos"]),
    output_tokens=2048,
    context_tokens=3000,
    eval_fields=("todos", "events"),
    writes_for_people=True,
    tuning=Tunable(
        field="todos",
        names={"todos": "Todos"},
        bars=(),
        example_fields=("mail.from", "mail.subject"),
        sender_field="mail.from",
        kind=EXTRACTION,
        choices=TODO_CHOICES,
    ),
)


def summary(
    sender: str,
    recipients: str,
    cc: str,
    subject: str,
    date: datetime | None,
    attachments: list[tuple[str, str]],
    text: str,
) -> dict[str, Any]:
    """What a model is told about a mail: no HTML, raw message or attachment bytes (MTR-002)."""
    return {
        "from": sender,
        "to": recipients,
        "cc": cc,
        "subject": subject,
        "date": date.isoformat() if date else "",
        "attachments": [{"name": n, "type": m} for n, m in attachments],
        "text": text[:TEXT_LIMIT],
    }


def with_links(told: dict[str, Any], mail: Offers) -> dict[str, Any]:
    """The same summary with links and attachments by number, and no link's address (MTR-046)."""
    return {
        **told,
        "attachments": [{"n": n, **a} for n, a in enumerate(told["attachments"], 1)],
        "links": mail.listed(),
        "text": mail.text[:TEXT_LIMIT],
    }


def record(output: dict[str, Any]) -> bool:
    """Whether a triage answer says the mail's own text is a record to file (MTR-041)."""
    return output.get("record") is True


def gist(output: dict[str, Any]) -> str | None:
    """The gist of a triage answer, or ``None`` when it gave none (MTR-020)."""
    found = " ".join(str(output.get("gist") or "").split())
    return found[:GIST_LIMIT] or None


def item_text(mail: dict[str, Any]) -> str:
    """The same summary as plain text, for ``scope.assign``."""
    lines = [
        f"From: {mail['from']}",
        f"To: {mail['to']}",
        *([f"Cc: {mail['cc']}"] if mail["cc"] else []),
        f"Subject: {mail['subject']}",
        f"Date: {mail['date']}",
        *[f"Attachment: {a['name']} ({a['type']})" for a in mail["attachments"]],
        "",
        mail["text"],
    ]
    return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class Step:
    """One mailbox action a category leads to (MTR-006)."""

    tool: str
    label: str | None = None
    to: str | None = None

    def inputs(self, item_id: int) -> dict[str, Any]:
        found: dict[str, Any] = {"mail": item_id}
        if self.label is not None:
            found["label"] = self.label
        if self.to is not None:
            found["to"] = self.to
        return found


def plan(category: str, scope_label: str) -> list[Step]:
    """What sorting asks of the mailbox, in the order it applies: labels, read, move.

    Only noise leaves the inbox; other mail stays there until it is put away (MTR-063).
    """
    if category == NOISE:
        return [Step(LABEL, NOISE_LABEL), Step(MARK_READ), Step(MOVE, to=AS_NOISE)]
    if category == FYI:
        return [Step(LABEL, scope_label)]
    if category == ACTION:
        return [Step(LABEL, scope_label), Step(LABEL, ACTION_LABEL)]
    if category == DOCUMENT:
        return [Step(LABEL, scope_label), Step(LABEL, DOCUMENT_LABEL)]
    return []


def keyword(label: str) -> str:
    """A label as an IMAP keyword atom: characters an atom can't hold become ``_``."""
    return _ATOM.sub("_", label.strip()) or "_"
