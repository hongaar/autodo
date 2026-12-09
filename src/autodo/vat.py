"""VAT returns from documents and the ledger: the ``vat`` module (accounting/vat-reporting).

A scope that enables ``vat`` in its own module list files returns, covering the descendants that
inherit that list (VAT-001), per month, quarter or year (VAT-002). An invoice or receipt in a
covered scope holds a direction and VAT lines (VAT-003), stored only through the undoable tool
``vat.set_lines`` (VAT-004). After filing, the lines ``document.extract_fields`` returned are
stored when the answer was confident and consistent, else the document's VAT needs review
(VAT-005, VAT-006). The return, its explanation per box, what needs attention and the payments
without a document are worked out on request from the stored data (VAT-008 to VAT-012). Private
use (1d) and the small business scheme reduction (5d) are entered per period (VAT-017,
VAT-018). Nothing here files anything or makes an outbound request (P3, VAT-013).
"""

from __future__ import annotations

import csv
import io
from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.assistant.tools import Call, Effect, Kind, Level, Place, Tool
from autodo.core.scopes import tree
from autodo.core.scopes.modules import Module, effective_modules
from autodo.core.vat import (
    CODES,
    CURRENCY,
    VATABLE,
    Direction,
    Length,
    Line,
    Period,
    VatDocument,
    VatReturn,
    VatState,
    build,
    check,
    money,
    parse_period,
    period_of,
    recent_periods,
)
from autodo.core.vat import Kind as VatKind
from autodo.ports.archive import Document
from autodo.ports.ledger import Transaction
from autodo.ports.scopes import Scope

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

MODULE = "vat"
DESCRIPTION = (
    "VAT returns: prepared and explained from invoices, receipts and the ledger; never filed."
)
SET_LINES = "vat.set_lines"
DEFAULT_LENGTH = Length.QUARTER
ENTRY_BOXES = {"1d": "private use", "5d": "reduction under the small business scheme"}
NEEDS_REVIEW = "needs review"


class ActionRefused(Exception):
    """A VAT change a user may not make. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class Filer:
    """A scope that files VAT returns and the scopes its returns cover (VAT-001)."""

    scope: Scope
    covered: tuple[Scope, ...]
    length: Length


@dataclass(frozen=True, slots=True)
class Attention:
    """A document left out of a return, and why (VAT-011)."""

    document: Document
    reason: str


@dataclass(frozen=True, slots=True)
class Prepared:
    """A return with what it covers and what needs attention (VAT-008 to VAT-012)."""

    filer: Filer
    period: Period
    result: VatReturn
    attention: tuple[Attention, ...]
    unlinked: tuple[Transaction, ...]

    @property
    def incomplete(self) -> bool:
        return bool(self.attention)


@dataclass(frozen=True, slots=True)
class DocumentVat:
    """A document's VAT as its page shows it (VAT-015)."""

    filer: Filer | None
    state: VatState | None
    period: Period | None


def _line_json(line: Line) -> dict[str, Any]:
    return {"rate_bp": line.rate_bp, "kind": line.kind.value, "net": line.net, "vat": line.vat}


def _line_from(data: Mapping[str, Any]) -> Line:
    return Line(
        int(data["rate_bp"]), VatKind(str(data["kind"])), int(data["net"]), int(data["vat"])
    )


def _dicts(value: object) -> list[Mapping[str, Any]]:
    if not isinstance(value, list):
        return []
    return [v for v in value if isinstance(v, dict)]  # pyright: ignore[reportUnknownVariableType]


def _state_json(state: VatState | None) -> dict[str, Any] | None:
    if state is None:
        return None
    return {
        "direction": state.direction,
        "lines": [_line_json(line) for line in state.lines],
        "review": state.review,
    }


def _state_from(data: Mapping[str, Any] | None) -> VatState | None:
    if data is None:
        return None
    return VatState(
        data.get("direction"),
        tuple(_line_from(line) for line in _dicts(data.get("lines"))),
        data.get("review"),
    )


