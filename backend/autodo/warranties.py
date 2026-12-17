"""Warranties on an instance: a purchase that lasts becomes a thing, with its proof of purchase
and the day its warranty ends (WRT, CFG-042/043).

A filed invoice or receipt for a durable good of € 50 or more (ARC-032) finds or makes its thing
in the paper's area, links the paper ``about`` it and stores the day it was bought and the day the
warranty ends: the date the paper states, or two years by law. A manual for the same thing only
joins it. All of it goes through ``warranty.track``, an internal action that can be undone, whether
the assistant filed the paper or a user typed the dates. No behaviour depends on a subject kind's
name (P11), and the dates make no todo (WRT-001).
"""

from __future__ import annotations

from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core import reasons as rs
from autodo.core.assistant.links import ABOUT, CONFIRMED, SUBJECT_KIND
from autodo.core.assistant.subjects import SubjectRejected, check_kind, check_name
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.scopes.modules import Module
from autodo.core.warranties import (
    BOUGHT_ON,
    DEFAULT_KIND,
    KEYS,
    MANUAL,
    MODULE,
    PURCHASES,
    UNTIL,
    by_law,
    counts,
)
from autodo.ports.assistant import ASSISTANT
from autodo.ports.scopes import Source
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.archive import Document

TRACK = "warranty.track"
DESCRIPTION = "Warranties: a purchase that lasts, its proof of purchase and when its warranty ends."
DOCUMENT_SOURCE = "document:"


@dataclass(frozen=True, slots=True)
class Warranty:
    """A subject's warranty, as What I know and an opened paper show it (CFG-042, WRT-003)."""

    bought_on: date | None
    until: date | None
    by_law: bool
    """``until`` is exactly two years after ``bought_on``."""
    paper_id: int | None = None
    """The invoice or receipt the dates came from, to open."""
    shop: str | None = None
    amount_minor: int | None = None
    currency: str | None = None


def _source_document(source: str) -> int | None:
    if source.startswith(DOCUMENT_SOURCE):
        tail = source[len(DOCUMENT_SOURCE) :]
        if tail.isdigit():
            return int(tail)
    return None


