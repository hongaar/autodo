"""Invoices and receipts matched to bank transactions: the ``reconciliation`` module.

A transaction ``pays`` an invoice or receipt through a link (REC-001, ADR 0011). After each ledger
import and each filing, the service works out the candidate pairs (REC-002, REC-003) and, when
there are any, requests ``reconciliation.match``: one undoable action that links every pair,
proposed, and lets the matcher ``reconciliation.unique`` confirm a pair that is the only candidate
on both ends with agreeing counterparty names (REC-004, REC-005). Payment status is read from the
confirmed links of live transactions (REC-006). Users confirm, dismiss and link by hand on the
pages (REC-006, REC-009). Nothing here moves money (P3) or calls a model.
"""

from __future__ import annotations

from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

from autodo.core import reasons as rs
from autodo.core.assistant.links import CONFIRMED, PROPOSED, LinkType, Matcher
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Place, Tool
from autodo.core.reconciliation import (
    MATCHER,
    PAYABLE,
    PAYS,
    Pair,
    Status,
    names_agree,
    pairs,
    status,
)
from autodo.core.scopes.modules import Module
from autodo.ports.archive import Document
from autodo.ports.assistant import Link
from autodo.ports.ledger import Transaction

if TYPE_CHECKING:
    from autodo.adapters.sqlite.reconcile_store import PaysLink
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

DESCRIPTION = "Reconciliation: invoices and receipts matched to the bank transactions paying them."
MATCH = "reconciliation.match"
DISMISS = "reconciliation.dismiss"
TRANSACTION_KIND = "transaction"
DOCUMENT_KIND = "document"
AGREE_PM, PROPOSE_PM = 800, 500


class ActionRefused(Exception):
    """A reconciliation change a user may not make. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class Proposal:
    link: PaysLink
    transaction: Transaction
    document: Document


@dataclass(frozen=True, slots=True)
class Payments:
    """One document's payment status and the transactions that pay it (REC-006)."""

    status: Status | None
    """``None`` for a document that is not an invoice or receipt with an amount."""
    transactions: tuple[Transaction, ...]


@dataclass(frozen=True, slots=True)
class Paid:
    """What one transaction pays, what is proposed, and what it may be linked to (REC-009)."""

    confirmed: tuple[tuple[PaysLink, Document], ...]
    proposed: tuple[tuple[PaysLink, Document], ...]
    choices: tuple[Document, ...]


@dataclass(frozen=True, slots=True)
class Review:
    """The reconciliation page of a scope."""

    proposals: tuple[Proposal, ...]
    unpaid: tuple[tuple[Document, Status], ...]


def _link_json(link: Link) -> dict[str, Any]:
    return {
        "id": link.id,
        "from_item": link.from_item,
        "to_item": link.to_item,
        "type": link.type,
        "confidence_pm": link.confidence_pm,
        "state": link.state,
        "created_by": link.created_by,
        "matcher": link.matcher,
        "created_at": link.created_at.isoformat(),
    }


def _link_from(data: Mapping[str, Any]) -> Link:
    return Link(
        int(data["id"]),
        int(data["from_item"]),
        int(data["to_item"]),
        str(data["type"]),
        int(data["confidence_pm"]),
        str(data["state"]),
        str(data["created_by"]),
        data.get("matcher"),
        datetime.fromisoformat(str(data["created_at"])),
    )


def _ints(value: object) -> list[int] | None:
    if not isinstance(value, list):
        return None
    return [v for v in value if isinstance(v, int)]  # pyright: ignore[reportUnknownVariableType]