class VatService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    # ── the module (VAT-001, VAT-004, VAT-013) ──────────────────────────────
    def module(self) -> Module:
        return Module(MODULE, DESCRIPTION, tools=(self._set_lines_tool(),))

    # ── filing scopes (VAT-001, VAT-002) ────────────────────────────────────
    @staticmethod
    def _filer_id(session: SqliteSession, scope_id: int, scopes: Sequence[Scope]) -> int | None:
        """The scope whose own module list gives ``scope_id`` the ``vat`` module, if any."""
        own = {s.id: s.own_modules for s in scopes}
        enabled = effective_modules(
            tree.path(scope_id, tree.parents(scopes)), own, session.own_modules
        )
        return enabled.from_scope if MODULE in enabled.modules else None

    def _filers(self, session: SqliteSession) -> list[Filer]:
        scopes = session.list_scopes()
        by_id = {s.id: s for s in scopes}
        covered: dict[int, list[Scope]] = {}
        for scope in scopes:
            filer = self._filer_id(session, scope.id, scopes)
            if filer is not None:
                covered.setdefault(filer, []).append(scope)
        ordered = [s for s, _ in tree.tree_order(scopes) if s.id in covered]
        return [
            Filer(
                by_id[s.id],
                tuple(sorted(covered[s.id], key=lambda c: (c.id != s.id, c.name))),
                Length(session.vat_period_length(s.id) or DEFAULT_LENGTH),
            )
            for s in ordered
        ]

    def filers(self) -> list[Filer]:
        with self._session() as session:
            return self._filers(session)

    def _filer_of(self, session: SqliteSession, scope_id: int) -> Filer | None:
        filer_id = self._filer_id(session, scope_id, session.list_scopes())
        if filer_id is None:
            return None
        return next((f for f in self._filers(session) if f.scope.id == filer_id), None)

    def filer(self, scope_id: int) -> Filer:
        """The filing scope ``scope_id`` itself, or refused when it files no return."""
        with self._session() as session:
            found = self._filer_of(session, scope_id)
        if found is None or found.scope.id != scope_id:
            raise ActionRefused("this area files no VAT return; enable the vat module on it")
        return found

    def set_length(self, by: str, scope_id: int, length: str) -> None:
        filer = self.filer(scope_id)
        try:
            chosen = Length(length)
        except ValueError:
            raise ActionRefused("the period is a month, a quarter or a year") from None
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.set_vat_period_length(scope_id, chosen.value, at)
            session.add_event(
                at,
                MODULE,
                f"{by} set the VAT period of {filer.scope.name} to {chosen.value}",
                filer.scope.name,
            )

    # ── the tool (VAT-004, VAT-007) ─────────────────────────────────────────
    def _set_lines_tool(self) -> Tool:
        line = {
            "type": "object",
            "properties": {
                "rate_bp": {"type": "integer", "minimum": 0, "maximum": 10000},
                "kind": {"type": "string", "enum": [k.value for k in VatKind]},
                "net": {"type": "integer"},
                "vat": {"type": "integer"},
            },
            "required": ["rate_bp", "kind", "net", "vat"],
            "additionalProperties": False,
        }
        return Tool(
            SET_LINES,
            "Sets whether an invoice or receipt is a sale or a purchase, and its VAT lines.",
            {
                "type": "object",
                "properties": {
                    "document_id": {"type": "integer"},
                    "direction": {"type": "string", "enum": [d.value for d in Direction]},
                    "lines": {"type": "array", "items": line, "minItems": 1, "maxItems": 20},
                },
                "required": ["document_id", "direction", "lines"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_set_lines,
            effect=Effect.INTERNAL,
            place=Place.MONEY,
            code="set_vat",
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._undo_set_lines,
            describe=lambda call: f"Set the VAT lines of document {call.inputs.get('document_id')}",
        )

    def _run_set_lines(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        document_id = int(call.inputs["document_id"])
        document = session.get_document(document_id)
        if document is None or document.doc_type not in VATABLE:
            raise ActionRefused("VAT lines belong to an invoice or a receipt")
        if self._filer_id(session, document.scope_id, session.list_scopes()) is None:
            raise ActionRefused("the document's area files no VAT return")
        lines = tuple(_line_from(raw) for raw in call.inputs["lines"])
        reason = check(lines, document.amount_minor, document.currency)
        if reason is not None:
            raise ActionRefused(reason)
        before = session.vat_state(document_id)
        state = VatState(str(call.inputs["direction"]), lines, None)
        session.set_vat_state(document_id, state, call.at)
        return {"item_id": document_id, "before": _state_json(before)}

    @staticmethod
    def _undo_set_lines(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        document_id = int(result["item_id"])
        session.set_vat_state(document_id, _state_from(result.get("before")), call.at)

    # ── after filing (VAT-005, VAT-006) ─────────────────────────────────────
    def after_filing(self, document_id: int) -> None:
        """Store the extracted lines of a document filed in a filing scope, or mark it."""
        with self._session() as session:
            document = session.get_document(document_id)
            if document is None:
                return
            if self._filer_id(session, document.scope_id, session.list_scopes()) is None:
                return
            extracted = session.extracted_vat(document_id)
            review = self._review(document, extracted)
            if review is not None:
                at = self.instance.attribution("assistant")
                session.set_vat_state(document_id, VatState(None, (), review), at)
                return
        assert extracted is not None  # noqa: S101 - _review returns a reason without it
        self.instance.assistant.request(
            SET_LINES,
            document.scope_id,
            {
                "document_id": document_id,
                "direction": extracted["direction"],
                "lines": extracted["lines"],
            },
            "the VAT lines were read from the filed document",
            context_items=(document_id,),
        )

    @staticmethod
    def _review(document: Document, extracted: Mapping[str, Any] | None) -> str | None:
        """Why the extracted lines can't be stored; ``None`` when they can (VAT-006)."""
        if document.review:
            return f"the document's details need review ({document.review})"
        if document.doc_type not in VATABLE:
            return "the document is not an invoice or a receipt"
        if extracted is None:
            return "no VAT lines were read from the document"
        if extracted.get("error"):
            return str(extracted["error"])
        lines = [_line_from(raw) for raw in _dicts(extracted.get("lines"))]
        return check(lines, document.amount_minor, document.currency)

    # ── editing on the document's page (VAT-015) ────────────────────────────
    def edit(self, by: str, document_id: int, direction: str, lines: Sequence[Line]) -> None:
        document = self.instance.archive.document(document_id)
        if direction not in {d.value for d in Direction}:
            raise ActionRefused("choose whether it is a sale or a purchase")
        reason = check(lines, document.amount_minor, document.currency)
        if reason is not None:
            raise ActionRefused(reason)
        self.instance.assistant.request(
            SET_LINES,
            document.scope_id,
            {
                "document_id": document_id,
                "direction": direction,
                "lines": [_line_json(line) for line in lines],
            },
            actor=f"user:{by}",
        )

    def document_vat(self, document: Document) -> DocumentVat:
        with self._session() as session:
            filer = self._filer_of(session, document.scope_id)
            state = session.vat_state(document.item_id)
        if filer is None:
            return DocumentVat(None, state, None)
        period = None if document.date is None else period_of(document.date, filer.length)
        return DocumentVat(filer, state, period)

    # ── entries for 1d and 5d (VAT-017, VAT-018) ────────────────────────────
    def enter(self, by: str, scope_id: int, key: str, box: str, net: int, vat: int) -> None:
        filer = self.filer(scope_id)
        if box not in ENTRY_BOXES:
            raise ActionRefused("only private use (1d) and the reduction (5d) are entered")
        period = self.period(filer, key)
        at = self.instance.attribution(f"user:{by}")
        amount = f"{money(net)} net and {money(vat)} VAT" if box == "1d" else money(vat)
        with self._session() as session:
            session.add_vat_entry(scope_id, period.key, box, net, vat, at)
            session.add_event(
                at,
                MODULE,
                f"{by} entered {ENTRY_BOXES[box]} ({box}) of {amount} {CURRENCY}"
                f" for {period.label} of {filer.scope.name}",
                filer.scope.name,
            )

    # ── the return (VAT-008 to VAT-012) ─────────────────────────────────────
    def period(self, filer: Filer, key: str | None) -> Period:
        if not key:
            return period_of(self.instance.clock().date(), filer.length)
        try:
            return parse_period(key, filer.length)
        except ValueError:
            raise ActionRefused(f"{key} is not a {filer.length.value} period") from None

    def periods(self, filer: Filer) -> list[Period]:
        return recent_periods(self.instance.clock().date(), filer.length)

    def prepare(self, scope_id: int, key: str | None = None) -> Prepared:
        filer = self.filer(scope_id)
        period = self.period(filer, key)
        covered = [s.id for s in filer.covered]
        with self._session() as session:
            documents = [d for d in session.documents(covered) if d.doc_type in VATABLE]
            states = session.vat_states([d.item_id for d in documents])
            unlinked = session.unlinked_transactions(covered, period.start, period.end)
            private_use = session.vat_entry(scope_id, period.key, "1d")
            reduction = session.vat_entry(scope_id, period.key, "5d")
        counted: list[VatDocument] = []
        attention: list[Attention] = []
        for document in sorted(documents, key=lambda d: (d.date or date.min, d.item_id)):
            if document.date is None:
                attention.append(Attention(document, "it has no date"))
                continue
            if document.date not in period:
                continue
            state = states.get(document.item_id)
            reason = self._attention(document, state)
            if reason is not None:
                attention.append(Attention(document, reason))
                continue
            assert state is not None and state.direction is not None  # noqa: S101
            counted.append(
                VatDocument(
                    document.item_id,
                    document.date,
                    document.counterparty,
                    document.title,
                    Direction(state.direction),
                    state.lines,
                )
            )
        result = build(counted, private_use, reduction)
        return Prepared(filer, period, result, tuple(attention), tuple(unlinked))

    @staticmethod
    def _attention(document: Document, state: VatState | None) -> str | None:
        if document.currency != CURRENCY:
            return f"it is in {document.currency or 'no currency'}; only {CURRENCY} is counted"
        if state is not None and state.review:
            return f"its VAT {NEEDS_REVIEW}: {state.review}"
        if state is None or not state.lines or state.direction is None:
            return "it holds no VAT lines"
        reason = check(state.lines, document.amount_minor, document.currency)
        return None if reason is None else f"its VAT lines no longer fit: {reason}"

    @staticmethod
    def csv(prepared: Prepared) -> str:
        """One row per box and one per contribution (VAT-014)."""
        out = io.StringIO()
        write = csv.writer(out, lineterminator="\n")
        write.writerow(
            [
                "row",
                "box",
                "label",
                "net",
                "vat",
                "net (whole euros)",
                "vat (whole euros)",
                "document",
                "date",
                "counterparty",
                "note",
            ]
        )

        def text(value: int | None) -> str:
            return "" if value is None else money(value)

        def whole(value: int | None) -> str:
            return "" if value is None else str(value)

        for code in CODES:
            box = prepared.result[code]
            write.writerow(
                [
                    "box",
                    code,
                    box.label,
                    text(box.net),
                    text(box.vat),
                    whole(box.net_whole),
                    whole(box.vat_whole),
                    "",
                    "",
                    "",
                    box.note or "",
                ]
            )
            for part in box.contributions:
                doc = part.document
                write.writerow(
                    [
                        "contribution",
                        code,
                        "" if doc is None else doc.title,
                        money(part.net),
                        money(part.vat),
                        "",
                        "",
                        "" if doc is None else str(doc.item_id),
                        "" if doc is None else doc.doc_date.isoformat(),
                        "" if doc is None else doc.counterparty or "",
                        part.computation or part.note or "",
                    ]
                )
        return out.getvalue()


__all__ = [
    "ENTRY_BOXES",
    "SET_LINES",
    "ActionRefused",
    "Attention",
    "DocumentVat",
    "Filer",
    "Prepared",
    "VatService",
]
