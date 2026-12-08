"""Index entries built from items (SRH-001, design D2, D4, D6).

Pure functions: the service reads the records and the file text, these decide what is searched.
"""

from __future__ import annotations

import hashlib
from datetime import date

from autodo.core.assistant.keys import FactKey, ValueType
from autodo.core.search.query import amount_term, date_term
from autodo.ports.archive import Document
from autodo.ports.assistant import Subject
from autodo.ports.scopes import SUBJECT_ANCHOR, Fact, Rule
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
    )


def _amount_text(minor: int, currency: str | None) -> str:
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