class WarrantyService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def module(self) -> Module:
        return Module(MODULE, DESCRIPTION, keys=KEYS)

    # ── a subject's warranty (CFG-042, WRT-003, WRT-004) ────────────────────
    def _current(self, session: SqliteSession, subject_id: int) -> dict[str, Any]:
        found: dict[str, Any] = {}
        for fact in session.subject_facts([subject_id], include_sensitive=False):
            if fact.fact_key in (BOUGHT_ON, UNTIL):
                found[fact.fact_key] = fact
        return found

    def warranty(self, subject_id: int) -> Warranty | None:
        """A subject's warranty; ``None`` when it has none."""
        live = self.instance.subjects.live(subject_id).item_id
        with self._session() as session:
            facts = self._current(session, live)
            if not facts:
                return None
            bought = facts.get(BOUGHT_ON)
            until = facts.get(UNTIL)
            on = date.fromisoformat(bought.value) if bought and bought.value else None
            end = date.fromisoformat(until.value) if until and until.value else None
            paper: Document | None = None
            for fact in (bought, until):
                doc = _source_document(fact.source) if fact is not None else None
                if doc is not None:
                    paper = session.get_document(doc)
                    if paper is not None:
                        break
        return Warranty(
            on,
            end,
            on is not None and end is not None and end == by_law(on),
            paper.item_id if paper else None,
            paper.counterparty if paper else None,
            paper.amount_minor if paper else None,
            paper.currency if paper else None,
        )

    def of_thing(self, document_id: int) -> tuple[str, Warranty] | None:
        """The thing an invoice or receipt is about, and its warranty (WRT-003)."""
        with self._session() as session:
            paper = session.get_document(document_id)
            if paper is None or paper.doc_type not in PURCHASES:
                return None
            things = [
                found
                for link in session.links_of(document_id)
                if link.type == ABOUT and link.from_item == document_id
                for found in (session.get_subject(link.to_item),)
                if found is not None and found.merged_into is None
            ]
        for thing in things:
            warranty = self.warranty(thing.item_id)
            if warranty is not None and warranty.until is not None:
                return thing.name, warranty
        return None

    def save(self, by: str, subject_id: int, bought_on: str, until: str = "") -> int | None:
        """A user stores the day it was bought and the warranty's end; empty is by law (CFG-043)."""
        subject = self.instance.subjects.live(subject_id)
        bought = bought_on.strip()
        try:
            on = date.fromisoformat(bought)
            end = date.fromisoformat(until.strip()) if until.strip() else by_law(on)
        except ValueError:
            raise ActionRefused("the dates are not dates (use YYYY-MM-DD)") from None
        inputs: dict[str, Any] = {
            "subject_id": subject.item_id,
            "bought_on": on.isoformat(),
            "until": end.isoformat(),
        }
        done = self.instance.assistant.request(TRACK, subject.scope_id, inputs, actor=f"user:{by}")
        if done.error:
            raise ActionRefused(done.error)
        return done.action_id

    # ── a filed paper (WRT-002, WRT-005, WRT-006) ───────────────────────────
    def from_paper(self, document_id: int, scope_id: int, item: Mapping[str, Any]) -> int | None:
        """The paper names a durable good: it joins its thing; the action's id, if any."""
        with self._session() as session:
            paper = session.get_document(document_id)
        if paper is None or not str(item.get("name") or "").strip():
            return None
        inputs: dict[str, Any] = {
            "document_id": document_id,
            "name": str(item["name"]),
            "kind": str(item.get("kind") or "") or DEFAULT_KIND,
        }
        if paper.doc_type in PURCHASES:
            if not counts(paper.amount_minor, paper.currency):
                return None
            if paper.date is not None:
                inputs["bought_on"] = paper.date.isoformat()
            stated = str(item.get("until") or "")
            if stated:
                inputs["until"] = stated
            elif paper.date is not None:
                inputs["until"] = by_law(paper.date).isoformat()
            reason = rs.reason("warranty.bought", self.instance.language(), name=inputs["name"])
        elif paper.doc_type == MANUAL:
            reason = rs.reason("warranty.manual", self.instance.language(), name=inputs["name"])
        else:
            return None
        done = self.instance.assistant.request(TRACK, scope_id, inputs, reason)
        return done.action_id

    # ── the tool ────────────────────────────────────────────────────────────
    @staticmethod
    def _find(session: SqliteSession, scope_id: int, name: str) -> int | None:
        want = name.casefold()
        for s in session.subjects():
            if s.scope_id != scope_id or s.merged_into is not None:
                continue
            if s.name.casefold() == want or any(a.casefold() == want for a in s.aliases):
                return s.item_id
        return None

    def _subject(self, call: Call) -> tuple[int, bool]:
        """The subject named by id, or by name in the area, or a new one; and whether it is new."""
        session: SqliteSession = call.session
        given = call.inputs.get("subject_id")
        if isinstance(given, int):
            return session.live_subject(given), False
        try:
            name = check_name(str(call.inputs.get("name") or ""))
            kind_name = check_kind(str(call.inputs.get("kind") or DEFAULT_KIND))
        except SubjectRejected as exc:
            raise ActionRefused(str(exc)) from None
        found = self._find(session, call.scope_id, name)
        if found is not None:
            return found, False
        kind = session.kind_by_name(kind_name)
        kind_id = kind.id if kind else session.add_kind(kind_name, call.at)
        source = "assistant" if call.actor == ASSISTANT else Source.USER.value
        item_id = session.add_item(call.scope_id, SUBJECT_KIND, name, source, call.actor, call.at)
        session.add_subject(item_id, kind_id, None)
        return item_id, True

    def _run(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        subject_id, created = self._subject(call)
        document = call.inputs.get("document_id")
        source = (
            f"{DOCUMENT_SOURCE}{document}"
            if isinstance(document, int)
            else ("assistant" if call.actor == ASSISTANT else Source.USER.value)
        )
        before = self._current(session, subject_id)
        made: list[int] = []
        replaced: list[int] = []
        for key, field, words in (
            (BOUGHT_ON, "bought_on", "Bought on"),
            (UNTIL, "until", "Under warranty until"),
        ):
            value = str(call.inputs.get(field) or "")
            if not value:
                continue
            old = before.get(key)
            if old is not None and old.value == value:
                continue
            made.append(
                self.instance.subjects.store_fact(
                    session, call.at, subject_id, f"{words} {value}", key, value, source=source
                )
            )
            if old is not None:
                replaced.append(old.item_id)
        link: int | None = None
        if isinstance(document, int) and session.find_link(document, subject_id, ABOUT) is None:
            link = session.add_link(document, subject_id, ABOUT, 1000, CONFIRMED, call.at)
        if not made and link is None and not created:
            raise ActionRefused("there is nothing new to store")
        return {
            "item_id": subject_id,
            "created": created,
            "facts": made,
            "replaced": replaced,
            "link": link,
        }

    @staticmethod
    def _undo(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        for item_id in result.get("facts", []):
            session.delete_item(int(item_id), call.at.at)
        for item_id in result.get("replaced", []):
            session.set_fact_replaced(int(item_id), None)
        if result.get("link"):
            session.remove_link(int(result["link"]))
        if result.get("created"):
            session.delete_item(int(result["item_id"]), call.at.at)

    def _describe(self, call: Call) -> dict[str, str | None]:
        given = call.inputs.get("subject_id")
        name = self.instance.scopes.title(given) if isinstance(given, int) else None
        return {
            "name": name or str(call.inputs.get("name") or ""),
            "until": str(call.inputs.get("until") or ""),
        }

    def core_tools(self) -> list[Tool]:
        item_id = {"type": "integer", "minimum": 1}
        day = {"type": "string", "format": "date"}
        return [
            Tool(
                TRACK,
                "Keeps a thing that lasts with its proof of purchase, the day it was bought and "
                "the day its warranty ends.",
                {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "subject_id": item_id,
                        "name": {"type": "string", "minLength": 1, "maxLength": 200},
                        "kind": {"type": "string", "minLength": 1, "maxLength": 40},
                        "document_id": item_id,
                        "bought_on": day,
                        "until": day,
                    },
                },
                Kind.ACT,
                self._run,
                effect=Effect.INTERNAL,
                default_level=Level.ACT,
                inverse=self._undo,
                describe=self._describe,
            )
        ]
