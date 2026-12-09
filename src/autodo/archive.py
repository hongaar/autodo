"""The document archive on an instance: the ``archive`` module (documents/archive).

Filing has two halves. :meth:`ArchiveService.file` reads a file's text, with local OCR for
scans and photos (ARC-010), bootstraps the scope's folders when it has none (ARC-007), asks
``document.extract_fields`` for its fields, folder and the document it supersedes, and requests
``archive.file`` with them, so no workload call runs inside a tool's store session. The tool
stores the document once per file of an item, in its folder or its subject's folder (ARC-008,
ARC-009), keeps the file as a content-addressed encrypted object, links what it supersedes
(ARC-011), and for a contract with an end date records the fact ``contract.end_date``, a
deadline that gets its renewal todo from the deadlines (ARC-004, TSK-003). Undo removes the
document, what it linked and the folders it made, never an object (P13).
"""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from autodo.core.archive import fields as af
from autodo.core.archive.fields import (
    ARCHIVE_TAXONOMY,
    CONTRACT,
    CONTRACT_KEY,
    DOC_TYPES,
    DOCUMENT_EXTRACT_FIELDS,
    DOCUMENT_KIND,
    FILE,
    FILED_FROM,
    TAXONOMY_MAX,
    TAXONOMY_MIN,
    FieldRejected,
    check_fields,
    fields_dict,
    interpret,
)
from autodo.core.archive.folders import (
    FolderRejected,
    Tree,
    check_name,
    names_of,
    resolve,
    subject_folder,
)
from autodo.core.archive.retention import keep_until, kept
from autodo.core.assistant.links import ABOUT, CONFIRMED, LinkType
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Place, Tool
from autodo.core.llm.router import Answered, GatewayError
from autodo.core.objects import ObjectStore
from autodo.core.scopes.modules import Module
from autodo.ports.archive import Document, DocumentFields, Folder
from autodo.ports.assistant import ASSISTANT
from autodo.ports.ocr import ocr_type
from autodo.ports.scopes import Item, Outcome
from autodo.ports.text import TextExtractor

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.ocr import OcrEngine
    from autodo.ports.store import Attribution

log = logging.getLogger(__name__)
DESCRIPTION = (
    "Archive: documents filed from mail in folders, with their type, date, counterparty and amount."
)
FACT_KIND = "fact"
SUBJECT_KIND = "subject"
SUPERSEDES = "supersedes"
FOLDERS = "archive.folders"
REMOVE = "archive.remove"
SUPERSEDE = "archive.supersede"
WORKLOADS = (DOCUMENT_EXTRACT_FIELDS, ARCHIVE_TAXONOMY)
EARLIER_MAX = 10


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
    """The file's text when the caller has it already (a mail's body, or read by the inbox)."""
    ocr_pdf: bytes | None = None
    """The OCRed PDF when the caller already ran OCR to get ``text`` (ARC-010)."""


@dataclass(frozen=True, slots=True)
class FolderRow:
    id: int
    path: str
    name: str
    depth: int
    parent_id: int | None
    subject_id: int | None
    documents: int


@dataclass(frozen=True, slots=True)
class DocumentView:
    document: Document
    scope: str
    source: Item | None
    source_scope: str
    folder: str = ""
    keep_until: date | None = None
    successor: Document | None = None
    predecessors: tuple[Document, ...] = ()
    folders: tuple[FolderRow, ...] = ()
    others: tuple[Document, ...] = ()
    """Documents of the same scope it could supersede."""


@dataclass(frozen=True, slots=True)
class Listing:
    documents: list[Document]
    paths: dict[int, str]
    """Document → its folder's path."""
    superseded: set[int]
    keep: dict[int, date]


