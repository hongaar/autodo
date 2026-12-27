"""Search across everything on an instance (assistant/search, change search-everything).

The composition root for ``core/search``: it keeps the index current from the items (SRH-001,
SRH-002), answers searches by keyword and by meaning (SRH-003, SRH-018, SRH-008), embeds items in
the background (SRH-009), and registers the ``search.find`` read tool (SRH-006, SRH-019).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.assistant.tools import Call, Kind, Tool
from autodo.core.llm.gateway import Embedded, GatewayError, Waiting
from autodo.core.llm.workloads import EMBED_INPUT_SCHEMA, Workload
from autodo.core.search.entries import (
    conversation_entry,
    document_entry,
    embed_sha,
    embed_text,
    episode_entry,
    fact_entry,
    mail_entry,
    rule_entry,
    subject_entry,
    todo_entry,
    transaction_entry,
)
from autodo.core.search.query import parse
from autodo.core.search.rank import by_scope_group, fuse, nearest
from autodo.core.todos.deadlines import state_of
from autodo.ports.search import EntryKind, EntryRow, Filters, SearchEntry

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

log = logging.getLogger(__name__)

INDEX_VERSION = "4"
"""3: payments (redesign-find-or-ask)."""
VERSION_SETTING = "search.index_version"
EMBED_JOB = "search-embed"
EMBED_WORKLOAD = "index.embed"
EMBED_BATCH = 32
"""Texts per call to an online model. A model on this computer gets one, so a slow one finishes
within the call's time and every finished text is kept (SRH-021.a)."""
EMBED_TURN_S = 60.0
"""How long one run keeps a model on this computer busy; the next run goes on (SRH-021.a)."""
QUERY_TIMEOUT_S = 5.0
LIMIT = 50
TOOL_LIMIT = 20
TOOL_SNIPPET = 200
KEYWORD_POOL = 200
NO_EMBEDDING_MODEL = "no model for it is set up"
MAIL_KIND = "mail"
CONVERSATION = "conversation"
TRANSACTION_KIND = "transaction"
"""Item kinds of mail, conversations (SRH-020) and payments (SRH-013)."""

INDEX_EMBED = Workload(
    name=EMBED_WORKLOAD,
    description=(
        "Turns the text of documents, todos, facts, people and things, mail, history and "
        "conversations into numbers, so search can find items by meaning and not only by "
        "their words."
    ),
    instructions="",
    input_schema=EMBED_INPUT_SCHEMA,
    output_schema={},
    context_tokens=2000,
    embedding=True,
)


@dataclass(frozen=True, slots=True)
class Hit:
    item_id: int
    kind: EntryKind
    title: str
    scope_id: int
    scope: str
    on_date: date | None
    state: str | None
    subject_id: int | None
    subject: str | None
    snippet: str
    """A piece of the matching text; matched words between ``\\x02`` and ``\\x03``."""
    sensitive: bool
    sender: str | None = None
    """The sender of a mail (SRH-006)."""


@dataclass(frozen=True, slots=True)
class Results:
    text: str
    hits: tuple[Hit, ...]
    kinds: dict[str, int] = field(default_factory=dict[str, int])
    scopes: dict[int, int] = field(default_factory=dict[int, int])
    subjects: dict[int, int] = field(default_factory=dict[int, int])
    meaning: str = ""
    """Why searching by meaning was unavailable; empty when it ran or there was no text."""


def _plain(snippet: str) -> str:
    return snippet.replace("\x02", "").replace("\x03", "")


