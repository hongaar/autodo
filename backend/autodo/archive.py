"""The document archive on an instance: the ``archive`` module (documents/archive).

Filing has two halves. :meth:`ArchiveService.file` reads a file's text, with local OCR for
scans and photos (ARC-010), bootstraps the scope's folders when it has none (ARC-007), asks
``document.extract_fields`` for its fields, folder and the document it supersedes, and requests
``archive.file`` with them, so no workload call runs inside a tool's store session. The tool
stores the document once per file of an item, in its folder or its subject's folder (ARC-008,
ARC-009), keeps the file as a content-addressed encrypted object, links what it supersedes
(ARC-024), and for a contract with an end date records the fact ``contract.end_date``, a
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
from typing import TYPE_CHECKING, Any, cast

from autodo.core import reasons as rs
from autodo.core.archive import fields as af
from autodo.core.archive.fields import (
    ARCHIVE_TAXONOMY,
    CONTRACT_KEY,
    CONTRACT_TYPES,
    DOC_TYPES,
    DOCUMENT_EXTRACT_FIELDS,
    DOCUMENT_KIND,
    FILE,
    FILED_FROM,
    OTHER_FOLDERS_MAX,
    TAXONOMY_MAX,
    TAXONOMY_MIN,
    FieldRejected,
    check_fields,
    fields_dict,
    interpret,
    is_utility,
)
from autodo.core.archive.folders import (
    DEPTH_MAX,
    UNSORTED,
    FolderRejected,
    Tree,
    check_name,
    key,
    names_of,
    parts,
    resolve,
    subject_folder,
)
from autodo.core.archive.retention import keep_until, kept
from autodo.core.assistant.links import ABOUT, CONFIRMED, LinkType
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Place, Tool
from autodo.core.events.extract import Found, found_events
from autodo.core.identity import Reading, read_zone, strip_zones
from autodo.core.llm.gateway import Answered, GatewayError
from autodo.core.objects import ObjectStore
from autodo.core.scopes.modules import Module
from autodo.events import Source
from autodo.ports.archive import Document, DocumentFields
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
MOVE = "archive.move"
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
class DocumentView:
    document: Document
    scope: str
    source: Item | None
    source_scope: str
    folder: str = ""
    keep_until: date | None = None
    successor: Document | None = None
    predecessors: tuple[Document, ...] = ()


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

    # ── folders (ARC-009, ARC-023) ──────────────────────────────────────────
    @staticmethod
    def subject_names(session: SqliteSession) -> dict[int, str]:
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
        return Tree(session.folders(scope_id), self.subject_names(session))

    def tree(self, scope_id: int) -> Tree:
        with self._session() as session:
            return self._tree(session, scope_id)

    # ── filing (ARC-002, ARC-003, ARC-007 to ARC-010, ARC-024, MTR-011) ──────────────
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

    def _other_folders(self, scope_id: int) -> list[str]:
        """The top-level folder names of the other areas, without subjects' folders (ARC-041)."""
        found: dict[str, str] = {}
        with self._session() as session:
            for scope in session.list_scopes():
                if scope.id == scope_id:
                    continue
                tree = Tree(session.folders(scope.id), {})
                for folder_id in tree.children(None):
                    if tree.folders[folder_id].subject_id is None:
                        name = tree.name(folder_id)
                        found.setdefault(key(name), name)
        return list(found.values())[:OTHER_FOLDERS_MAX]

    def _bootstrap(self, actor: str, scope_id: int) -> None:
        """A scope without folders gets a starter set first (ARC-007)."""
        with self._session() as session:
            if session.folders(scope_id):
                return
        context = self.instance.scopes.context(
            scope_id, ARCHIVE_TAXONOMY.context_tokens, ARCHIVE_TAXONOMY.name
        ).text
        data = {
            "scope_context": context,
            "types": list(DOC_TYPES),
            "other_folders": self._other_folders(scope_id),
        }
        gateway = self.instance.llm.gateway
        try:
            outcome = gateway.call(ARCHIVE_TAXONOMY.name, data, actor)
        except GatewayError as exc:
            log.warning("area %s got no first folders: %s", scope_id, exc.kind)
            return
        if not isinstance(outcome, Answered):
            return
        confidence = round(float(outcome.output.get("confidence", 0)) * 1000)
        if confidence < gateway.threshold_pm():
            log.warning("area %s got no first folders: the answer was unsure", scope_id)
            return
        names = names_of(outcome.output.get("folders"), TAXONOMY_MIN, TAXONOMY_MAX, check_name)
        if names is None:
            log.warning("area %s got no first folders: the names were not usable", scope_id)
            return
        self.instance.assistant.request(
            FOLDERS,
            scope_id,
            {"names": names},
            rs.reason("area.folders", self.instance.language()),
            call_ids=(outcome.call_id,),
        )

    def _earlier(
        self, scope_id: int, text: str, summary: Mapping[str, Any]
    ) -> list[dict[str, Any]]:
        """Up to 10 newest documents whose counterparty the new one names (ARC-024)."""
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
        *,
        place_in: str | None = None,
        name: str | None = None,
        replaces: int | None = None,
    ) -> tuple[Filed, int | None]:
        """Extract a file's fields and request ``archive.file``; the action's id, if any.
        ``by`` is who files it: the assistant, or a user who added the file (INB-005). A file
        from the papers copy comes with its ``folder`` and ``title`` and, when it is an edited
        copy, the document it ``replaces``, whatever the model answers (ARC-033, ARC-036).
        ``place_in`` is an existing folder's path; empty for ``Unsorted``."""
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
                "text": strip_zones(text or "")[: af.TEXT_LIMIT],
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
        item: dict[str, str] | None = None
        terms: dict[str, Any] | None = None
        events: list[dict[str, Any]] = []
        call_id: str | None = None
        model: str | None = None
        try:
            outcome = gateway.call(DOCUMENT_EXTRACT_FIELDS.name, data, actor)
        except GatewayError as exc:
            review = exc.kind
        else:
            if not isinstance(outcome, Answered):
                return Filed.WAITING, None
            got = interpret(outcome.output, gateway.threshold_pm())
            found, review = got.fields, got.review
            folder, supersedes, vat, item = got.folder, got.supersedes, got.vat, got.item
            terms = got.terms
            call_id, model = outcome.call_id, outcome.model
            answer_pm = round(float(outcome.output.get("confidence", 0)) * 1000)
            events = [dataclasses.asdict(e) for e in found_events(outcome.output, answer_pm)]
        title = name or found.title or str(source.summary.get("subject") or "") or source.filename
        if place_in is not None:
            folder = place_in or UNSORTED
        if replaces is not None:
            supersedes = replaces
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
        if supersedes is not None and (
            replaces is not None or supersedes in {e["id"] for e in earlier}
        ):
            inputs["supersedes"] = supersedes
        subjects = self._subjects_of(source.item_id, scope_id)
        if subjects:
            inputs["subjects"] = subjects
        if review is not None:
            inputs["review"] = review
        if vat is not None:
            inputs["vat"] = vat
        if events:
            inputs["events"] = events
        if item is not None:
            inputs["item"] = item
        if terms is not None:
            inputs["terms"] = terms
        reading = read_zone(text or "")
        if reading is not None:
            inputs["id_paper"] = {
                "paper": reading.paper,
                "number": reading.number,
                "expiry": reading.expiry.isoformat(),
                "surname": reading.surname,
                "given": reading.given,
            }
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

    # ── the tools (ARC-002, ARC-004, ARC-007, ARC-012, ARC-024) ─────────────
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
        """Link ``new_id`` supersedes ``old_id``; a contract's fact is replaced (ARC-024)."""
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
            terms=dict(i["terms"]) if isinstance(i.get("terms"), dict) else None,
        )
        self.instance.assistant.link_types.check(
            FILED_FROM, DOCUMENT_KIND, source.kind, item_id == source_item
        )
        session.add_link(item_id, source_item, FILED_FROM, 1000, CONFIRMED, call.at)
        about: list[int] = []
        for subject_id in subjects:
            if session.find_link(item_id, subject_id, ABOUT) is None:
                about.append(session.add_link(item_id, subject_id, ABOUT, 1000, CONFIRMED, call.at))
        terms = dict(i["terms"]) if isinstance(i.get("terms"), dict) else None
        fact = self._contract_fact(session, item_id, call.scope_id, found, terms, call.at)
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

    def _contract_fact(
        self,
        session: SqliteSession,
        item_id: int,
        scope_id: int,
        found: DocumentFields,
        terms: dict[str, Any] | None,
        at: Attribution,
    ) -> int | None:
        """A contract's or policy's end date becomes the fact ``contract.end_date`` (ARC-004);
        energy, phone and internet contracts get Compare offers instead (SUB-013)."""
        old = session.document_fact(item_id)
        if old is not None:
            session.delete_item(old, at.at)
            session.set_document_fact(item_id, None)
        if (
            found.doc_type not in CONTRACT_TYPES
            or found.end_date is None
            or is_utility(found.doc_type, terms)
        ):
            return None
        text = rs.reason(
            "contract.ends",
            self.instance.language(),
            title=found.title,
            date=found.end_date.isoformat(),
        )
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

    def _id_paper(self, call: Call, document: int) -> None:
        """A scanned passport or ID card puts its date and number on its holder (IDD-002)."""
        given = call.inputs.get("id_paper")
        if not isinstance(given, dict):
            return
        found = cast("dict[str, Any]", given)
        reading = Reading(
            str(found["paper"]),
            str(found["number"]),
            date.fromisoformat(str(found["expiry"])),
            str(found.get("surname") or ""),
            str(found.get("given") or ""),
        )
        self.instance.id_papers.from_scan(document, call.scope_id, reading)

    def _item(self, call: Call, document: int) -> None:
        """A durable good the paper names joins its thing, with its warranty (WRT-002)."""
        given = call.inputs.get("item")
        if isinstance(given, dict):
            found = cast("dict[str, Any]", given)
            self.instance.warranties.from_paper(document, call.scope_id, found)

    def _after(self, call: Call, result: Mapping[str, Any]) -> None:
        """A filed contract with an end date is a deadline; it gets its todo there (ARC-004).
        A replaced contract fact settles the old one's todo (ARC-024, TSK-005). Listeners hear
        of the new document (REC-004)."""
        if result.get("existing"):
            return
        document = result.get("document_id")
        if isinstance(document, int):
            for listener in self.listeners:
                listener(document)
            self._events(call, document)
            self._id_paper(call, document)
            self._item(call, document)
        if not (result.get("fact_id") or result.get("replaced_fact")):
            return
        self.instance.deadlines.check()

    def _events(self, call: Call, document: int) -> None:
        """The events the paper names, each requested following up the paper (ARC-031)."""
        raw: list[Any] = list(call.inputs.get("events") or [])
        found = [Found(**cast("dict[str, Any]", e)) for e in raw if isinstance(e, dict)]
        if not found:
            return
        call_id = call.inputs.get("call_id")
        title = self.instance.scopes.title(document) or str(call.inputs.get("filename") or "")
        source = Source(
            call.scope_id,
            document,
            DOCUMENT_EXTRACT_FIELDS.name,
            f"the paper {title} names it",
            (str(call_id),) if call_id else (),
            self.instance.llm.gateway.threshold_pm(),
        )
        self.instance.events.from_source(source, found)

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
    def _describe(call: Call) -> dict[str, str]:
        raw = call.inputs.get("fields")
        found: Mapping[str, Any] = raw if isinstance(raw, Mapping) else {}  # pyright: ignore[reportUnknownVariableType]
        return {"title": str(found.get("title") or call.inputs.get("filename", ""))}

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
    def _describe_folders(call: Call) -> dict[str, str]:
        names: list[object] = list(call.inputs.get("names") or [])
        return {"folders": ", ".join(str(n) for n in names)}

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
        names = self._names(session, found)
        self._tidy(session, found.folder_id)
        return {"item_id": item_id, "document_id": item_id, "fact_id": fact, "folder": names}

    def _restore(self, call: Call, result: Mapping[str, Any]) -> None:
        """Back in its folder, made again if the removal tidied it away (ARC-023)."""
        session: SqliteSession = call.session
        item_id = int(result["document_id"])
        session.restore_item(item_id)
        fact = result.get("fact_id")
        if isinstance(fact, int):
            session.restore_item(fact)
        found = session.get_document(item_id)
        raw: list[object] = list(result.get("folder") or [])
        if found is not None and found.folder_id is None and raw:
            names = [str(n) for n in raw]
            session.set_document_folder(
                item_id, self._rebuild(session, call.scope_id, names, call.at)
            )

    def _names(self, session: SqliteSession, found: Document) -> list[str]:
        """The names of a document's folder, root first; none for ``Unsorted``."""
        if found.folder_id is None:
            return []
        tree = self._tree(session, found.scope_id)
        return [tree.name(i) for i in tree.chain(found.folder_id)]

    @staticmethod
    def _tidy(session: SqliteSession, folder_id: int | None) -> None:
        """Remove a folder left holding nothing, and each parent that leaves empty (ARC-023)."""
        while folder_id is not None:
            found = session.get_folder(folder_id)
            if found is None or found.subject_id is not None:
                return
            if session.folder_documents(folder_id):
                return
            if any(f.parent_id == folder_id for f in session.folders(found.scope_id)):
                return
            session.remove_folders([folder_id])
            folder_id = found.parent_id

    def _rebuild(
        self, session: SqliteSession, scope_id: int, names: list[str], at: Attribution
    ) -> int | None:
        """The folder at ``names``, made again where an undone change tidied it away (ARC-023)."""
        parent: int | None = None
        for name in names:
            tree = self._tree(session, scope_id)
            found = tree.sibling(parent, name)
            parent = (
                found if found is not None else session.add_folder(scope_id, parent, name, None, at)
            )
        return parent

    # archive.move: a move or rename made in the papers copy (ARC-034)
    def _from_copy(
        self, session: SqliteSession, scope_id: int, names: list[str], at: Attribution
    ) -> int | None:
        """The folder a path of the papers copy names, made where missing, at most 3 deep: the
        copy writes names made safe for every file system, so a folder matches by that too."""
        from autodo.core.archive.copy import safe

        parent: int | None = None
        for raw in names[:DEPTH_MAX]:
            tree = self._tree(session, scope_id)
            found = next(
                (
                    c
                    for c in tree.children(parent)
                    if safe(tree.name(c)).casefold() == raw.casefold()
                ),
                None,
            )
            if found is None:
                try:
                    name = check_name(raw[:80])
                except FolderRejected:
                    break
                found = session.add_folder(scope_id, parent, name, None, at)
            parent = found
        return parent

    def copy_folder(self, actor: str, scope_id: int, names: list[str]) -> str:
        """The path of the folder ``names`` of the papers copy stands for, made where missing;
        empty for the area's root (ARC-036)."""
        with self._session() as session:
            found = self._from_copy(session, scope_id, names, self._at(actor))
            return "" if found is None else self._tree(session, scope_id).path(found)

    def _run_move(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        item_id = int(call.inputs["document_id"])
        found = session.get_document(item_id)
        if found is None or found.scope_id != call.scope_id:
            raise ActionRefused("there is no such document")
        came_from = self._names(session, found)
        raw: list[object] = list(call.inputs.get("folders") or [])
        names = [str(n) for n in raw]
        to = self._from_copy(session, call.scope_id, names, call.at)
        if to != found.folder_id:
            session.set_document_folder(item_id, to)
            self._tidy(session, found.folder_id)
        title = str(call.inputs.get("title") or "").strip()[: af.TITLE_MAX]
        if title and title != found.title:
            session.set_document_fields(
                item_id, dataclasses.replace(_fields(found), title=title), found.review, call.at
            )
        path = self._tree(session, call.scope_id).path(to)
        session.add_event(
            call.at,
            "document",
            "document.moved",
            {"title": found.title, "path": path},
            str(item_id),
        )
        self._correct(session, found, "folder corrected by the user", call.at)
        return {"item_id": item_id, "document_id": item_id, "from": came_from, "title": found.title}

    def _move_back(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        item_id = int(result["document_id"])
        found = session.get_document(item_id)
        if found is None:
            return
        raw: list[object] = list(result.get("from") or [])
        back = self._rebuild(session, call.scope_id, [str(n) for n in raw], call.at)
        if back != found.folder_id:
            session.set_document_folder(item_id, back)
            self._tidy(session, found.folder_id)
        title = str(result.get("title") or "")
        if title and title != found.title:
            session.set_document_fields(
                item_id, dataclasses.replace(_fields(found), title=title), found.review, call.at
            )

    def _describe_move(self, call: Call) -> dict[str, str | None]:
        return {"title": self.instance.scopes.title(call.inputs.get("document_id"))}

    def _move_tool(self) -> Tool:
        return Tool(
            MOVE,
            "Moves or renames a document as a user did in the papers copy.",
            {
                "type": "object",
                "properties": {
                    "document_id": {"type": "integer"},
                    "folders": {
                        "type": "array",
                        "items": {"type": "string", "minLength": 1, "maxLength": 200},
                        "maxItems": 20,
                    },
                    "title": {"type": "string", "maxLength": 400},
                },
                "required": ["document_id", "folders"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_move,
            effect=Effect.INTERNAL,
            code="move_paper",
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._move_back,
            describe=self._describe_move,
        )

    def _describe_remove(self, call: Call) -> dict[str, str | None]:
        return {"title": self.instance.scopes.title(call.inputs.get("document_id"))}

    def module(self) -> Module:
        return Module(
            "archive",
            DESCRIPTION,
            tools=(
                self._tool(),
                self._folders_tool(),
                self._remove_tool(),
                self._move_tool(),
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
                    "events": {"type": "array", "items": {"type": "object"}, "maxItems": 3},
                    "id_paper": {"type": "object"},
                    "item": {"type": "object"},
                    "terms": {"type": "object"},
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

    # ── reading (ARC-005, ARC-012, ARC-024) ─────────────────────────────────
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
        """The documents page: hiding superseded ones unless asked (ARC-005, ARC-024.b)."""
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
        return DocumentView(
            found,
            names.get(found.scope_id, "?"),
            source,
            names.get(source.scope_id, "?") if source else "",
            tree.path(found.folder_id),
            keep_until(found),
            successor,
            tuple(d for d in olders if d is not None),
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

    # ── user changes (ARC-005, ARC-008.c, ARC-012, ARC-025) ─────────────────
    def remove(self, by: str, item_id: int) -> int | None:
        found = self.document(item_id)
        done = self.instance.assistant.request(
            REMOVE, found.scope_id, {"document_id": item_id}, actor=f"user:{by}"
        )
        return done.action_id

    def _correct(
        self,
        session: SqliteSession,
        found: Document,
        what: str,
        at: Attribution,
    ) -> None:
        """A user's change to what a workload decided is an episode (ARC-005)."""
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

    def move(
        self,
        by: str,
        item_id: int,
        path: str | None,
        *,
        area: int | None = None,
        back: bool = False,
    ) -> tuple[str, int]:
        """Move a document to a folder, in its scope or another; a correction (ARC-025, ARC-027).

        ``path`` is an existing folder or one new folder inside one, as filing may (ARC-008).
        Without a path it keeps its folder path, made in ``area`` where missing (ARC-027.a).
        Another ``area`` moves the item there with its open todos (SCP-006, SCP-016).
        With ``back`` it undoes a move: the folder is made again where the move tidied it away,
        and no correction is recorded. Returns the folder and the scope it came from.
        """
        found = self.document(item_id)
        scope_id = found.scope_id if area is None else area
        other = scope_id != found.scope_id
        at = self._at(f"user:{by}")
        with self._session() as session:
            if other and session.get_scope(scope_id) is None:
                raise ActionRefused("there is no such area")
            came_from = self._tree(session, found.scope_id).path(found.folder_id)
            names = parts(came_from if path is None else path)
            if back or path is None:
                to = None if names == [UNSORTED] else self._rebuild(session, scope_id, names, at)
            else:
                place = resolve(self._tree(session, scope_id), path)
                if place.is_new:
                    to = session.add_folder(scope_id, place.new_parent, place.new_name, None, at)
                elif place.folder_id is None and names and names != [UNSORTED]:
                    raise ActionRefused("choose a folder of this area, or one new folder in it")
                else:
                    to = place.folder_id
            if to == found.folder_id and not other:
                return came_from, found.scope_id
            if other:
                item = session.get_item(item_id)
                assert item is not None  # noqa: S101 - a document is an item
                self.instance.scopes.record_move(session, item, scope_id, by, back=back)
            session.set_document_folder(item_id, to)
            self._tidy(session, found.folder_id)
            session.add_event(
                at,
                "document",
                "document.moved",
                {"title": found.title, "path": self._tree(session, scope_id).path(to)},
                str(item_id),
            )
            if not back and not other:
                self._correct(session, found, "folder corrected by the user", at)
        return came_from, found.scope_id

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
                terms = session.extracted_terms(item_id)
                self._contract_fact(session, item_id, found.scope_id, new, terms, at)
            session.add_event(
                at,
                "document",
                "document.fields",
                {"title": found.title},
                str(item_id),
            )
            self._correct(session, found, "fields corrected by the user", at)


def _fields(d: Document) -> DocumentFields:
    return DocumentFields(
        d.doc_type, d.title, d.date, d.counterparty, d.amount_minor, d.currency, d.end_date
    )


def _ints(value: object) -> list[int]:
    """The integers of a stored list, such as an action's result."""
    if not isinstance(value, list):
        return []
    return [int(v) for v in value if isinstance(v, int)]  # pyright: ignore[reportUnknownVariableType]