class ArchiveService:
    def __init__(self, instance: Instance, extractor: TextExtractor, ocr: OcrEngine) -> None:
        self.instance = instance
        self.extractor = extractor
        self.ocr = ocr
        self.listeners: list[Callable[[int], None]] = []

    def listen(self, listener: Callable[[int], None]) -> None:
        """Hear of each document a filing added (reconciliation, REC-004)."""
        self.listeners.append(listener)

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _at(self, actor: str) -> Attribution:
        return self.instance.attribution(actor)

    def _objects(self) -> ObjectStore:
        return ObjectStore(self.instance.backend, self.instance.keys)

    def today(self) -> date:
        return self.instance.clock().date()

    # ── folders (ARC-006, ARC-009) ──────────────────────────────────────────
    @staticmethod
    def _subject_names(session: SqliteSession) -> dict[int, str]:
        """Each subject's shown name, following merges (ARC-009.b)."""
        every = {s.item_id: s for s in session.subjects(include_merged=True)}
        names: dict[int, str] = {}
        for subject_id, subject in every.items():
            seen: set[int] = set()
            current = subject
            while current.merged_into is not None and current.merged_into in every:
                if current.item_id in seen:
                    break
                seen.add(current.item_id)
                current = every[current.merged_into]
            names[subject_id] = current.name
        return names

    def _tree(self, session: SqliteSession, scope_id: int) -> Tree:
        return Tree(session.folders(scope_id), self._subject_names(session))

    def tree(self, scope_id: int) -> Tree:
        with self._session() as session:
            return self._tree(session, scope_id)

    def folder_rows(self, scope_id: int) -> list[FolderRow]:
        with self._session() as session:
            tree = self._tree(session, scope_id)
            return [
                FolderRow(
                    i,
                    tree.path(i),
                    tree.name(i),
                    tree.depth(i),
                    tree.folders[i].parent_id,
                    tree.folders[i].subject_id,
                    session.folder_documents(i),
                )
                for i in tree.ordered()
            ]

    def _folder(self, session: SqliteSession, folder_id: int) -> Folder:
        found = session.get_folder(folder_id)
        if found is None:
            raise ActionRefused("there is no such folder")
        return found

    def _audit(self, session: SqliteSession, by: str, kind: str, text: str, scope: int) -> None:
        name = self.instance.scopes.scope(scope).name
        session.add_event(self._at(f"user:{by}"), kind, text, name)

    def create_folder(self, by: str, scope_id: int, parent_id: int | None, name: str) -> int:
        self.instance.scopes.scope(scope_id)
        with self._session() as session:
            tree = self._tree(session, scope_id)
            try:
                name = check_name(name)
                tree.check_place(parent_id, name)
            except FolderRejected as exc:
                raise ActionRefused(str(exc)) from None
            made = session.add_folder(scope_id, parent_id, name, None, self._at(f"user:{by}"))
            path = self._tree(session, scope_id).path(made)
            self._audit(session, by, "folder", f"{by} created the folder {path}", scope_id)
            return made

    def rename_folder(self, by: str, folder_id: int, name: str) -> None:
        with self._session() as session:
            found = self._folder(session, folder_id)
            tree = self._tree(session, found.scope_id)
            if found.subject_id is not None:
                raise ActionRefused("a subject's folder shows the subject's name")
            try:
                name = check_name(name)
                tree.check_place(found.parent_id, name, folder_id)
            except FolderRejected as exc:
                raise ActionRefused(str(exc)) from None
            old = tree.path(folder_id)
            session.rename_folder(folder_id, name)
            new = self._tree(session, found.scope_id).path(folder_id)
            text = f"{by} renamed the folder {old} to {new}"
            self._audit(session, by, "folder", text, found.scope_id)

    def move_folder(self, by: str, folder_id: int, parent_id: int | None) -> None:
        with self._session() as session:
            found = self._folder(session, folder_id)
            tree = self._tree(session, found.scope_id)
            try:
                tree.check_place(parent_id, tree.name(folder_id), folder_id)
            except FolderRejected as exc:
                raise ActionRefused(str(exc)) from None
            old = tree.path(folder_id)
            session.move_folder(folder_id, parent_id)
            new = self._tree(session, found.scope_id).path(folder_id)
            text = f"{by} moved the folder {old} to {new}"
            self._audit(session, by, "folder", text, found.scope_id)

    def remove_folder(self, by: str, folder_id: int) -> None:
        """Only an empty folder goes (ARC-006.b)."""
        with self._session() as session:
            found = self._folder(session, folder_id)
            tree = self._tree(session, found.scope_id)
            documents = session.folder_documents(folder_id)
            children = len(tree.children(folder_id))
            if documents or children:
                held = FOLDER_HOLDS[_form(documents), _form(children)]
                path = tree.path(folder_id)
                raise ActionRefused(held.format(path=path, documents=documents, folders=children))
            path = tree.path(folder_id)
            session.remove_folders([folder_id])
            self._audit(session, by, "folder", f"{by} removed the folder {path}", found.scope_id)

    # ── filing (ARC-002, ARC-003, ARC-007 to ARC-011, MTR-011) ──────────────
    def filed(self, item_id: int, file_key: str) -> int | None:
        with self._session() as session:
            return session.document_for(item_id, file_key)

    def _read(self, source: FileSource) -> tuple[str | None, bytes | None]:
        """The file's text, and the OCRed PDF when OCR had to read it (ARC-010)."""
        if source.text is not None:
            return source.text, source.ocr_pdf
        return self.read_text(source.filename, source.mime, source.data)

    def read_text(self, filename: str, mime: str, data: bytes) -> tuple[str | None, bytes | None]:
        """A file's text, read locally, and the OCRed PDF when OCR had to read it (ARC-010)."""
        text = self.extractor.text(data, mime)
        if text:
            return text, None
        kind = ocr_type(mime, filename)
        if kind is None:
            return None, None
        got = self.ocr.ocr(data, kind)
        if got is None or not got.text.strip():
            return None, None
        return got.text, got.pdf

    def _bootstrap(self, actor: str, scope_id: int) -> None:
        """A scope without folders gets a starter set first (ARC-007)."""
        with self._session() as session:
            if session.folders(scope_id):
                return
        context = self.instance.scopes.context(
            scope_id, ARCHIVE_TAXONOMY.context_tokens, ARCHIVE_TAXONOMY.name
        ).text
        data = {"scope_context": context, "types": list(DOC_TYPES)}
        gateway = self.instance.llm.gateway
        try:
            outcome = gateway.call(ARCHIVE_TAXONOMY.name, data, actor, scope=scope_id)
        except GatewayError:
            return
        if not isinstance(outcome, Answered):
            return
        confidence = round(float(outcome.output.get("confidence", 0)) * 1000)
        if confidence < gateway.policy(ARCHIVE_TAXONOMY).threshold_pm:
            return
        names = names_of(outcome.output.get("folders"), TAXONOMY_MIN, TAXONOMY_MAX, check_name)
        if names is None:
            return
        with self._session() as session:
            session.keep_input(outcome.call_id, ARCHIVE_TAXONOMY.name, data, self.instance.clock())
        self.instance.assistant.request(
            FOLDERS,
            scope_id,
            {"names": names},
            "the archive of this area has no folders yet",
            call_ids=(outcome.call_id,),
        )

    def _earlier(
        self, scope_id: int, text: str, summary: Mapping[str, Any]
    ) -> list[dict[str, Any]]:
        """Up to 10 newest documents whose counterparty the new one names (ARC-011)."""
        said = " ".join(
            [text, str(summary.get("from") or ""), str(summary.get("subject") or "")]
        ).casefold()
        found: list[dict[str, Any]] = []
        for d in self.documents([scope_id]):
            if d.counterparty and d.counterparty.casefold() in said:
                found.append(
                    {
                        "id": d.item_id,
                        "title": d.title,
                        "type": d.doc_type,
                        "date": d.date.isoformat() if d.date else "",
                    }
                )
            if len(found) == EARLIER_MAX:
                break
        return found

    def _subjects_of(self, item_id: int, scope_id: int) -> list[int]:
        """The subjects of the document's scope that the source item is ``about`` (ARC-009)."""
        with self._session() as session:
            found: list[int] = []
            for link in session.links_of(item_id):
                if link.type != ABOUT or link.from_item != item_id:
                    continue
                subject = session.get_subject(link.to_item)
                if subject is not None and subject.scope_id == scope_id:
                    found.append(subject.item_id)
            return sorted(set(found))

    def file(
        self,
        actor: str,
        scope_id: int,
        source: FileSource,
        reason: str,
        call_ids: tuple[str, ...] = (),
        by: str = ASSISTANT,
    ) -> tuple[Filed, int | None]:
        """Extract a file's fields and request ``archive.file``; the action's id, if any.
        ``by`` is who files it: the assistant, or a user who added the file (INB-005)."""
        if self.filed(source.item_id, source.file_key) is not None:
            return Filed.DONE, None
        objects = self._objects()
        sha = objects.put(source.data)
        text, scanned = self._read(source)
        ocr_sha = objects.put(scanned) if scanned is not None else None
        self._bootstrap(actor, scope_id)
        tree = self.tree(scope_id)
        earlier = self._earlier(scope_id, text or "", source.summary)
        context = self.instance.scopes.context(
            scope_id, DOCUMENT_EXTRACT_FIELDS.context_tokens, DOCUMENT_EXTRACT_FIELDS.name
        ).text
        data = {
            "source": source.summary,
            "file": {
                "name": source.filename,
                "type": source.mime,
                "text": (text or "")[: af.TEXT_LIMIT],
            },
            "scope_context": context,
            "folders": [tree.path(i) for i in tree.ordered()],
            "earlier": earlier,
        }
        gateway = self.instance.llm.gateway
        found = DocumentFields()
        review: str | None
        folder, supersedes = "", None
        vat: dict[str, Any] | None = None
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
            folder, supersedes, vat = got.folder, got.supersedes, got.vat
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
        if ocr_sha is not None:
            inputs["ocr_sha"] = ocr_sha
        if folder:
            inputs["folder"] = folder
        if supersedes is not None and supersedes in {e["id"] for e in earlier}:
            inputs["supersedes"] = supersedes
        subjects = self._subjects_of(source.item_id, scope_id)
        if subjects:
            inputs["subjects"] = subjects
        if review is not None:
            inputs["review"] = review
        if vat is not None:
            inputs["vat"] = vat
        if call_id is not None:
            inputs["call_id"] = call_id
            inputs["model"] = model or ""
        calls = (*call_ids, *((call_id,) if call_id else ()))
        done = self.instance.assistant.request(
            FILE,
            scope_id,
            inputs,
            reason,
            actor=by,
            call_ids=calls,
            context_items=(source.item_id,),
        )
        return Filed.DONE, done.action_id

    # ── the tools (ARC-002, ARC-004, ARC-007, ARC-011, ARC-012) ─────────────
    def _place(
        self, session: SqliteSession, call: Call, subjects: list[int]
    ) -> tuple[int | None, list[int]]:
        """The document's folder, and the folders made for it (ARC-008, ARC-009)."""
        made: list[int] = []
        tree = self._tree(session, call.scope_id)
        within: int | None = None
        if len(subjects) == 1:
            within = subject_folder(tree, subjects[0])
            if within is None:
                within = session.add_folder(call.scope_id, None, None, subjects[0], call.at)
                made.append(within)
                tree = self._tree(session, call.scope_id)
        place = resolve(tree, str(call.inputs.get("folder") or ""), within)
        if place.is_new:
            new = session.add_folder(call.scope_id, place.new_parent, place.new_name, None, call.at)
            made.append(new)
            return new, made
        return place.folder_id if place.folder_id is not None else within, made

    def _live_subjects(self, session: SqliteSession, call: Call) -> list[int]:
        found: list[int] = []
        for value in _ints(call.inputs.get("subjects")):
            subject = session.get_subject(value)
            if subject is not None and subject.scope_id == call.scope_id:
                found.append(subject.item_id)
        return found

    def _supersede(
        self, session: SqliteSession, new_id: int, old_id: int, scope_id: int, at: Attribution
    ) -> dict[str, Any]:
        """Link ``new_id`` supersedes ``old_id``; a contract's fact is replaced (ARC-011)."""
        old = session.get_document(old_id)
        if old is None or old.scope_id != scope_id or old_id == new_id:
            return {}
        link = session.add_link(new_id, old_id, SUPERSEDES, 1000, CONFIRMED, at)
        done: dict[str, Any] = {"supersedes_link": link}
        old_fact, new_fact = session.document_fact(old_id), session.document_fact(new_id)
        if old_fact is not None and new_fact is not None:
            session.set_fact_replaced(old_fact, new_fact)
            done["replaced_fact"] = old_fact
        return done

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
        subjects = self._live_subjects(session, call)
        folder_id, made = self._place(session, call, subjects)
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
            folder_id=folder_id,
            ocr_sha=str(i["ocr_sha"]) if i.get("ocr_sha") else None,
            vat=dict(i["vat"]) if isinstance(i.get("vat"), dict) else None,
        )
        self.instance.assistant.link_types.check(
            FILED_FROM, DOCUMENT_KIND, source.kind, item_id == source_item
        )
        session.add_link(item_id, source_item, FILED_FROM, 1000, CONFIRMED, call.at)
        about: list[int] = []
        for subject_id in subjects:
            if session.find_link(item_id, subject_id, ABOUT) is None:
                about.append(session.add_link(item_id, subject_id, ABOUT, 1000, CONFIRMED, call.at))
        fact = self._contract_fact(session, item_id, call.scope_id, found, call.at)
        result: dict[str, Any] = {
            "item_id": item_id,
            "document_id": item_id,
            "fact_id": fact,
            "folder_id": folder_id,
            "folders": made,
            "about": about,
        }
        old = i.get("supersedes")
        if isinstance(old, int):
            result |= self._supersede(session, item_id, old, call.scope_id, call.at)
        return result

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
        """A filed contract with an end date is a deadline; it gets its todo there (ARC-004).
        A replaced contract fact settles the old one's todo (ARC-011, TSK-005). Listeners hear
        of the new document (REC-004)."""
        if result.get("existing"):
            return
        document = result.get("document_id")
        if isinstance(document, int):
            for listener in self.listeners:
                listener(document)
        if not (result.get("fact_id") or result.get("replaced_fact")):
            return
        self.instance.deadlines.check()

    @staticmethod
    def _empty_folders(session: SqliteSession, folder_ids: list[int]) -> None:
        """Remove folders an action made, deepest first, while they hold nothing (ARC-002.c)."""
        for folder_id in reversed(folder_ids):
            found = session.get_folder(folder_id)
            if found is None or session.folder_documents(folder_id):
                continue
            if any(f.parent_id == folder_id for f in session.folders(found.scope_id)):
                continue
            session.remove_folders([folder_id])

    def _remove(self, call: Call, result: Mapping[str, Any]) -> None:
        if result.get("existing"):
            return
        session: SqliteSession = call.session
        item_id = int(result["document_id"])
        replaced = result.get("replaced_fact")
        if isinstance(replaced, int):
            session.set_fact_replaced(replaced, None)
        fact = session.document_fact(item_id)
        if fact is not None:
            session.delete_item(fact, call.at.at)
        for link in session.links_of(item_id):
            if link.from_item == item_id and link.type in (FILED_FROM, ABOUT, SUPERSEDES):
                session.remove_link(link.id)
        session.remove_document(item_id)
        session.delete_item(item_id, call.at.at)
        self._empty_folders(session, _ints(result.get("folders")))

    @staticmethod
    def _describe(call: Call) -> str:
        raw = call.inputs.get("fields")
        found: Mapping[str, Any] = raw if isinstance(raw, Mapping) else {}  # pyright: ignore[reportUnknownVariableType]
        kind = found.get("type") or "document"
        return f"File the {kind} “{found.get('title') or call.inputs.get('filename', '')}”"

    # archive.folders (ARC-007)
    def _run_folders(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        if session.folders(call.scope_id):
            return {"folders": [], "existing": True}
        tree = self._tree(session, call.scope_id)
        made: list[int] = []
        raw_names: list[object] = list(call.inputs["names"])
        for raw in raw_names:
            try:
                name = check_name(str(raw))
                tree.check_place(None, name)
            except FolderRejected:
                continue
            made.append(session.add_folder(call.scope_id, None, name, None, call.at))
            tree = self._tree(session, call.scope_id)
        return {"folders": made}

    def _remove_folders(self, call: Call, result: Mapping[str, Any]) -> None:
        """Undoing the bootstrap removes its folders; their documents go to ``Unsorted``."""
        session: SqliteSession = call.session
        tree = self._tree(session, call.scope_id)
        gone: list[int] = []
        for folder_id in _ints(result.get("folders")):
            if folder_id in tree.folders:
                gone += tree.subtree(folder_id)
        session.remove_folders(gone)

    @staticmethod
    def _describe_folders(call: Call) -> str:
        names: list[object] = list(call.inputs.get("names") or [])
        return "Create the folders " + ", ".join(str(n) for n in names)

    # archive.remove (ARC-012)
    def _run_remove(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        item_id = int(call.inputs["document_id"])
        found = session.get_document(item_id)
        if found is None or found.scope_id != call.scope_id:
            raise ActionRefused("there is no such document")
        until = kept(found, call.at.at.date())
        if until is not None:
            raise ActionRefused(
                f"“{found.title}” is a business record, kept until {until.isoformat()}"
            )
        session.delete_item(item_id, call.at.at)
        fact = session.document_fact(item_id)
        if fact is not None:
            session.delete_item(fact, call.at.at)
        return {"item_id": item_id, "document_id": item_id, "fact_id": fact}

    @staticmethod
    def _restore(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        session.restore_item(int(result["document_id"]))
        fact = result.get("fact_id")
        if isinstance(fact, int):
            session.restore_item(fact)

    @staticmethod
    def _describe_remove(call: Call) -> str:
        return f"Remove the document {call.inputs.get('document_id')}"

    # archive.supersede (ARC-011)
    def _run_supersede(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        item_id = int(call.inputs["document_id"])
        found = session.get_document(item_id)
        if found is None or found.scope_id != call.scope_id:
            raise ActionRefused("there is no such document")
        cleared: list[int] = []
        unreplaced: list[int] = []
        new_fact = session.document_fact(item_id)
        for link in session.links_of(item_id):
            if link.type != SUPERSEDES or link.from_item != item_id:
                continue
            old_fact = session.document_fact(link.to_item)
            if old_fact is not None and new_fact is not None:
                session.set_fact_replaced(old_fact, None)
                unreplaced.append(old_fact)
            session.remove_link(link.id)
            cleared.append(link.to_item)
        result: dict[str, Any] = {"item_id": item_id, "cleared": cleared, "unreplaced": unreplaced}
        old = call.inputs.get("supersedes")
        if isinstance(old, int):
            other = session.get_document(old)
            if other is None or other.scope_id != call.scope_id or old == item_id:
                raise ActionRefused("choose another document of the same area")
            result |= self._supersede(session, item_id, old, call.scope_id, call.at)
        return result

    def _unsupersede(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        item_id = int(result["item_id"])
        link = result.get("supersedes_link")
        if isinstance(link, int):
            session.remove_link(link)
        replaced = result.get("replaced_fact")
        if isinstance(replaced, int):
            session.set_fact_replaced(replaced, None)
        new_fact = session.document_fact(item_id)
        for old in _ints(result.get("cleared")):
            session.add_link(item_id, old, SUPERSEDES, 1000, CONFIRMED, call.at)
        for fact in _ints(result.get("unreplaced")):
            if new_fact is not None:
                session.set_fact_replaced(fact, new_fact)

    @staticmethod
    def _describe_supersede(call: Call) -> str:
        old = call.inputs.get("supersedes")
        doc = call.inputs.get("document_id")
        if old is None:
            return f"Clear what document {doc} supersedes"
        return f"Mark document {doc} as superseding document {old}"

    def module(self) -> Module:
        return Module(
            "archive",
            DESCRIPTION,
            tools=(
                self._tool(),
                self._folders_tool(),
                self._remove_tool(),
                self._supersede_tool(),
            ),
            keys=(CONTRACT_KEY,),
            link_types=(
                LinkType(
                    FILED_FROM, "The document was filed from the other item.", (DOCUMENT_KIND,)
                ),
                LinkType(
                    SUPERSEDES,
                    "The document replaces the other, older document.",
                    (DOCUMENT_KIND,),
                    (DOCUMENT_KIND,),
                ),
            ),
            workloads=WORKLOADS,
        )

    def _tool(self) -> Tool:
        return Tool(
            FILE,
            "Files one file of an item as a document, once, with its extracted fields, in its "
            "folder.",
            {
                "type": "object",
                "properties": {
                    "source_item": {"type": "integer"},
                    "file_key": {"type": "string", "minLength": 1},
                    "filename": {"type": "string"},
                    "mime": {"type": "string"},
                    "object_sha": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                    "ocr_sha": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                    "size": {"type": "integer", "minimum": 0},
                    "fields": {"type": "object"},
                    "folder": {"type": "string", "maxLength": 400},
                    "supersedes": {"type": "integer"},
                    "subjects": {"type": "array", "items": {"type": "integer"}},
                    "review": {"type": "string"},
                    "vat": {"type": "object"},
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
            place=Place.PAPERS,
            code="file_paper",
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._remove,
            describe=self._describe,
            after=self._after,
        )

    def _folders_tool(self) -> Tool:
        return Tool(
            FOLDERS,
            "Creates the first top-level folders of an area's archive.",
            {
                "type": "object",
                "properties": {
                    "names": {
                        "type": "array",
                        "items": {"type": "string", "minLength": 1, "maxLength": 80},
                        "minItems": 1,
                        "maxItems": TAXONOMY_MAX,
                    }
                },
                "required": ["names"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_folders,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._remove_folders,
            describe=self._describe_folders,
        )

    def _remove_tool(self) -> Tool:
        return Tool(
            REMOVE,
            "Removes a document from the archive; business records stay until their "
            "keep-until date.",
            {
                "type": "object",
                "properties": {"document_id": {"type": "integer"}},
                "required": ["document_id"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_remove,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._restore,
            describe=self._describe_remove,
        )

    def _supersede_tool(self) -> Tool:
        return Tool(
            SUPERSEDE,
            "Sets or clears which older document a document supersedes.",
            {
                "type": "object",
                "properties": {
                    "document_id": {"type": "integer"},
                    "supersedes": {"type": ["integer", "null"]},
                },
                "required": ["document_id", "supersedes"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_supersede,
            effect=Effect.INTERNAL,
            default_level=Level.ACT,
            inverse=self._unsupersede,
            describe=self._describe_supersede,
        )

    # ── reading (ARC-005, ARC-011, ARC-012) ─────────────────────────────────
    def documents(
        self, scope_ids: list[int] | None = None, doc_type: str | None = None, finance: bool = False
    ) -> list[Document]:
        with self._session() as session:
            return session.documents(scope_ids, doc_type, finance)

    def listing(
        self,
        scope_ids: list[int] | None = None,
        doc_type: str | None = None,
        finance: bool = False,
        folder: int | None = None,
        unsorted: bool = False,
        superseded: bool = False,
    ) -> Listing:
        """The documents page: hiding superseded ones unless asked (ARC-005, ARC-011.c)."""
        with self._session() as session:
            found = session.documents(scope_ids, doc_type, finance)
            old = {older for _newer, older in session.supersedes_pairs()}
            trees: dict[int, Tree] = {}
            for d in found:
                if d.scope_id not in trees:
                    trees[d.scope_id] = self._tree(session, d.scope_id)
        if not superseded:
            found = [d for d in found if d.item_id not in old]
        if unsorted:
            found = [d for d in found if d.folder_id is None]
        elif folder is not None:
            found = [d for d in found if trees[d.scope_id].inside(d.folder_id, folder)]
        paths = {d.item_id: trees[d.scope_id].path(d.folder_id) for d in found}
        keep = {d.item_id: k for d in found if (k := keep_until(d)) is not None}
        return Listing(found, paths, old, keep)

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
            pairs = session.supersedes_pairs()
            tree = self._tree(session, found.scope_id)
            successor_id = next((n for n, o in pairs if o == item_id), None)
            successor = session.get_document(successor_id) if successor_id else None
            olders = [session.get_document(o) for n, o in pairs if n == item_id]
        if source is not None and source.deleted_at is not None:
            source = None
        others = tuple(d for d in self.documents([found.scope_id]) if d.item_id != item_id)
        return DocumentView(
            found,
            names.get(found.scope_id, "?"),
            source,
            names.get(source.scope_id, "?") if source else "",
            tree.path(found.folder_id),
            keep_until(found),
            successor,
            tuple(d for d in olders if d is not None),
            tuple(self.folder_rows(found.scope_id)),
            others,
        )

    def content(self, item_id: int) -> tuple[Document, bytes]:
        found = self.document(item_id)
        return found, self._objects().get(found.object_sha)

    def searchable_text(self, doc: Document) -> str:
        """A filed document's text for the search index, read locally without OCR: from its
        OCRed copy when it has one, else from the file (SRH-001, design D4)."""
        try:
            if doc.ocr_sha is not None:
                return (
                    self.extractor.text(self._objects().get(doc.ocr_sha), "application/pdf") or ""
                )
            return self.extractor.text(self._objects().get(doc.object_sha), doc.mime) or ""
        except Exception:  # a missing object or an unreadable file is not searchable
            log.warning("the text of document %s could not be read for search", doc.item_id)
            return ""

    def ocr_content(self, item_id: int) -> tuple[Document, bytes]:
        found = self.document(item_id)
        if found.ocr_sha is None:
            raise ActionRefused("this document has no OCRed copy")
        return found, self._objects().get(found.ocr_sha)

    # ── user changes (ARC-005, ARC-008.c, ARC-011, ARC-012) ─────────────────
    def remove(self, by: str, item_id: int) -> int | None:
        found = self.document(item_id)
        done = self.instance.assistant.request(
            REMOVE, found.scope_id, {"document_id": item_id}, actor=f"user:{by}"
        )
        return done.action_id

    def set_supersedes(self, by: str, item_id: int, old: int | None) -> None:
        found = self.document(item_id)
        self.instance.assistant.request(
            SUPERSEDE,
            found.scope_id,
            {"document_id": item_id, "supersedes": old},
            actor=f"user:{by}",
        )

    def _correct(
        self,
        session: SqliteSession,
        by: str,
        found: Document,
        what: str,
        corrected: dict[str, Any],
        at: Attribution,
    ) -> None:
        """A user's change to what a workload decided teaches it (MSC-006, MSC-007)."""
        if found.call_id is None:
            return
        session.add_episode(
            found.scope_id,
            found.item_id,
            f"document “{found.title}”",
            what,
            Outcome.CORRECTED,
            at,
        )
        session.set_feedback(found.call_id, by, "disagree", at.at)
        self.instance.llm.keep_case(session, found.call_id, corrected, at.at)

    def move(self, by: str, item_id: int, folder_id: int | None) -> None:
        """Move a document to another folder of its scope; a correction (ARC-008.c)."""
        found = self.document(item_id)
        if folder_id == found.folder_id:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            tree = self._tree(session, found.scope_id)
            if folder_id is not None and folder_id not in tree.folders:
                raise ActionRefused("there is no such folder in this area")
            session.set_document_folder(item_id, folder_id)
            path = tree.path(folder_id)
            session.add_event(
                at,
                "document",
                f"{by} moved the document “{found.title}” to {path}",
                str(item_id),
            )
            corrected = {**fields_dict(_fields(found)), "folder": path}
            self._correct(session, by, found, "folder corrected by the user", corrected, at)

    def set_fields(self, by: str, item_id: int, form: Mapping[str, str]) -> None:
        found = self.document(item_id)
        try:
            new = check_fields(dict(form))
        except FieldRejected as exc:
            raise ActionRefused(str(exc)) from None
        if not new.title:
            raise ActionRefused("a document needs a title")
        old = _fields(found)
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
            self._correct(session, by, found, "fields corrected by the user", fields_dict(new), at)


def _fields(d: Document) -> DocumentFields:
    return DocumentFields(
        d.doc_type, d.title, d.date, d.counterparty, d.amount_minor, d.currency, d.end_date
    )


def _ints(value: object) -> list[int]:
    """The integers of a stored list, such as an action's result."""
    if not isinstance(value, list):
        return []
    return [int(v) for v in value if isinstance(v, int)]  # pyright: ignore[reportUnknownVariableType]


def _form(n: int) -> str:
    """``""`` for none, ``one`` for one, ``other`` for more: picks a whole sentence (#157)."""
    return "" if n == 0 else "one" if n == 1 else "other"


FOLDER_HOLDS: Mapping[tuple[str, str], str] = {
    ("one", ""): "the folder {path} holds 1 document",
    ("other", ""): "the folder {path} holds {documents} documents",
    ("", "one"): "the folder {path} holds 1 folder",
    ("", "other"): "the folder {path} holds {folders} folders",
    ("one", "one"): "the folder {path} holds 1 document and 1 folder",
    ("one", "other"): "the folder {path} holds 1 document and {folders} folders",
    ("other", "one"): "the folder {path} holds {documents} documents and 1 folder",
    ("other", "other"): "the folder {path} holds {documents} documents and {folders} folders",
}
"""Why a folder can't be removed, one sentence per form, so each has its own Dutch text."""