class SearchService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.monotonic: Callable[[], float] = time.monotonic
        self._failed: set[int] = set()
        """Items whose last embedding call failed: they wait until the others are done."""

    def _session(self):
        return self.instance.store.session()

    # ── keeping the index current (SRH-001, SRH-002; design D3) ────────────
    def _entry(self, session: SqliteSession, item_id: int) -> SearchEntry | None:
        if item_id < 0:
            return self._episode_entry(session, -item_id)
        item = session.get_item(item_id)
        if item is None or item.deleted_at is not None:
            return None
        keys = self.instance.assistant.keys
        if item.kind == "document":
            doc = session.get_document(item_id)
            if doc is None:
                return None
            return document_entry(doc, doc.doc_type, self.instance.archive.searchable_text(doc))
        if item.kind == "todo":
            todo = session.get_todo(item_id)
            return None if todo is None else todo_entry(todo)
        if item.kind == "fact":
            fact = session.get_fact(item_id)
            if fact is None:
                return None
            return fact_entry(fact, keys.get(fact.fact_key) if fact.fact_key else None)
        if item.kind == "rule":
            rule = session.get_rule(item_id)
            return None if rule is None else rule_entry(rule)
        if item.kind == "subject":
            subject = session.get_subject(item_id)
            return None if subject is None else subject_entry(subject)
        if item.kind == MAIL_KIND:
            mail = session.get_mail(item_id)
            if mail is None:
                return None
            text, attachments = self.instance.mail.searchable(mail)
            return mail_entry(mail, text, attachments)
        if item.kind == CONVERSATION:
            conversation = session.get_conversation(item_id)
            if conversation is None:
                return None
            return conversation_entry(conversation, session.messages(item_id))
        if item.kind == TRANSACTION_KIND:
            found = session.bank_transaction(item_id)
            return None if found is None else transaction_entry(found[0])
        return None

    @staticmethod
    def _episode_entry(session: SqliteSession, episode_id: int) -> SearchEntry | None:
        episode = session.get_episode(episode_id)
        if episode is None:
            return None
        item = None if episode.item_id is None else session.get_item(episode.item_id)
        return episode_entry(episode, "" if item is None else item.title)

    def refresh(self) -> int:
        """Index every item marked as changed; how many were looked at (SRH-002.a)."""
        done = 0
        with self._session() as session:
            version = session.get_setting(VERSION_SETTING)
        if version != INDEX_VERSION:
            self._rebuild_marks()
        while True:
            with self._session() as session:
                ids = session.search_dirty()
                if not ids:
                    return done
                at = self.instance.clock()
                for item_id in ids:
                    entry = self._entry(session, item_id)
                    if entry is None:
                        session.search_remove(item_id)
                    else:
                        session.search_put(entry, embed_sha(entry.embed_text), at)
                session.search_clean(ids)
                done += len(ids)

    def _rebuild_marks(self) -> None:
        with self._session() as session:
            session.search_clear()
            session.search_mark_all()
            session.set_setting(VERSION_SETTING, INDEX_VERSION, self.instance.attribution("system"))

    def reindex(self) -> str:
        """The job ``search-reindex``: empty the index and build it again (SRH-002.b)."""
        self._rebuild_marks()
        self.refresh()
        with self._session() as session:
            session.search_drop_vectors()
            count = session.search_count()
        return f"indexed {count} items"

    # ── scopes ──────────────────────────────────────────────────────────────
    def _scopes(self) -> dict[int, str]:
        return {s.id: s.name for s in self.instance.scopes.scopes()}

    def search(
        self,
        text: str,
        *,
        kind: str | None = None,
        scope_id: int | None = None,
        subject_id: int | None = None,
        include_sensitive: bool = True,
        actor: str = "system",
        limit: int = LIMIT,
        near_scope: int | None = None,
        user: str | None = None,
        exclude: frozenset[int] = frozenset(),
    ) -> Results:
        """Only ``user``'s conversations are searched, none without a user (SRH-010)."""
        self.refresh()
        names = self._scopes()
        filters = Filters(
            kind=EntryKind(kind) if kind else None,
            scope_ids=None if scope_id is None else frozenset({scope_id}),
            subject_id=subject_id,
            include_sensitive=include_sensitive,
            user=user,
            exclude=exclude,
        )
        query = parse(text)
        match = query.match()
        meaning_note = ""
        with self._session() as session:
            if match is None:
                no_facet = filters.kind is None and filters.scope_ids is None
                if no_facet and filters.subject_id is None:
                    return Results(text, ())
                ranked = session.search_match(None, filters, KEYWORD_POOL)
            else:
                ranked = session.search_match(match, filters, KEYWORD_POOL)
        if match is not None:
            meaning, meaning_note = self._by_meaning(text, filters, actor)
            ranked = fuse(ranked, meaning) if meaning else ranked
        with self._session() as session:
            rows = session.search_rows(ranked)
            about = session.search_about(ranked)
            snippets = session.search_snippets(match, ranked[:limit]) if match else {}
        if near_scope is not None:
            ranked = by_scope_group(ranked, {i: r.scope_id for i, r in rows.items()}, {near_scope})
        kinds: dict[str, int] = {}
        scope_counts: dict[int, int] = {}
        subject_counts: dict[int, int] = {}
        for item_id in ranked:
            row = rows.get(item_id)
            if row is None:
                continue
            kinds[row.kind.value] = kinds.get(row.kind.value, 0) + 1
            scope_counts[row.scope_id] = scope_counts.get(row.scope_id, 0) + 1
            for sid in about.get(item_id, set()) | ({row.subject_id} - {None}):
                if sid is not None:
                    subject_counts[sid] = subject_counts.get(sid, 0) + 1
        hits = [
            self._hit(rows[i], names, snippets.get(i, rows[i].body_start))
            for i in ranked[:limit]
            if i in rows
        ]
        return Results(text, tuple(hits), kinds, scope_counts, subject_counts, meaning_note)

    def _by_meaning(self, text: str, filters: Filters, actor: str) -> tuple[list[int], str]:
        """Items closest in meaning, or why there are none (SRH-008)."""
        gateway = self.instance.llm.gateway
        if not self.embeds():
            return [], NO_EMBEDDING_MODEL
        try:
            got = gateway.embed(EMBED_WORKLOAD, [text], actor, timeout_s=QUERY_TIMEOUT_S)
        except GatewayError as exc:
            return [], exc.kind
        if isinstance(got, Waiting):
            return [], got.reason
        with self._session() as session:
            vectors = session.search_vectors(got.model_key)
            closest = nearest(got.vectors[0], vectors)
            return session.search_keep(closest, filters), ""

    def _hit(self, row: EntryRow, names: dict[int, str], snippet: str) -> Hit:
        state: str | None = None
        subject: str | None = None
        sender: str | None = None
        with self._session() as session:
            if row.kind is EntryKind.MAIL:
                mail = session.get_mail(row.item_id)
                sender = None if mail is None else mail.sender
            elif row.kind is EntryKind.TODO:
                todo = session.get_todo(row.item_id)
                state = None if todo is None else todo.state.value
            elif row.kind is EntryKind.DEADLINE and row.on_date is not None:
                fact = session.get_fact(row.item_id)
                key = (
                    self.instance.assistant.keys.get(fact.fact_key)
                    if fact and fact.fact_key
                    else None
                )
                if key is not None and key.lead_days is not None:
                    state = state_of(row.on_date, key.lead_days, self.instance.clock().date()).value
            if row.subject_id is not None and row.kind is not EntryKind.SUBJECT:
                found = session.get_subject(row.subject_id)
                subject = None if found is None else found.name
        return Hit(
            row.item_id,
            row.kind,
            row.title,
            row.scope_id,
            names.get(row.scope_id, ""),
            row.on_date,
            state,
            row.subject_id,
            subject,
            snippet,
            row.sensitive,
            sender,
        )

    # ── vectors (SRH-009) ───────────────────────────────────────────────────
    def embeds(self) -> bool:
        """Whether there is an embedding model to keep vectors with (SRH-009, LLM-021)."""
        return self.instance.llm.chosen_embedding() is not None

    def embed(self, interrupted: Callable[[], bool] = lambda: False) -> str:
        """The job ``search-embed``: vectors for entries without a current one (SRH-009)."""
        self.refresh()
        gateway = self.instance.llm.gateway
        if not self.embeds():
            return "no model for searching by meaning"
        done = 0
        chosen = self.instance.llm.chosen_embedding()
        model_key = "" if chosen is None else chosen.key
        local = chosen is not None and chosen.is_local
        started = self.monotonic()
        while not interrupted():
            if local and self.monotonic() - started >= EMBED_TURN_S:
                return f"embedded {done} items; the rest at the next run"
            with self._session() as session:
                pending = session.search_to_embed(
                    model_key, 1 if local else EMBED_BATCH, self._failed
                )
                sources = session.search_embed_sources(pending)
            if not pending:
                # only failed ones are left: the next run tries them again (SRH-021.b)
                self._failed.clear()
                break
            texts = [embed_text(*sources[i][1:]) for i in pending]
            try:
                got = gateway.embed(EMBED_WORKLOAD, texts, "job:" + EMBED_JOB)
            except GatewayError as exc:
                self._failed.update(pending)
                return f"embedded {done} items; then {exc.kind}"
            if not isinstance(got, Embedded):
                self._failed.update(pending)
                return f"embedded {done} items; then waiting: {got.reason}"
            with self._session() as session:
                for item_id, vector in zip(pending, got.vectors, strict=True):
                    session.search_put_vector(item_id, got.model_key, sources[item_id][0], vector)
            done += len(pending)
        return f"embedded {done} items"

    # ── the read tool (SRH-006, SRH-019) ────────────────────────────────────
    def core_tools(self) -> list[Tool]:
        kinds = [k.value for k in EntryKind]
        return [
            Tool(
                "search.find",
                "Searches documents (with their file text), todos, deadlines, facts, rules, "
                "people and things, mail, payments, history (what was done and why) and the "
                "user's earlier conversations by words and by meaning. Optionally narrow by "
                "kind, area id or subject id. Returns at most 20 results with their kind, id, "
                "title, area, date, state, subject, a mail's sender and a short piece of the "
                "matching text.",
                {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "text": {"type": "string", "minLength": 1, "maxLength": 200},
                        "kind": {"enum": kinds},
                        "scope_id": {"type": "integer", "minimum": 1},
                        "subject_id": {"type": "integer", "minimum": 1},
                    },
                    "required": ["text"],
                },
                Kind.READ,
                self._find,
            )
        ]

    def _find(self, call: Call) -> dict[str, Any]:
        """Never sensitive facts, at most 20 results of at most 200 characters (SRH-006)."""
        inputs = call.inputs
        user = call.context.get("user")
        conversation = call.context.get("conversation")
        found = self.search(
            str(inputs["text"]),
            kind=inputs.get("kind"),
            scope_id=inputs.get("scope_id"),
            subject_id=inputs.get("subject_id"),
            include_sensitive=False,
            actor=call.actor,
            limit=TOOL_LIMIT,
            near_scope=call.scope_id,
            user=user if isinstance(user, str) else None,
            exclude=frozenset({conversation}) if isinstance(conversation, int) else frozenset(),
        )
        results: list[dict[str, Any]] = []
        for hit in found.hits:
            result: dict[str, Any] = {
                "kind": hit.kind.value,
                "id": -hit.item_id if hit.kind is EntryKind.EPISODE else hit.item_id,
                "title": hit.title,
                "scope": hit.scope,
                "text": _plain(hit.snippet)[:TOOL_SNIPPET],
            }
            if hit.on_date is not None:
                result["date"] = hit.on_date.isoformat()
            if hit.state is not None:
                result["state"] = hit.state
            if hit.subject_id is not None and hit.subject is not None:
                result["subject"] = {"id": hit.subject_id, "name": hit.subject}
            if hit.sender is not None:
                result["sender"] = hit.sender
            results.append(result)
        return {"results": results, "counts": found.kinds}
