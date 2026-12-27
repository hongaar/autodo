"""Index entries built from items (SRH-001, design D2, D4, D6).

Pure functions: the service reads the records and the file text, these decide what is searched.
"""

from __future__ import annotations

import hashlib
from datetime import date, datetime

from autodo.core.assistant.keys import FactKey, ValueType
from autodo.core.ledger.money import MoneyRejected, to_text
from autodo.core.search.query import amount_term, date_term
from autodo.ports.archive import Document
from autodo.ports.assistant import ChatMessage, Conversation, Subject
from autodo.ports.ledger import Transaction
from autodo.ports.mail import MailRecord
from autodo.ports.scopes import SUBJECT_ANCHOR, Episode, Fact, Rule
from autodo.ports.search import EntryKind, SearchEntry
from autodo.ports.todos import Todo

BODY_MAX = 200_000
"""How much of a file's text is indexed (design D4)."""
EMBED_BODY = 2_000
"""How much of an item's text its vector is made from (SRH-009)."""


def embed_text(title: str, names: str, body: str) -> str:
    """The text a vector is made from: title, the other fields, the start of the text."""
    return "\n".join(p for p in (title.strip(), names.strip(), body[:EMBED_BODY].strip()) if p)


def embed_sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _entry(
    item_id: int,
    kind: EntryKind,
    scope_id: int,
    title: str,
    names: str = "",
    body: str = "",
    terms: tuple[str, ...] = (),
    on_date: date | None = None,
    subject_id: int | None = None,
    sensitive: bool = False,
    user: str | None = None,
) -> SearchEntry:
    body = body[:BODY_MAX]
    return SearchEntry(
        item_id,
        kind,
        scope_id,
        title,
        names,
        body,
        " ".join(dict.fromkeys(terms)),
        on_date,
        subject_id,
        sensitive,
        embed_text(title, names, body),
        user,
    )


def _amount_text(minor: int, currency: str | None) -> str:
    try:
        return f"{to_text(minor, currency or '')} {currency}"
    except MoneyRejected:
        return f"{minor // 100}.{minor % 100:02d} {currency or ''}".strip()


def document_entry(doc: Document, type_label: str, text: str) -> SearchEntry:
    terms: list[str] = []
    names = [type_label, doc.counterparty or ""]
    if doc.amount_minor is not None:
        terms.append(amount_term(doc.amount_minor))
        names.append(_amount_text(doc.amount_minor, doc.currency))
    for day in (doc.date, doc.end_date):
        if day is not None:
            terms.append(date_term(day))
            names.append(day.isoformat())
    return _entry(
        doc.item_id,
        EntryKind.DOCUMENT,
        doc.scope_id,
        doc.title,
        " ".join(n for n in names if n),
        text,
        tuple(terms),
        doc.date,
    )


def todo_entry(todo: Todo) -> SearchEntry:
    terms = (date_term(todo.due),) if todo.due is not None else ()
    return _entry(
        todo.item_id,
        EntryKind.TODO,
        todo.scope_id,
        todo.title,
        body=todo.notes or "",
        terms=terms,
        on_date=todo.due,
    )


def _value_date(key: FactKey | None, value: str | None) -> date | None:
    if key is None or value is None or key.value_type is not ValueType.DATE:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def is_deadline(key: FactKey | None, value: str | None) -> bool:
    """A fact whose key has a deadline rule (TSK-001, design D6)."""
    return key is not None and key.lead_days is not None and _value_date(key, value) is not None


