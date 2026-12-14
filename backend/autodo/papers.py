"""Papers: every filed document of the areas in view, by folder and year (ARC-017 to ARC-021).

A view over the archive (documents/archive). It merges the areas' folder trees by path
(:mod:`autodo.core.archive.papers`), takes new papers in through the file inbox, and tells for
one paper what was read in it, what it is linked to and why it was put where it is. Nothing here
moves a paper between areas (P11); corrections go through the archive as on its pages (ARC-005).
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any, Literal

from autodo.archive import REMOVE, ActionRefused
from autodo.core.archive import papers as rules
from autodo.core.archive.fields import FILE, fields_dict
from autodo.core.archive.folders import DEPTH_MAX, SEP, Tree
from autodo.core.archive.retention import kept
from autodo.core.assistant.links import CONFIRMED
from autodo.core.reconciliation import PAYS
from autodo.ports.archive import Document, DocumentFields
from autodo.ports.inbox import InboxState

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

MAIL_KIND = "mail"
READ_KEYS = {"type": "type", "who": "counterparty", "amount": "amount", "date": "date"}
"""The fields of What I read in it, by the key the API uses, and the archive's field name."""
READ_KEYS_MORE = {"end_date": "end_date", "title": "title"}
AddedState = Literal["reading", "filed", "duplicate", "failed"]


@dataclass(frozen=True, slots=True)
class Linked:
    place: Literal["mail", "papers", "money"]
    item_id: int
    title: str


@dataclass(frozen=True, slots=True)
class Opened:
    document: Document
    area: int | None
    area_name: str
    folder: str
    """Its folder's path, ``Bills / Energy``."""
    fields: dict[str, Any]
    """What the archive holds, as :func:`fields_dict` writes it."""
    corrected: list[str]
    """The keys of :data:`READ_KEYS` a user changed."""
    linked: list[Linked]
    why: str
    keep_until: date | None
    """For a business record still kept, until when (ARC-012)."""
    folders: list[Choice]
    """Where it can be moved, area by area, depth first (ARC-025, ARC-027)."""


@dataclass(frozen=True, slots=True)
class Choice:
    area: int
    path: str
    name: str
    parent: str | None
    roomy: bool


@dataclass(frozen=True, slots=True)
class Added:
    item_id: int
    state: AddedState
    area: int | None = None
    folder: str | None = None
    paper: int | None = None
    """The paper it became, or for a duplicate the paper of the earlier file."""
    error: str | None = None


