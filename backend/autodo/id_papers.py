"""ID papers on an instance: their keys, a scan's holder, and the papers of a subject (IDD,
CFG-040/041).

A passport, an ID card or a driving licence is two facts on the subject that holds it: the date it
runs out, a deadline 120 days ahead (IDD-001), and its number, a sensitive identifier. Both are
stored through ``id_paper.store``, an internal action that can be undone, whether a user typed them
or a scan was read (IDD-002). No behaviour depends on a subject kind's name (P11): any subject can
hold ID papers.
"""

from __future__ import annotations

from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.assistant.links import ABOUT, CONFIRMED
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.identity import (
    ID_KEYS,
    MODULE,
    PAPERS,
    Reading,
    expiry_key,
    masked,
    number_key,
    paper_of,
)
from autodo.core.scopes.modules import Module
from autodo.ports.assistant import ASSISTANT
from autodo.ports.scopes import Source
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

STORE = "id_paper.store"
DESCRIPTION = "ID papers: when a passport, ID card or driving licence runs out, and its number."
HOLDER_KIND = "person"
"""The kind a scan's new holder gets: data, like every kind (SBJ-001)."""
NO_SUCH_PAPER = "there is no such ID paper"
WORDS = {"passport": "passport", "id_card": "ID card", "driving_licence": "driving licence"}
NAMES = {"passport": "Passport", "id_card": "ID card", "driving_licence": "Driving licence"}
NO_NUMBER_FROM_CHAT = "a number is only typed in What I know or read from a scan"


@dataclass(frozen=True, slots=True)
class Paper:
    """One ID paper of a subject, as a screen shows it (CFG-040)."""

    paper: str
    expiry: date | None
    last: str | None
    """The number's last two characters, or ``None`` without a number."""


