"""The minimal document archive on an instance: the ``archive`` module (documents/archive).

Filing has two halves. :meth:`ArchiveService.file` reads a file's text, asks
``document.extract_fields`` for its fields and requests ``archive.file`` with them, so the
workload call never runs inside a tool's store session. The tool stores the document once per
file of an item, keeps the file as a content-addressed encrypted object, and for a contract with
an end date records the fact ``contract.end_date``; once applied, it asks for the renewal todo
(ARC-002, ARC-004). Undo removes the document and its fact, never the object (P13).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from autodo.core.archive import fields as af
from autodo.core.archive.fields import (
    CONTRACT,
    CONTRACT_KEY,
    DOCUMENT_EXTRACT_FIELDS,
    DOCUMENT_KIND,
    FILE,
    FILED_FROM,
    FieldRejected,
    check_fields,
    fields_dict,
    interpret,
)
from autodo.core.assistant.links import CONFIRMED, LinkType
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.llm.router import Answered, GatewayError
from autodo.core.objects import ObjectStore
from autodo.core.scopes.modules import Module
from autodo.core.todos.rules import CREATE as TODO_CREATE
from autodo.ports.archive import Document, DocumentFields
from autodo.ports.scopes import Item, Outcome
from autodo.ports.text import TextExtractor

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.store import Attribution

DESCRIPTION = "Archive: documents filed from mail, with their type, date, counterparty and amount."
FACT_KIND = "fact"
WORKLOADS = (DOCUMENT_EXTRACT_FIELDS,)


class ActionRefused(Exception):
    """A document change a user may not make. The message is user-facing."""


class Filed(StrEnum):
    """What became of a request to file a file (MTR-011)."""

    DONE = "done"
    """Filed, proposed, already filed, or turned off: nothing left to do."""
    WAITING = "waiting"
    """The extraction waits for a model; try again on a later run."""


@dataclass(frozen=True, slots=True)
class FileSource:
    """One file of an item, as a module hands it to the archive."""

    item_id: int
    file_key: str
    filename: str
    mime: str
    data: bytes
    summary: dict[str, Any]
    """What the source item is (``from``, ``subject``, ``date``, ``text``), for the model."""
    text: str | None = None
    """The file's text when the caller has it already (a mail's body)."""


@dataclass(frozen=True, slots=True)
class DocumentView:
    document: Document
    scope: str
    source: Item | None
    source_scope: str


class ArchiveService:
    def __init__(self, instance: Instance, extractor: TextExtractor) -> None:
        self.instance = instance
        self.extractor = extractor

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _at(self, actor: str) -> Attribution:
        return self.instance.attribution(actor)

    def _objects(self) -> ObjectStore:
        return ObjectStore(self.instance.backend, self.instance.keys)

    # ── filing (ARC-002, ARC-003, MTR-011) ──────────────────────────────────
    def filed(self, item_id: int, file_key: str) -> int | None:
        with self._session() as session:
            return session.document_for(item_id, file_key)

    def file(
        self,
        actor: str,
        scope_id: int,
        source: FileSource,
        reason: str,
        call_ids: tuple[str, ...] = (),
    ) -> tuple[Filed, int | None]:
        """Extract a file's fields and request ``archive.file``; the action's id, if any."""
        if self.filed(source.item_id, source.file_key) is not None:
            return Filed.DONE, None
        sha = self._objects().put(source.data)
        text = (
            source.text
            if source.text is not None
            else self.extractor.text(source.data, source.mime)
        )
        context = self.instance.scopes.context(
            scope_id, DOCUMENT_EXTRACT_FIELDS.context_tokens
        ).text
        data = {
            "source": source.summary,
            "file": {
                "name": source.filename,
                "type": source.mime,
                "text": (text or "")[: af.TEXT_LIMIT],
            },
            "scope_context": context,
        }
        gateway = self.instance.llm.gateway
        found = DocumentFields()
        review: str | None
        call_id: str | None = None
        model: str | None = None
        try:
            outcome = gateway.call(DOCUMENT_EXTRACT_FIELDS.name, data, actor, scope=scope_id)
        except GatewayError as exc:
            review = exc.kind
        else:
            if not isinstance(outcome, Answered):
                return Filed.WAITING, None
            got = interpret(outcome.output, gateway.policy(DOCUMENT_EXTRACT_FIELDS).threshold_pm)
            found, review = got.fields, got.review
            call_id, model = outcome.call_id, outcome.connection
            with self._session() as session:
                session.keep_input(
                    outcome.call_id, DOCUMENT_EXTRACT_FIELDS.name, data, self.instance.clock()
                )
        title = found.title or str(source.summary.get("subject") or "") or source.filename
        inputs: dict[str, Any] = {
            "source_item": source.item_id,
            "file_key": source.file_key,
            "filename": source.filename,
            "mime": source.mime,
            "object_sha": sha,
            "size": len(source.data),
            "fields": fields_dict(dataclasses.replace(found, title=title[: af.TITLE_MAX])),
        }
        if review is not None:
            inputs["review"] = review
        if call_id is not None:
            inputs["call_id"] = call_id
            inputs["model"] = model or ""
        calls = (*call_ids, *((call_id,) if call_id else ()))
        done = self.instance.assistant.request(
            FILE, scope_id, inputs, reason, call_ids=calls, context_items=(source.item_id,)
        )
        return Filed.DONE, done.action_id

    # ── the tool (ARC-002, ARC-004) ─────────────────────────────────────────
    def _run(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        i = call.inputs
        source_item, file_key = int(i["source_item"]), str(i["file_key"])
        existing = session.document_for(source_item, file_key)
        if existing is not None:
            return {"item_id": existing, "document_id": existing, "existing": True}
        source = session.get_item(source_item)
        if source is None or source.deleted_at is not None:
            raise ActionRefused("there is no such item to file from")
        try:
            found = check_fields(dict(i["fields"]))
        except FieldRejected as exc:
            raise ActionRefused(str(exc)) from None
        title = found.title or str(i["filename"])
        found = dataclasses.replace(found, title=title)
        item_id = session.add_item(call.scope_id, DOCUMENT_KIND, title, FILE, call.actor, call.at)
        if i.get("call_id"):
            session.set_item_call(item_id, str(i["call_id"]))
        session.add_document(
            item_id,
            found,
            source_item,
            file_key,
            str(i["filename"]),
            str(i["mime"]),
            str(i["object_sha"]),
            int(i["size"]),
            str(i["review"]) if i.get("review") else None,
            str(i["call_id"]) if i.get("call_id") else None,
            str(i["model"]) if i.get("model") else None,
            call.at,
        )
        self.instance.assistant.link_types.check(
            FILED_FROM, DOCUMENT_KIND, source.kind, item_id == source_item
        )
        session.add_link(item_id, source_item, FILED_FROM, 1000, CONFIRMED, call.at)
        fact = self._contract_fact(session, item_id, call.scope_id, found, call.at)
        return {"item_id": item_id, "document_id": item_id, "fact_id": fact}

    @staticmethod
    def _contract_fact(
        session: SqliteSession,
        item_id: int,
        scope_id: int,
        found: DocumentFields,
        at: Attribution,
    ) -> int | None:
        """A contract's end date becomes the fact ``contract.end_date`` (ARC-004)."""
        old = session.document_fact(item_id)
        if old is not None:
            session.delete_item(old, at.at)
            session.set_document_fact(item_id, None)
        if found.doc_type != CONTRACT or found.end_date is None:
            return None
        text = f"{found.title} ends {found.end_date.isoformat()}"
        source = f"{DOCUMENT_KIND}:{item_id}"
        fact = session.add_item(scope_id, FACT_KIND, found.title, source, at.actor, at)
        session.add_fact(
            fact,
            text,
            1000,
            CONTRACT_KEY.sensitive,
            None,
            at,
            fact_key=CONTRACT_KEY.name,
            value=found.end_date.isoformat(),
        )
        session.set_document_fact(item_id, fact)
        return fact

    def _after(self, call: Call, result: Mapping[str, Any]) -> None:
        """A filed contract with an end date asks for its renewal todo (ARC-004)."""
        if result.get("existing") or not result.get("fact_id"):
            return
        doc_id = int(result["document_id"])
        with self._session() as session:
            found = session.get_document(doc_id)
        if found is None or found.end_date is None:
            return
        due = found.end_date - timedelta(days=af.CONTRACT_LEAD_DAYS)
        inputs: dict[str, Any] = {
            "title": af.RENEWAL_TITLE.format(title=found.title)[:200],
            "due": due.isoformat(),
            "follows_up": doc_id,
            "source": FILE,
        }
        self.instance.assistant.request(
            TODO_CREATE,
            found.scope_id,
            inputs,
            f"the contract {found.title} ends {found.end_date.isoformat()}",
            context_items=(doc_id,),
        )

    def _remove(self, call: Call, result: Mapping[str, Any]) -> None:
        if result.get("existing"):
            return
        session: SqliteSession = call.session
        item_id = int(result["document_id"])
        fact = session.document_fact(item_id)
        if fact is not None:
            session.delete_item(fact, call.at.at)
        for link in session.links_of(item_id):
            if link.type == FILED_FROM:
                session.remove_link(link.id)
        session.remove_document(item_id)
        session.delete_item(item_id, call.at.at)

    @staticmethod
    def _describe(call: Call) -> str:
        raw = call.inputs.get("fields")
        found: Mapping[str, Any] = raw if isinstance(raw, Mapping) else {}  # pyright: ignore[reportUnknownVariableType]
        kind = found.get("type") or "document"
        return f"File the {kind} “{found.get('title') or call.inputs.get('filename', '')}”"

    def module(self) -> Module:
        return Module(
            "archive",
            DESCRIPTION,
            tools=(self._tool(),),
            keys=(CONTRACT_KEY,),
            link_types=(
                LinkType(
                    FILED_FROM, "The document was filed from the other item.", (DOCUMENT_KIND,)
                ),
            ),
            workloads=WORKLOADS,
        )

    def _tool(self) -> Tool:
        return Tool(
            FILE,
            "Files one file of an item as a document, once, with its extracted fields.",
            {
                "type": "object",
                "properties": {
                    "source_item": {"type": "integer"},
                    "file_key": {"type": "string", "minLength": 1},
                    "filename": {"type": "string"},
                    "mime": {"type": "string"},
                    "object_sha": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                    "size": {"type": "integer", "minimum": 0},
                    "fields": {"type": "object"},
                    "review": {"type": "string"},
                    "call_id": {"type": "string"},
                    "model": {"type": "string"},
                },
                "required": [
                    "source_item",
                    "file_key",
                    "filename",
                    "mime",
                    "object_sha",
                    "size",
                    "fields",
                ],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._remove,
            describe=self._describe,
            after=self._after,
        )

    # ── reading (ARC-005) ───────────────────────────────────────────────────
    def documents(
        self, scope_ids: list[int] | None = None, doc_type: str | None = None, finance: bool = False
    ) -> list[Document]:
        with self._session() as session:
            return session.documents(scope_ids, doc_type, finance)

    def document(self, item_id: int) -> Document:
        with self._session() as session:
            found = session.get_document(item_id)
        if found is None:
            raise ActionRefused("there is no such document")
        return found

    def documents_from(self, item_id: int) -> list[Document]:
        with self._session() as session:
            return session.documents_from(item_id)

    def view(self, item_id: int) -> DocumentView:
        found = self.document(item_id)
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        with self._session() as session:
            source = session.get_item(found.source_item)
        if source is not None and source.deleted_at is not None:
            source = None
        return DocumentView(
            found,
            names.get(found.scope_id, "?"),
            source,
            names.get(source.scope_id, "?") if source else "",
        )

    def content(self, item_id: int) -> tuple[Document, bytes]:
        found = self.document(item_id)
        return found, self._objects().get(found.object_sha)

    # ── corrections (ARC-005) ───────────────────────────────────────────────
    def set_fields(self, by: str, item_id: int, form: Mapping[str, str]) -> None:
        found = self.document(item_id)
        try:
            new = check_fields(dict(form))
        except FieldRejected as exc:
            raise ActionRefused(str(exc)) from None
        if not new.title:
            raise ActionRefused("a document needs a title")
        old = DocumentFields(
            found.doc_type,
            found.title,
            found.date,
            found.counterparty,
            found.amount_minor,
            found.currency,
            found.end_date,
        )
        if new == old:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_document_fields(item_id, new, None, at)
            if (new.doc_type, new.end_date, new.title) != (old.doc_type, old.end_date, old.title):
                self._contract_fact(session, item_id, found.scope_id, new, at)
            session.add_event(
                at,
                "document",
                f"{by} changed the fields of the document “{found.title}”",
                str(item_id),
            )
            if found.call_id is None:
                return
            session.add_episode(
                found.scope_id,
                item_id,
                f"document “{found.title}”",
                "fields corrected by the user",
                Outcome.CORRECTED,
                at,
            )
            session.set_feedback(found.call_id, by, "disagree", at.at)
            self.instance.llm.keep_case(session, found.call_id, fields_dict(new), at.at)