def fact_entry(fact: Fact, key: FactKey | None) -> SearchEntry | None:
    """``None`` for a fact that was replaced: only current facts are searched."""
    if fact.replaced_by is not None:
        return None
    day = _value_date(key, fact.value)
    label = key.shown if key is not None else (fact.fact_key or "")
    title = fact.text.strip() or f"{label} {fact.value or ''}".strip()
    names = " ".join(p for p in (label, fact.fact_key or "") if p and p != title)
    kind = EntryKind.DEADLINE if is_deadline(key, fact.value) else EntryKind.FACT
    return _entry(
        fact.item_id,
        kind,
        fact.scope_id,
        title,
        names,
        fact.value or "",
        (date_term(day),) if day is not None else (),
        day,
        fact.anchor_id if fact.anchor_kind == SUBJECT_ANCHOR else None,
        fact.sensitive,
    )


def rule_entry(rule: Rule) -> SearchEntry:
    return _entry(rule.item_id, EntryKind.RULE, rule.scope_id, rule.text)


def subject_entry(subject: Subject) -> SearchEntry | None:
    """``None`` for a subject merged into another (SBJ-006)."""
    if subject.merged_into is not None:
        return None
    return _entry(
        subject.item_id,
        EntryKind.SUBJECT,
        subject.scope_id,
        subject.name,
        " ".join((*subject.aliases, subject.kind)),
        subject_id=subject.item_id,
    )


def episode_key(episode_id: int) -> int:
    """An episode's key in the index: negated, so it never meets an item id (design D1)."""
    return -episode_id


def _day(at: datetime | None) -> date | None:
    return None if at is None else at.date()


def mail_entry(mail: MailRecord, text: str, attachment_names: tuple[str, ...]) -> SearchEntry:
    """A mail: its subject, its sender, and its text as shown in Mail (SRH-011, SRH-020).

    The sender is its only other field, so its vector is made from the subject, the sender and
    the start of the text (SRH-011); recipients and attachment names are searched as terms.
    """
    day = _day(mail.sent_at or mail.internal_date or mail.imported_at)
    terms = [mail.recipients, mail.cc, *attachment_names]
    if day is not None:
        terms.append(date_term(day))
    return _entry(
        mail.item_id,
        EntryKind.MAIL,
        mail.scope_id,
        mail.subject.strip() or "(no subject)",
        mail.sender,
        text,
        tuple(t for t in terms if t),
        day,
    )


def episode_entry(episode: Episode, item_title: str = "") -> SearchEntry:
    """What was done, why, by whom and the outcome, in the episode's scope (SRH-020)."""
    day = episode.at.date()
    names = " ".join(p for p in (episode.actor, episode.outcome.value, item_title) if p)
    return _entry(
        episode_key(episode.id),
        EntryKind.EPISODE,
        episode.scope_id,
        episode.what,
        names,
        episode.why,
        (date_term(day),),
        day,
    )


CHAT_ROLES = ("user", "assistant")
"""The messages of a conversation that are searched; tool events never are (SRH-020)."""


def conversation_entry(conversation: Conversation, messages: list[ChatMessage]) -> SearchEntry:
    """A conversation's title and its messages' text, found only by its user (SRH-010)."""
    body = "\n".join(m.text for m in messages if m.role in CHAT_ROLES and m.text.strip())
    day = conversation.created_at.date()
    return _entry(
        conversation.item_id,
        EntryKind.CONVERSATION,
        conversation.scope_id,
        conversation.title,
        body=body,
        terms=(date_term(day),),
        on_date=day,
        user=conversation.user,
    )


def transaction_entry(tx: Transaction) -> SearchEntry:
    """A payment: who, what it says, its amount and its day (SRH-013).

    Its title is the payee (LED-031), or the description when there is none; the amount is searched
    as a term without its sign, so ``142,10`` finds a payment of -142.10.
    """
    title = tx.payee or tx.description or "Payment"
    amount = abs(tx.amount_minor)
    return _entry(
        tx.item_id,
        EntryKind.TRANSACTION,
        tx.scope_id,
        title,
        " ".join(
            p
            for p in (tx.payee or "", tx.counterparty or "", _amount_text(amount, tx.currency))
            if p
        ),
        tx.description,
        (amount_term(amount), date_term(tx.booked)),
        tx.booked,
    )