class ReconciliationService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    # ── the module (REC-001, REC-004, REC-005) ──────────────────────────────
    def module(self) -> Module:
        pays = LinkType(
            PAYS,
            "The transaction pays the invoice or receipt.",
            (TRANSACTION_KIND,),
            (DOCUMENT_KIND,),
            allows=self._allows,
        )
        return Module(
            "reconciliation",
            DESCRIPTION,
            tools=(self._match_tool(), self._dismiss_tool()),
            link_types=(pays,),
            matchers=(Matcher(MATCHER, PAYS, self._accepts),),
        )

    @staticmethod
    def _allows(from_item: int, to_item: int, session: SqliteSession) -> str | None:
        """Only an invoice or receipt in the transaction's currency is paid (REC-001)."""
        document = session.get_document(to_item)
        if document is None or document.doc_type not in PAYABLE:
            return "a pays link points to an invoice or a receipt"
        found = session.bank_transaction(from_item)
        if found is None:
            return "a pays link starts at a bank transaction"
        currency = found[0].currency
        if document.currency != currency:
            return (
                f"the {document.doc_type} is in {document.currency or 'no currency'}"
                f" and the transaction in {currency}"
            )
        return None

    # ── candidates (REC-002, REC-003, REC-005) ──────────────────────────────
    @staticmethod
    def _all_pairs(session: SqliteSession, scope_id: int) -> list[Pair]:
        documents = session.unpaid_documents(scope_id)
        amounts = {d.amount_minor for d in documents}
        transactions = session.unpaid_transactions(scope_id, amounts)
        return pairs(transactions, documents, session.dismissed_pairs(scope_id))

    def _new_pairs(
        self,
        session: SqliteSession,
        scope_id: int,
        transactions: Sequence[int] | None = None,
        documents: Sequence[int] | None = None,
    ) -> list[Pair]:
        """The candidate pairs touching the given items (all of the scope without any) that are
        not linked yet."""
        found = self._all_pairs(session, scope_id)
        if transactions is not None or documents is not None:
            txs, docs = set(transactions or ()), set(documents or ())
            found = [p for p in found if p.tx.item_id in txs or p.doc.item_id in docs]
        if not found:
            return []
        linked = {
            (link.transaction, link.document)
            for link in session.pays_links(transactions=sorted({p.tx.item_id for p in found}))
        }
        return [p for p in found if (p.tx.item_id, p.doc.item_id) not in linked]

    def _accepts(self, link: Link, session: SqliteSession) -> bool:
        """The matcher: the pair is unique on both ends and the names agree (REC-005)."""
        item = session.get_item(link.from_item)
        if item is None:
            return False
        for pair in self._all_pairs(session, item.scope_id):
            if (pair.tx.item_id, pair.doc.item_id) == (link.from_item, link.to_item):
                return pair.confirmed
        return False

    # ── the tools (REC-004) ─────────────────────────────────────────────────
    def _match_tool(self) -> Tool:
        ids = {"type": "array", "items": {"type": "integer"}, "maxItems": 10000}
        return Tool(
            MATCH,
            "Links bank transactions to the invoices and receipts they pay, by exact amount.",
            {
                "type": "object",
                "properties": {"transactions": ids, "documents": ids},
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_match,
            effect=Effect.INTERNAL,
            place=Place.MONEY,
            code="match_payment",
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._undo_match,
            describe=self._describe_match,
        )

    @staticmethod
    def _describe_match(call: Call) -> dict[str, str | int]:
        txs = _ints(call.inputs.get("transactions")) or []
        docs = _ints(call.inputs.get("documents")) or []
        if txs and not docs:
            return {"case": "payments", "count": len(txs)}
        if docs and not txs:
            return {"case": "paper"}
        return {"case": "both"}

    def _run_match(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        txs = _ints(call.inputs.get("transactions"))
        docs = _ints(call.inputs.get("documents"))
        found = self._new_pairs(session, call.scope_id, txs, docs)
        links: list[int] = []
        confirmed = 0
        for pair in found:
            agree = names_agree(pair.tx.counterparty, pair.doc.counterparty)
            link_id = session.add_link(
                pair.tx.item_id,
                pair.doc.item_id,
                PAYS,
                AGREE_PM if agree else PROPOSE_PM,
                PROPOSED,
                call.at,
            )
            links.append(link_id)
            if pair.confirmed:
                session.confirm_link(link_id, MATCHER)
                confirmed += 1
        first = found[0].tx.item_id if found else None
        return {
            "item_id": first,
            "links": links,
            "confirmed": confirmed,
            "proposed": len(links) - confirmed,
        }

    @staticmethod
    def _undo_match(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        for link_id in _ints(result.get("links")) or []:
            if session.get_link(link_id) is not None:
                session.remove_link(link_id)

    def _dismiss_tool(self) -> Tool:
        return Tool(
            DISMISS,
            "Dismisses a proposed match of a transaction and an invoice; it is not proposed again.",
            {
                "type": "object",
                "properties": {"link_id": {"type": "integer"}},
                "required": ["link_id"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_dismiss,
            effect=Effect.INTERNAL,
            place=Place.MONEY,
            code="dismiss_match",
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._undo_dismiss,
            describe=self._describe_dismiss,
        )

    def _describe_dismiss(self, call: Call) -> dict[str, str | None]:
        with self._session() as session:
            link = session.get_link(int(call.inputs.get("link_id", 0) or 0))
        if link is None:
            return {}
        scopes = self.instance.scopes
        return {"payment": scopes.title(link.from_item), "title": scopes.title(link.to_item)}

    @staticmethod
    def _run_dismiss(call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        link = session.get_link(int(call.inputs["link_id"]))
        if link is None or link.type != PAYS or link.state != PROPOSED:
            raise ActionRefused("there is no such proposed match")
        session.remove_link(link.id)
        session.add_dismissed(link.from_item, link.to_item, call.at)
        payment, paper = session.get_item(link.from_item), session.get_item(link.to_item)
        session.add_event(
            call.at,
            "reconciliation",
            "match.dismissed",
            {
                "payment": payment.title if payment else link.from_item,
                "title": paper.title if paper else link.to_item,
            },
            str(link.to_item),
        )
        return {"item_id": link.from_item, "link": _link_json(link)}

    @staticmethod
    def _undo_dismiss(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        link = _link_from(result["link"])
        session.remove_dismissed(link.from_item, link.to_item)
        if session.get_link(link.id) is None:
            session.restore_link(link)

    # ── requesting matches (REC-004) ────────────────────────────────────────
    def after_import(self, added: Sequence[int]) -> None:
        """Match the transactions an import added, per scope, when any has a candidate."""
        with self._session() as session:
            by_scope: dict[int, list[int]] = {}
            for item_id in added:
                item = session.get_item(item_id)
                if item is not None and item.deleted_at is None:
                    by_scope.setdefault(item.scope_id, []).append(item_id)
            wanted = [
                (scope_id, ids)
                for scope_id, ids in sorted(by_scope.items())
                if self._new_pairs(session, scope_id, transactions=ids)
            ]
        for scope_id, ids in wanted:
            self.instance.assistant.request(
                MATCH,
                scope_id,
                {"transactions": ids},
                rs.reason("match.payments", self.instance.language()),
                context_items=tuple(ids[:20]),
            )

    def after_filing(self, document_id: int) -> None:
        """Match a filed invoice or receipt, when it has a candidate transaction."""
        with self._session() as session:
            item = session.get_item(document_id)
            if item is None or item.deleted_at is not None:
                return
            if not self._new_pairs(session, item.scope_id, documents=[document_id]):
                return
        self.instance.assistant.request(
            MATCH,
            item.scope_id,
            {"documents": [document_id]},
            rs.reason("match.paper", self.instance.language()),
            context_items=(document_id,),
        )

    def find_matches(self, by: str, scope_id: int) -> int:
        """A user's run over a whole scope; the number of links made."""
        self.instance.scopes.scope(scope_id)
        with self._session() as session:
            if not self._new_pairs(session, scope_id):
                return 0
        done = self.instance.assistant.request(MATCH, scope_id, {}, actor=f"user:{by}")
        return len(_ints((done.result or {}).get("links")) or [])

    # ── users' decisions (REC-009) ──────────────────────────────────────────
    def _proposed(self, link_id: int) -> tuple[Link, int]:
        with self._session() as session:
            link = session.get_link(link_id)
            item = None if link is None else session.get_item(link.from_item)
        if link is None or item is None or link.type != PAYS:
            raise ActionRefused("there is no such match")
        return link, item.scope_id

    def confirm(self, by: str, link_id: int) -> None:
        self._proposed(link_id)
        self.instance.subjects.confirm(by, link_id)

    def unconfirm(self, by: str, link_id: int) -> None:
        """Undo a user's Confirm: the match is proposed again (LED-025.c)."""
        link, _ = self._proposed(link_id)
        if (
            link.state != CONFIRMED
            or link.matcher is not None
            or link.created_by.startswith("user:")
        ):
            raise ActionRefused("only a match a person confirmed can be taken back")
        with self._session() as session:
            session.set_link_state(link_id, PROPOSED)
            session.add_event(
                self.instance.attribution(f"user:{by}"),
                "link",
                "link.unconfirmed",
                {"link": link_id, "type": PAYS},
                str(link_id),
            )

    def dismiss(self, by: str, link_id: int) -> int | None:
        """Not this: the proposed match goes and is never proposed again (REC-003); the id of the
        action that undoes it."""
        link, scope_id = self._proposed(link_id)
        if link.state != PROPOSED:
            raise ActionRefused("only a proposed match can be dismissed")
        done = self.instance.assistant.request(
            DISMISS, scope_id, {"link_id": link_id}, actor=f"user:{by}"
        )
        return done.action_id

    def undismiss(self, by: str, action_id: int) -> None:
        """Undo a user's Not this: the match is proposed again (LED-025.c)."""
        assistant = self.instance.assistant
        if assistant.action(action_id).tool != DISMISS:
            raise ActionRefused("that is not a dismissed match")
        assistant.undo(by, action_id)

    def link(self, by: str, transaction_id: int, document_id: int) -> int | None:
        """A user's own pays link, confirmed, across scopes too (REC-009)."""
        return self.instance.subjects.link(f"user:{by}", transaction_id, document_id, PAYS)

    def unlink(self, by: str, link_id: int) -> None:
        """Undo a user's own pays link (LED-026.b)."""
        link, _ = self._proposed(link_id)
        if not link.created_by.startswith("user:"):
            raise ActionRefused("only a paper a person linked can be unlinked here")
        self.instance.subjects.unlink(by, link_id)

    # ── what the pages show (REC-006) ───────────────────────────────────────
    def statuses(self, documents: Sequence[Document]) -> dict[int, Status]:
        payable = [d for d in documents if d.doc_type in PAYABLE and d.amount_minor is not None]
        with self._session() as session:
            paid = session.paid_amounts([d.item_id for d in payable])
        return {d.item_id: status(d.amount_minor or 0, paid.get(d.item_id, [])) for d in payable}

    def payments(self, document: Document) -> Payments:
        with self._session() as session:
            links = session.pays_links(documents=[document.item_id], state=CONFIRMED)
            found = [session.bank_transaction(link.transaction) for link in links]
        transactions = tuple(f[0] for f in found if f is not None)
        if document.doc_type not in PAYABLE or document.amount_minor is None:
            return Payments(None, transactions)
        paid = [t.amount_minor for t in transactions]
        return Payments(status(document.amount_minor, paid), transactions)

    def paid_by(self, transaction_id: int) -> Paid:
        with self._session() as session:
            links = session.pays_links(transactions=[transaction_id])
            ends = [(link, session.get_document(link.document)) for link in links]
            found = session.bank_transaction(transaction_id)
            options: list[Document] = []
            if found is not None:
                for item_id in session.payable_documents(found[0].currency):
                    document = session.get_document(item_id)
                    if document is not None:
                        options.append(document)
        pairs_ = [(link, d) for link, d in ends if d is not None]
        linked = {d.item_id for _, d in pairs_}
        open_ = self.statuses(options)
        choices = tuple(
            d
            for d in options
            if d.item_id not in linked and open_.get(d.item_id) is not Status.PAID
        )
        return Paid(
            tuple(p for p in pairs_ if p[0].state == CONFIRMED),
            tuple(p for p in pairs_ if p[0].state != CONFIRMED),
            choices,
        )

    def review(self, scope_id: int) -> Review:
        with self._session() as session:
            links = session.pays_links(scope_id=scope_id, state=PROPOSED)
            proposals: list[Proposal] = []
            for link in links:
                found = session.bank_transaction(link.transaction)
                document = session.get_document(link.document)
                if found is not None and document is not None:
                    proposals.append(Proposal(link, found[0], document))
            documents = [
                d
                for d in session.documents([scope_id])
                if d.doc_type in PAYABLE and d.amount_minor is not None
            ]
        states = self.statuses(documents)
        unpaid = tuple(
            (d, states[d.item_id]) for d in documents if states.get(d.item_id) is not Status.PAID
        )
        return Review(tuple(proposals), unpaid)


__all__ = [
    "DISMISS",
    "MATCH",
    "ActionRefused",
    "Paid",
    "Payments",
    "Proposal",
    "ReconciliationService",
    "Review",
    "Status",
]