class PapersService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    # ── the shelves ─────────────────────────────────────────────────────────
    def _areas(self) -> dict[int, str]:
        return {a.id: a.name for a in sorted(self.instance.scopes.areas(), key=lambda a: a.id)}

    def _top(self) -> dict[int, int]:
        """Every area's id, mapped to itself."""
        return {s.id: s.id for s in self.instance.scopes.scopes()}

    def shelves(self, area: int | None) -> list[rules.Shelf]:
        """Each area in view with its tree and its papers, superseded ones left out (ARC-024.b)."""
        archive = self.instance.archive
        top = self._top()
        wanted = [a for a in self._areas() if area is None or a == area]
        listing = archive.listing([s for s, a in top.items() if a in wanted])
        by_area: dict[int, list[Document]] = {a: [] for a in wanted}
        for doc in listing.documents:
            by_area.setdefault(top.get(doc.scope_id, doc.scope_id), []).append(doc)
        return [rules.Shelf(a, archive.tree(a), by_area.get(a, [])) for a in wanted]

    def area_of(self, scope_id: int) -> int | None:
        return self._top().get(scope_id)

    def today(self) -> date:
        return self.instance.clock().date()

    def folder_path(self, doc: Document) -> str:
        return self.instance.archive.tree(doc.scope_id).path(doc.folder_id)

    # ── one paper (ARC-021) ─────────────────────────────────────────────────
    def opened(self, item_id: int) -> Opened:
        archive = self.instance.archive
        doc = archive.document(item_id)
        area = self.area_of(doc.scope_id)
        now = fields_dict(_fields(doc))
        with self._session() as session:
            found = session.actions(tool=FILE, item_id=item_id, limit=1)
            filing = found[0] if found else None
            linked = self._linked(session, doc)
        extracted: dict[str, Any] = {}
        if filing is not None:
            inputs = filing.proposed_inputs or filing.inputs
            extracted = dict(inputs.get("fields") or {})
        changed = rules.corrected(extracted, now)
        corrected = [k for k, name in {**READ_KEYS, **READ_KEYS_MORE}.items() if name in changed]
        tree: Tree = archive.tree(doc.scope_id)
        return Opened(
            doc,
            area,
            self._areas().get(area or -1, ""),
            tree.path(doc.folder_id),
            now,
            corrected,
            linked,
            filing.reason if filing is not None else "",
            kept(doc, self.today()),
            [c for s in self._areas() for c in _choices(s, archive.tree(s))],
        )

    # ── moving and removing (ARC-025) ───────────────────────────────────────
    def move(
        self, by: str, item_id: int, folder: str | None, area: int | None, back: bool
    ) -> tuple[str, int]:
        """Move a paper to a folder of its area or another (ARC-025, ARC-027)."""
        return self.instance.archive.move(by, item_id, folder, area=area, back=back)

    def remove(self, by: str, item_id: int) -> int:
        """Remove a paper through ``archive.remove``; refused for a business record still kept."""
        action = self.instance.archive.remove(by, item_id)
        if action is None:
            raise ActionRefused("the paper was not removed")
        return action

    def undo_remove(self, by: str, action_id: int) -> None:
        action = self.instance.assistant.action(action_id)
        if action.tool != REMOVE:
            raise ActionRefused("that is not a removal")
        self.instance.assistant.undo(by, action_id)

    def _linked(self, session: SqliteSession, doc: Document) -> list[Linked]:
        found: list[Linked] = []
        source = session.get_item(doc.source_item)
        if source is not None and source.deleted_at is None and source.kind == MAIL_KIND:
            found.append(Linked("mail", source.id, source.title))
        for link in session.links_of(doc.item_id):
            if link.type != PAYS or link.to_item != doc.item_id or link.state != CONFIRMED:
                continue
            payment = session.get_item(link.from_item)
            if payment is not None and payment.deleted_at is None:
                found.append(Linked("money", payment.id, payment.title))
        return found

    def correct(self, by: str, item_id: int, key: str, value: str) -> None:
        """Change one field of What I read in it, as on the document's page (ARC-005)."""
        names = {**READ_KEYS, **READ_KEYS_MORE}
        if key not in names:
            raise ActionRefused("there is no such field")
        doc = self.instance.archive.document(item_id)
        form = {k: str(v) for k, v in fields_dict(_fields(doc)).items()}
        form[names[key]] = value.strip()
        if key == "amount" and not form["currency"]:
            form["currency"] = "EUR"
        self.instance.archive.set_fields(by, item_id, form)

    # ── adding a paper (ARC-020) ────────────────────────────────────────────
    def default_area(self) -> int | None:
        """Where a paper added in All areas goes first: the inbox's default, else the first area."""
        chosen = self.instance.inbox.default_scope()
        if chosen is not None:
            return self.area_of(chosen)
        areas = list(self._areas())
        return areas[0] if areas else None

    def add(self, by: str, name: str, mime: str, data: bytes, area: int | None) -> Added:
        """Take a file into the inbox, in ``area`` or else detected from the default area; it is
        read and filed by :meth:`read`."""
        inbox = self.instance.inbox
        (got,) = inbox.upload(
            by, [(name, mime, data)], area, fallback=self.default_area(), later=True
        )
        if got.item_id is None:
            raise ActionRefused(got.refused or "refused")
        return self.added(got.item_id)

    def read(self, item_id: int) -> None:
        self.instance.inbox.process(item_id)

    def added(self, item_id: int) -> Added:
        inbox = self.instance.inbox
        row = inbox.file(item_id)
        if row is None:
            raise ActionRefused("there is no such file")
        if row.duplicate_of is not None:
            earlier = self.instance.archive.documents_from(row.duplicate_of)
            return Added(item_id, "duplicate", paper=earlier[0].item_id if earlier else None)
        docs = self.instance.archive.documents_from(item_id)
        if docs:
            doc = docs[0]
            return Added(
                item_id, "filed", self.area_of(doc.scope_id), self.folder_path(doc), doc.item_id
            )
        if row.state == InboxState.WAITING:
            return Added(item_id, "reading")
        if row.state == InboxState.IMPORTED:
            return Added(item_id, "filed", self.area_of(row.scope_id))
        error = "needs_review" if row.state == InboxState.NEEDS_REVIEW else "failed"
        return Added(item_id, "failed", self.area_of(row.scope_id), error=error)


def _choices(area: int, tree: Tree) -> list[Choice]:
    return [
        Choice(
            area,
            tree.path(i),
            tree.name(i),
            tree.path(p) if (p := tree.folders[i].parent_id) is not None else None,
            tree.depth(i) < DEPTH_MAX,
        )
        for i in tree.ordered()
    ]


def where(opened: Opened) -> str:
    """``Household, Bills / Energy``."""
    return ", ".join(p for p in (opened.area_name, opened.folder.replace(SEP, ", ")) if p)


def _fields(d: Document) -> DocumentFields:
    return DocumentFields(
        d.doc_type, d.title, d.date, d.counterparty, d.amount_minor, d.currency, d.end_date
    )