class IdPaperService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def module(self) -> Module:
        return Module(MODULE, DESCRIPTION, keys=ID_KEYS)

    # ── the papers of a subject (CFG-040) ───────────────────────────────────
    def _current(self, session: SqliteSession, subject_id: int) -> dict[str, Any]:
        found: dict[str, Any] = {}
        for fact in session.subject_facts([subject_id], include_sensitive=True):
            known = paper_of(fact.fact_key or "")
            if known is not None:
                found[fact.fact_key or ""] = fact
        return found

    def papers(self, subject_id: int) -> list[Paper]:
        """A subject's ID papers; empty when it has none (CFG-040.c)."""
        live = self.instance.subjects.live(subject_id).item_id
        with self._session() as session:
            facts = self._current(session, live)
        if not facts:
            return []
        rows: list[Paper] = []
        for paper in PAPERS:
            when = facts.get(expiry_key(paper))
            number = facts.get(number_key(paper))
            rows.append(
                Paper(
                    paper,
                    date.fromisoformat(when.value) if when and when.value else None,
                    masked(number.value) if number and number.value else None,
                )
            )
        return rows

    def number(self, by: str, subject_id: int, paper: str) -> str:
        """The whole number, for Show number; the read is audited (CFG-040.b)."""
        if paper not in PAPERS:
            raise ActionRefused(NO_SUCH_PAPER)
        subject = self.instance.subjects.live(subject_id)
        with self._session() as session:
            fact = self._current(session, subject.item_id).get(number_key(paper))
            if fact is None or not fact.value:
                raise ActionRefused("there is no number for this paper")
            at = self.instance.attribution(f"user:{by}")
            facts = {"name": subject.name, "paper": paper}
            session.add_event(at, "memory", "fact.read_sensitive", facts, subject.name)
            return str(fact.value)

    def save(
        self, by: str, subject_id: int, paper: str, expiry: str, number: str = ""
    ) -> int | None:
        """A user stores a paper's date and, optionally, its number (CFG-041)."""
        subject = self.instance.subjects.live(subject_id)
        inputs: dict[str, Any] = {"subject_id": subject.item_id, "paper": paper}
        if expiry.strip():
            inputs["expiry"] = expiry.strip()
        if number.strip():
            inputs["number"] = number.strip()
        done = self.instance.assistant.request(STORE, subject.scope_id, inputs, actor=f"user:{by}")
        if done.error:
            raise ActionRefused(done.error)
        return done.action_id

    # ── a scan (IDD-002, IDD-004) ───────────────────────────────────────────
    def _holder_by_name(
        self, session: SqliteSession, scope_id: int, reading: Reading
    ) -> int | None:
        """The one subject in the area named as the holder; full name first, then first name."""
        subjects = [
            s for s in session.subjects() if s.scope_id == scope_id and s.merged_into is None
        ]
        for wanted in (reading.name, reading.first_name):
            if not wanted:
                continue
            want = wanted.casefold()
            hits = [
                s
                for s in subjects
                if s.name.casefold() == want or any(a.casefold() == want for a in s.aliases)
            ]
            if len(hits) == 1:
                return hits[0].item_id
            if len(hits) > 1:
                return None
        return None

    def from_scan(self, document_id: int, scope_id: int, reading: Reading) -> int | None:
        """Store what a scan's machine-readable lines say on its holder; the holder's id."""
        keys = self.instance.assistant.keys
        if keys.get(expiry_key(reading.paper)) is None:
            return None
        number = {"key": number_key(reading.paper), "value": reading.number}
        reason = f"the machine-readable lines of a scanned {WORDS[reading.paper]} name its holder"
        with self._session() as session:
            holder = self.instance.subjects.resolve(session, [number])
            if holder is None:
                holder = self._holder_by_name(session, scope_id, reading)
        if holder is None:
            holder = self.instance.subjects.create(
                ASSISTANT, scope_id, reading.name, HOLDER_KIND, reason=reason
            )
            if holder is None:
                return None
        inputs: dict[str, Any] = {
            "subject_id": holder,
            "paper": reading.paper,
            "expiry": reading.expiry.isoformat(),
            "number": reading.number,
            "document_id": document_id,
        }
        holder_scope = self.instance.subjects.live(holder).scope_id
        self.instance.assistant.request(STORE, holder_scope, inputs, reason)
        return holder

    # ── the tool ────────────────────────────────────────────────────────────
    def _run_store(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        paper = str(call.inputs["paper"])
        if paper not in PAPERS:
            raise ActionRefused(NO_SUCH_PAPER)
        subject_id = int(call.inputs["subject_id"])
        document = call.inputs.get("document_id")
        if call.actor == ASSISTANT and call.inputs.get("number") and not isinstance(document, int):
            raise ActionRefused(NO_NUMBER_FROM_CHAT)
        source = (
            f"document:{document}"
            if isinstance(document, int)
            else ("assistant" if call.actor == ASSISTANT else Source.USER.value)
        )
        before = self._current(session, session.live_subject(subject_id))
        made: list[int] = []
        replaced: list[int] = []
        for key, field in ((expiry_key(paper), "expiry"), (number_key(paper), "number")):
            value = str(call.inputs.get(field) or "")
            if not value:
                continue
            old = before.get(key)
            if old is not None and old.value == value:
                continue
            text = (
                f"{NAMES[paper]} runs out on {value}"
                if field == "expiry"
                else f"{NAMES[paper]} number"
            )
            made.append(
                self.instance.subjects.store_fact(
                    session, call.at, subject_id, text, key, value, source=source
                )
            )
            if old is not None:
                replaced.append(old.item_id)
        if not made and not isinstance(document, int):
            raise ActionRefused("there is nothing new to store")
        link: int | None = None
        if isinstance(document, int) and session.find_link(document, subject_id, ABOUT) is None:
            link = session.add_link(document, subject_id, ABOUT, 1000, CONFIRMED, call.at)
        return {"item_id": subject_id, "facts": made, "replaced": replaced, "link": link}

    @staticmethod
    def _undo_store(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        for item_id in result.get("facts", []):
            session.delete_item(int(item_id), call.at.at)
        for item_id in result.get("replaced", []):
            session.set_fact_replaced(int(item_id), None)
        if result.get("link"):
            session.remove_link(int(result["link"]))

    def _after_store(self, _call: Call, result: Mapping[str, Any]) -> None:
        """A new date may be a deadline that came up, or settle the old one (TSK-003, TSK-005)."""
        if result.get("facts"):
            self.instance.deadlines.check()

    def _describe(self, call: Call) -> dict[str, str | None]:
        """Never the number: what the action log shows may reach a screen or a model."""
        return {
            "name": self.instance.scopes.title(call.inputs.get("subject_id")),
            "paper": str(call.inputs.get("paper") or ""),
            "expiry": str(call.inputs.get("expiry") or ""),
        }

    def core_tools(self) -> list[Tool]:
        item_id = {"type": "integer", "minimum": 1}
        return [
            Tool(
                STORE,
                "Stores when an ID paper of a subject runs out, and its number.",
                {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "subject_id": item_id,
                        "paper": {"type": "string", "enum": list(PAPERS)},
                        "expiry": {"type": "string", "format": "date"},
                        "number": {"type": "string", "minLength": 1, "maxLength": 40},
                        "document_id": item_id,
                    },
                    "required": ["subject_id", "paper"],
                },
                Kind.ACT,
                self._run_store,
                effect=Effect.INTERNAL,
                default_level=Level.ACT,
                inverse=self._undo_store,
                describe=self._describe,
                after=self._after_store,
            )
        ]
