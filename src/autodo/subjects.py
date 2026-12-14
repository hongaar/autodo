"""Subjects, well-known keys and links on an instance (SBJ, LNK, MEM-008; design D4 to D6).

The composition root for ``core/assistant`` subjects and links: subject and link tools for the
executor, facts about subjects, item pages, the item context with subjects, and the known values
that feed redaction.
"""

from __future__ import annotations

from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from autodo.adapters.sqlite.store import SqliteSession
from autodo.core.assistant.keys import FactKey, KeyRejected, normalise, parse_value
from autodo.core.assistant.links import ABOUT, CONFIRMED, PROPOSED, SUBJECT_KIND, LinkRejected
from autodo.core.assistant.subjects import (
    SubjectRejected,
    check_kind,
    check_name,
    label_for,
)
from autodo.core.assistant.tools import Call, Describe, Effect, Kind, Level, ScopeOf, Tool
from autodo.core.llm.redaction import KnownValue
from autodo.core.llm.workloads import PER_MILLE
from autodo.core.memory.items import MemoryRejected, check_text, sensitivity
from autodo.core.scopes.context import (
    ContextSubject,
    Entry,
    ItemContext,
    Related,
    build_item,
)
from autodo.ports.assistant import ASSISTANT, Action, Link, Subject
from autodo.ports.scopes import (
    SCOPE_ANCHOR,
    SUBJECT_ANCHOR,
    Fact,
    Item,
    Source,
    SubjectMissing,
)
from autodo.ports.store import Attribution
from autodo.scopes import FACT, ActionRefused, title_of

if TYPE_CHECKING:
    from autodo.assistant import AssistantService, Requested
    from autodo.instance import Instance

RECENT = timedelta(days=7)
NO_SUCH_SUBJECT = "there is no such subject"
CHAT_SENSITIVE = "a sensitive fact can only be added on the memory page"
CHAT_SUBJECTS, FIND_LIMIT, SEARCH_LIMIT = 50, 20, 50


@dataclass(frozen=True, slots=True)
class LinkRow:
    link: Link
    other: Item
    other_scope: str
    other_title: str
    """The other end's title; a merged subject shows the subject it was merged into."""


@dataclass(frozen=True, slots=True)
class ItemPage:
    item: Item
    scope: str
    outgoing: dict[str, list[LinkRow]]
    incoming: dict[str, list[LinkRow]]
    proposed: list[LinkRow]
    actions: list[Action]


@dataclass(frozen=True, slots=True)
class SubjectRow:
    subject: Subject
    scope: str
    recent: bool
    """Created by the assistant in the last 7 days (SBJ-007)."""
    duplicate_of: str | None


@dataclass(frozen=True, slots=True)
class SubjectPage:
    subject: Subject
    scope: str
    facts: list[Fact]
    history: list[Fact]
    page: ItemPage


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


class SubjectService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @property
    def assistant(self) -> AssistantService:
        return self.instance.assistant

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _at(self, actor: str) -> Attribution:
        return self.instance.attribution(actor)

    # ── keys (SBJ-002) ──────────────────────────────────────────────────────
    def key(self, name: str) -> FactKey:
        found = self.assistant.keys.get(name)
        if found is None:
            raise ActionRefused(f"there is no key {name}")
        return found

    # ── facts about subjects (MEM-008, SBJ-003) ─────────────────────────────
    def _store_fact(
        self,
        session: SqliteSession,
        at: Attribution,
        subject_id: int,
        text: str,
        key: str | None = None,
        value: str | None = None,
        sensitive: bool = False,
        source: str = Source.USER.value,
        confidence_pm: int = PER_MILLE,
    ) -> int:
        declared: FactKey | None = None
        if key:
            declared = self.key(key)
            try:
                value = parse_value(declared, value or "")
            except KeyRejected as exc:
                raise ActionRefused(str(exc)) from None
            text = text.strip() or f"{declared.name}: {value}"
            sensitive = sensitive or declared.sensitive or declared.always_sensitive
        else:
            key, value = None, None
        try:
            text = check_text(text)
        except MemoryRejected as exc:
            raise ActionRefused(str(exc)) from None
        flag = sensitivity(text, sensitive)
        try:
            live = session.live_subject(subject_id)
        except SubjectMissing:
            raise ActionRefused(NO_SUCH_SUBJECT) from None
        found = session.get_item(live)
        if found is None:
            raise ActionRefused(NO_SUCH_SUBJECT)
        item_id = session.add_item(found.scope_id, FACT, title_of(text), source, at.actor, at)
        session.add_fact(
            item_id, text, confidence_pm, flag, None, at, SUBJECT_ANCHOR, live, key, value
        )
        return item_id

    def add_fact(
        self,
        by: str,
        subject_id: int,
        text: str,
        key: str = "",
        value: str = "",
        sensitive: bool = False,
    ) -> int:
        """A user adds a fact about a subject (MEM-008.b/c, SBJ-002.b)."""
        actor = f"user:{by}"
        at = self._at(actor)
        with self._session() as session:
            item_id = self._store_fact(session, at, subject_id, text, key or None, value, sensitive)
            fact = session.get_fact(item_id)
            if fact is None:
                raise ActionRefused("the fact was not stored")
            subject = session.get_item(fact.anchor_id)
            name = subject.title if subject else "?"
            if fact.sensitive:
                session.add_event(at, "memory", "fact.added_sensitive", {"name": name}, name)
            else:
                facts = {"fact": fact.text, "name": name}
                session.add_event(at, "memory", "fact.added_about", facts, name)
        if key:
            self.instance.deadlines.check()
        return item_id

    def _after_facts(self, _call: Call, result: Mapping[str, Any]) -> None:
        """Keyed facts may be deadlines that came up, or replace one (TSK-003, TSK-005)."""
        if result.get("facts"):
            self.instance.deadlines.check()

    # ── subjects (SBJ-001, SBJ-005, SBJ-006) ────────────────────────────────
    def subject(self, subject_id: int) -> Subject:
        with self._session() as session:
            found = session.get_subject(subject_id)
        if found is None:
            raise ActionRefused(NO_SUCH_SUBJECT)
        return found

    def live(self, subject_id: int) -> Subject:
        """The subject itself, or the one it was merged into (SBJ-006.a)."""
        with self._session() as session:
            try:
                live = session.live_subject(subject_id)
            except SubjectMissing:
                raise ActionRefused(NO_SUCH_SUBJECT) from None
        return self.subject(live)

    def create(
        self,
        actor: str,
        scope_id: int,
        name: str,
        kind: str,
        facts: list[dict[str, Any]] | None = None,
        reason: str = "",
    ) -> int | None:
        """Create a subject through ``subject.create``; the subject id when it ran."""
        inputs: dict[str, Any] = {"name": name, "kind": kind}
        if facts:
            inputs["facts"] = facts
        done = self.assistant.request("subject.create", scope_id, inputs, reason, actor=actor)
        return None if done.result is None else int(done.result["item_id"])

    def _resolve(self, session: SqliteSession, facts: list[Mapping[str, Any]]) -> int | None:
        """An existing subject with the same identifying value (SBJ-005.a)."""
        wanted: dict[str, set[str]] = {}
        for f in facts:
            key = self.assistant.keys.get(str(f.get("key") or ""))
            if key is not None and key.identifying and f.get("value"):
                wanted.setdefault(key.name, set()).add(normalise(str(f["value"])))
        if not wanted:
            return None
        for fact in session.keyed_facts():
            if fact.anchor_kind != SUBJECT_ANCHOR or fact.fact_key not in wanted:
                continue
            if normalise(fact.value or "") not in wanted[fact.fact_key]:
                continue
            subject = session.get_subject(fact.anchor_id)
            if subject is not None and subject.merged_into is None:
                return subject.item_id
        return None

    def _run_create(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        try:
            name = check_name(str(call.inputs["name"]))
            kind_name = check_kind(str(call.inputs["kind"]))
        except SubjectRejected as exc:
            raise ActionRefused(str(exc)) from None
        facts: list[Mapping[str, Any]] = list(call.inputs.get("facts") or [])
        existing = self._resolve(session, facts)
        if existing is not None:
            return {"item_id": existing, "resolved": True, "facts": []}
        kind = session.kind_by_name(kind_name)
        kind_id = kind.id if kind else session.add_kind(kind_name, call.at)
        twin = next(
            (
                s.item_id
                for s in session.subjects()
                if s.kind_id == kind_id and s.name.casefold() == name.casefold()
            ),
            None,
        )
        source = "assistant" if call.actor == ASSISTANT else Source.USER.value
        item_id = session.add_item(call.scope_id, SUBJECT_KIND, name, source, call.actor, call.at)
        session.add_subject(item_id, kind_id, twin)
        fact_ids = [
            self._store_fact(
                session,
                call.at,
                item_id,
                str(f.get("text") or ""),
                str(f.get("key") or "") or None,
                str(f.get("value") or ""),
                bool(f.get("sensitive", False)),
                source,
            )
            for f in facts
        ]
        return {"item_id": item_id, "resolved": False, "facts": fact_ids}

    def _undo_create(self, call: Call, result: Mapping[str, Any]) -> None:
        if result.get("resolved"):
            return
        session: SqliteSession = call.session
        for item_id in [*result.get("facts", []), result["item_id"]]:
            session.delete_item(int(item_id), call.at.at)

    def _run_merge(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        try:
            source = session.live_subject(int(call.inputs["subject_id"]))
            into = session.live_subject(int(call.inputs["into"]))
        except SubjectMissing:
            raise ActionRefused(NO_SUCH_SUBJECT) from None
        if source == into:
            raise ActionRefused("a subject cannot be merged into itself")
        gone = session.get_subject(source)
        target = session.get_item(into)
        if gone is None or target is None:
            raise ActionRefused(NO_SUCH_SUBJECT)
        moved_facts: list[list[int]] = []
        for fact in session.subject_facts([source], include_sensitive=True, current_only=False):
            moved_facts.append([fact.item_id, fact.scope_id])
            session.set_fact_anchor(fact.item_id, into, fact.replaced_by)
            session.set_item_scope(fact.item_id, target.scope_id)
        moved_links: list[list[int]] = []
        removed: list[dict[str, Any]] = []
        for link in session.links_of(source):
            new_from = into if link.from_item == source else link.from_item
            new_to = into if link.to_item == source else link.to_item
            if new_from == new_to or session.find_link(new_from, new_to, link.type) is not None:
                removed.append(_link_json(link))
                session.remove_link(link.id)
                continue
            moved_links.append([link.id, link.from_item, link.to_item])
            session.move_link_end(link.id, new_from, new_to)
        moved_aliases = [a for a, _text, _from in session.aliases(source)]
        for alias_id in moved_aliases:
            session.move_alias(alias_id, into)
        alias = session.add_alias(into, gone.name, source)
        session.set_merged(source, into)
        return {
            "item_id": into,
            "source": source,
            "facts": moved_facts,
            "links": moved_links,
            "removed_links": removed,
            "aliases": moved_aliases,
            "alias": alias,
        }

    def _undo_merge(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        source = int(result["source"])
        session.set_merged(source, None)
        session.remove_alias(int(result["alias"]))
        for alias_id in result.get("aliases", []):
            session.move_alias(int(alias_id), source)
        for link_id, old_from, old_to in result.get("links", []):
            session.move_link_end(int(link_id), int(old_from), int(old_to))
        for data in result.get("removed_links", []):
            session.restore_link(_link_from(data))
        for fact_id, scope_id in result.get("facts", []):
            fact = session.get_fact(int(fact_id))
            session.set_fact_anchor(int(fact_id), source, fact.replaced_by if fact else None)
            session.set_item_scope(int(fact_id), int(scope_id))

    def _run_move(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        try:
            subject_id = session.live_subject(int(call.inputs["subject_id"]))
        except SubjectMissing:
            raise ActionRefused(NO_SUCH_SUBJECT) from None
        target = int(call.inputs["scope_id"])
        if session.get_scope(target) is None:
            raise ActionRefused("there is no such area")
        item = session.get_item(subject_id)
        if item is None:
            raise ActionRefused(NO_SUCH_SUBJECT)
        facts = session.subject_facts([subject_id], include_sensitive=True, current_only=False)
        moved = [[subject_id, item.scope_id]] + [[f.item_id, f.scope_id] for f in facts]
        for item_id, _old in moved:
            session.set_item_scope(item_id, target)
        return {"item_id": subject_id, "moved": moved}

    @staticmethod
    def _undo_move(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        for item_id, scope_id in result.get("moved", []):
            session.set_item_scope(int(item_id), int(scope_id))

    def merge(self, by: str, subject_id: int, into: int) -> int:
        """A user puts two subjects together (SBJ-006); the action's id, for its undo."""
        scope = self.subject(subject_id).scope_id
        return self._acted(
            self.assistant.request(
                "subject.merge", scope, {"subject_id": subject_id, "into": into}, actor=f"user:{by}"
            )
        )

    def move(self, by: str, subject_id: int, scope_id: int) -> int:
        """A user moves a subject and its facts to another area; the action's id."""
        scope = self.subject(subject_id).scope_id
        return self._acted(
            self.assistant.request(
                "subject.move_scope",
                scope,
                {"subject_id": subject_id, "scope_id": scope_id},
                actor=f"user:{by}",
            )
        )

    @staticmethod
    def _acted(found: Requested) -> int:
        if found.error is not None:
            raise ActionRefused(found.error)
        if found.action_id is None:
            raise ActionRefused("nothing was done")
        return found.action_id

    def not_same(self, by: str, subject_id: int) -> int | None:
        """The subject is not the same as the one it was flagged a possible duplicate of: the
        flag is cleared and audited, and the other subject's id returned for an undo (SBJ-011)."""
        subject = self.subject(subject_id)
        other = subject.possible_duplicate_of
        if other is None:
            return None
        self._flag(by, subject, other, None, "subject.not_same")
        return other

    def same_again(self, by: str, subject_id: int, other: int) -> None:
        """Undo of Not the same: the flag is back (SBJ-011)."""
        subject = self.subject(subject_id)
        if subject.possible_duplicate_of == other:
            return
        self._flag(by, subject, other, other, "subject.not_same_undone")

    def _flag(self, by: str, subject: Subject, other: int, flag: int | None, kind: str) -> None:
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_possible_duplicate(subject.item_id, flag)
            session.add_event(
                at,
                "subject",
                kind,
                {"name": subject.name, "other": self.instance.scopes.title(other)},
                str(subject.item_id),
            )

    # ── links (LNK-001 to LNK-003) ──────────────────────────────────────────
    def _end(self, session: SqliteSession, item_id: int) -> Item:
        found = session.get_item(item_id)
        if found is None or found.deleted_at is not None:
            raise ActionRefused("there is no such item")
        if found.kind == SUBJECT_KIND:
            live = session.live_subject(item_id)
            if live != item_id:
                moved = session.get_item(live)
                if moved is None:
                    raise ActionRefused(NO_SUCH_SUBJECT)
                return moved
        return found

    def _run_link(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        start = self._end(session, int(call.inputs["from_item"]))
        end = self._end(session, int(call.inputs["to_item"]))
        name = str(call.inputs["type"])
        try:
            link_type = self.assistant.link_types.check(
                name, start.kind, end.kind, start.id == end.id
            )
        except LinkRejected as exc:
            raise ActionRefused(str(exc)) from None
        refused = link_type.allows(start.id, end.id, session) if link_type.allows else None
        if refused is not None:
            raise ActionRefused(refused)
        existing = session.find_link(start.id, end.id, name)
        if existing is not None:
            return {"item_id": start.id, "link_id": existing.id, "existed": True}
        confidence = float(call.inputs.get("confidence", 1))
        threshold = float(call.inputs.get("threshold", 0))
        state = PROPOSED if confidence < threshold else CONFIRMED
        link_id = session.add_link(
            start.id, end.id, name, round(confidence * PER_MILLE), state, call.at
        )
        if state == PROPOSED:
            self._match(session, link_id)
        return {"item_id": start.id, "link_id": link_id, "existed": False}

    @staticmethod
    def _undo_link(call: Call, result: Mapping[str, Any]) -> None:
        if not result.get("existed"):
            session: SqliteSession = call.session
            session.remove_link(int(result["link_id"]))

    @staticmethod
    def _run_unlink(call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        link = session.get_link(int(call.inputs["link_id"]))
        if link is None:
            raise ActionRefused("there is no such link")
        session.remove_link(link.id)
        return {"item_id": link.from_item, "link": _link_json(link)}

    @staticmethod
    def _undo_unlink(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        session.restore_link(_link_from(result["link"]))

    def _match(self, session: SqliteSession, link_id: int) -> str | None:
        link = session.get_link(link_id)
        if link is None or link.state != PROPOSED:
            return None
        for matcher in self.assistant.link_types.matchers:
            if matcher.link_type == link.type and matcher.accepts(link, session):
                session.confirm_link(link.id, matcher.name)
                return matcher.name
        return None

    def run_matchers(self, link_id: int) -> str | None:
        """Run the matchers of a proposed link; the confirming matcher's name (LNK-003.b)."""
        with self._session() as session:
            return self._match(session, link_id)

    def link(
        self,
        actor: str,
        from_item: int,
        to_item: int,
        type: str,
        reason: str = "",
        confidence: float = 1.0,
        threshold: float = 0.0,
    ) -> int | None:
        """Create a link through ``link.create``; its id when it ran."""
        with self._session() as session:
            start = session.get_item(from_item)
        if start is None:
            raise ActionRefused("there is no such item")
        inputs = {
            "from_item": from_item,
            "to_item": to_item,
            "type": type,
            "confidence": confidence,
            "threshold": threshold,
        }
        done = self.assistant.request("link.create", start.scope_id, inputs, reason, actor=actor)
        return None if done.result is None else int(done.result["link_id"])

    def confirm(self, by: str, link_id: int) -> None:
        at = self._at(f"user:{by}")
        with self._session() as session:
            link = session.get_link(link_id)
            if link is None:
                raise ActionRefused("there is no such link")
            if link.state == CONFIRMED:
                return
            session.confirm_link(link_id, None)
            session.add_event(
                at, "link", "link.confirmed", {"link": link_id, "type": link.type}, str(link_id)
            )

    def unlink(self, by: str, link_id: int) -> None:
        with self._session() as session:
            link = session.get_link(link_id)
            start = None if link is None else session.get_item(link.from_item)
        if link is None or start is None:
            raise ActionRefused("there is no such link")
        self.assistant.request(
            "link.remove", start.scope_id, {"link_id": link_id}, actor=f"user:{by}"
        )

    # ── pages (LNK-004, SBJ-007) ────────────────────────────────────────────
    def item_page(self, item_id: int) -> ItemPage:
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        with self._session() as session:
            item = session.get_item(item_id)
            if item is None or item.deleted_at is not None:
                raise ActionRefused("there is no such item")
            outgoing: dict[str, list[LinkRow]] = {}
            incoming: dict[str, list[LinkRow]] = {}
            proposed: list[LinkRow] = []
            for link in session.links_of(item_id):
                other_id = link.to_item if link.from_item == item_id else link.from_item
                other = session.get_item(other_id)
                if other is None:
                    continue
                title = other.title
                if other.kind == SUBJECT_KIND:
                    try:
                        live = session.get_item(session.live_subject(other_id))
                        title = live.title if live else title
                    except SubjectMissing:
                        pass
                row = LinkRow(link, other, names.get(other.scope_id, "?"), title)
                if link.state == PROPOSED:
                    proposed.append(row)
                elif link.from_item == item_id:
                    outgoing.setdefault(link.type, []).append(row)
                else:
                    incoming.setdefault(link.type, []).append(row)
            actions = session.actions(item_id=item_id, limit=100)
        return ItemPage(item, names.get(item.scope_id, "?"), outgoing, incoming, proposed, actions)

    def subject_rows(self) -> list[SubjectRow]:
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        now = self.instance.clock()
        with self._session() as session:
            subjects = session.subjects()
        by_id = {s.item_id: s for s in subjects}
        rows = [
            SubjectRow(
                s,
                names.get(s.scope_id, "?"),
                s.created_by == ASSISTANT and now - s.created_at <= RECENT,
                by_id[s.possible_duplicate_of].name if s.possible_duplicate_of in by_id else None,
            )
            for s in subjects
        ]
        return sorted(rows, key=lambda r: (r.subject.kind.casefold(), r.scope, r.subject.name))

    def subject_page(self, subject_id: int) -> SubjectPage:
        subject = self.subject(subject_id)
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        with self._session() as session:
            every = session.subject_facts([subject_id], include_sensitive=True, current_only=False)
        current = [f for f in every if f.replaced_by is None]
        history = [f for f in every if f.replaced_by is not None]
        return SubjectPage(
            subject, names.get(subject.scope_id, "?"), current, history, self.item_page(subject_id)
        )

    # ── context and redaction (SBJ-004, SBJ-008, SBJ-009) ───────────────────
    def _context_subject(self, session: SqliteSession, subject: Subject) -> ContextSubject:
        facts = session.subject_facts([subject.item_id], include_sensitive=False)
        related: list[Related] = []
        for link in session.links_of(subject.item_id):
            if link.state != CONFIRMED or link.type == ABOUT:
                continue
            other_id = link.to_item if link.from_item == subject.item_id else link.from_item
            other = session.get_subject(other_id)
            if other is not None:
                related.append(Related(other.name, other.kind, link.type))
        return ContextSubject(
            subject.item_id,
            subject.name,
            subject.kind,
            tuple(Entry(f.item_id, f.text, f.created_at, f.confidence_pm) for f in facts),
            tuple(related),
        )

    def about(self, item_id: int) -> list[Subject]:
        """The subjects an item is about, through confirmed ``about`` links."""
        with self._session() as session:
            found: list[Subject] = []
            for link in session.links_of(item_id):
                if link.type == ABOUT and link.from_item == item_id and link.state == CONFIRMED:
                    try:
                        subject = session.get_subject(session.live_subject(link.to_item))
                    except SubjectMissing:
                        continue
                    if subject is not None and subject not in found:
                        found.append(subject)
        return found

    def item_context(self, item_id: int, budget: int) -> ItemContext:
        """The context of a workload call for an item (SBJ-008, design D6)."""
        item = self.instance.scopes.item(item_id)
        with self._session() as session:
            scopes = self.instance.scopes.context_scopes(session, [item.scope_id])
            subjects = [self._context_subject(session, s) for s in self.about(item_id)]
        return build_item(scopes, subjects, budget)

    def known_values(self) -> list[KnownValue]:
        """Names, aliases and identifying or redacted values of live subjects (SBJ-009)."""
        try:
            store = self.instance.store
        except Exception:
            return []
        with store.session() as session:
            subjects = session.subjects()
            facts = session.keyed_facts()
        by_id = {s.item_id: s for s in subjects}
        found: list[KnownValue] = []
        for s in subjects:
            label = label_for(s.kind)
            found.extend(KnownValue(label, text) for text in (s.name, *s.aliases) if text.strip())
        for fact in facts:
            subject = by_id.get(fact.anchor_id) if fact.anchor_kind == SUBJECT_ANCHOR else None
            key = self.assistant.keys.get(fact.fact_key or "")
            if subject is None or key is None or not fact.value:
                continue
            if key.identifying or key.redacted:
                found.append(KnownValue(label_for(subject.kind), fact.value))
        return found

    # ── tools (design D1) ───────────────────────────────────────────────────
    def _read_subject(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        try:
            live = session.live_subject(int(call.inputs["subject_id"]))
        except SubjectMissing:
            raise ActionRefused(NO_SUCH_SUBJECT) from None
        subject = session.get_subject(live)
        if subject is None:
            raise ActionRefused(NO_SUCH_SUBJECT)
        shown = self._context_subject(session, subject)
        return {
            "id": subject.item_id,
            "name": subject.name,
            "kind": subject.kind,
            "facts": [{"id": f.item_id, "text": f.text} for f in shown.facts],
            "related": [{"name": r.name, "kind": r.kind, "link": r.link} for r in shown.related],
        }

    def _scope_order(self, session: SqliteSession, scope_id: int) -> dict[int, tuple[int, str]]:
        """Every area, ranked: the asking area first, then the rest by name (CHT-016, MEM-009)."""
        return {
            sc.id: (0, "") if sc.id == scope_id else (1, sc.name.casefold())
            for sc in session.list_scopes()
        }

    def chat_subjects(self, scope_id: int) -> list[dict[str, Any]]:
        """The subjects chat sees, the conversation's area first (CHT-016)."""
        with self._session() as session:
            rank = self._scope_order(session, scope_id)
            names = {sc.id: sc.name for sc in session.list_scopes()}
            found = sorted(
                session.subjects(),
                key=lambda sb: (rank.get(sb.scope_id, (len(rank), "")), sb.name.casefold()),
            )
        return [
            {
                "id": sb.item_id,
                "name": sb.name,
                "kind": sb.kind,
                "scope": names.get(sb.scope_id, ""),
            }
            for sb in found[:CHAT_SUBJECTS]
        ]

    def _find_subjects(self, call: Call) -> dict[str, Any]:
        """Subjects by name or alias, and kind, in every scope; the asking scope first (SBJ-010)."""
        session: SqliteSession = call.session
        text = " ".join(str(call.inputs["text"]).split()).casefold()
        kind = " ".join(str(call.inputs.get("kind") or "").split()).casefold()
        rank = self._scope_order(session, call.scope_id)
        names = {sc.id: sc.name for sc in session.list_scopes()}
        found = [
            sb
            for sb in session.subjects()
            if any(text in n.casefold() for n in (sb.name, *sb.aliases))
            and (not kind or sb.kind.casefold() == kind)
        ]
        found.sort(key=lambda sb: (rank.get(sb.scope_id, (len(rank), "")), sb.name.casefold()))
        return {
            "results": [
                {
                    "id": sb.item_id,
                    "name": sb.name,
                    "kind": sb.kind,
                    "scope": names.get(sb.scope_id, ""),
                }
                for sb in found[:FIND_LIMIT]
            ]
        }

    def _search_memory(self, call: Call) -> dict[str, Any]:
        """Memory search in every scope, nearest first; sensitive facts never load (MEM-009)."""
        session: SqliteSession = call.session
        text = str(call.inputs["text"]).casefold()
        rank = self._scope_order(session, call.scope_id)
        ids = list(rank)
        names = {sc.id: sc.name for sc in session.list_scopes()}
        subjects = {sb.item_id: sb for sb in session.subjects()}
        found: list[tuple[tuple[int, str], dict[str, Any]]] = []
        for f in session.facts(ids, include_sensitive=False):
            if text not in f.text.casefold():
                continue
            entry: dict[str, Any] = {
                "type": "fact",
                "id": f.item_id,
                "text": f.text,
                "scope": names.get(f.scope_id, ""),
            }
            owner = subjects.get(f.anchor_id) if f.anchor_kind == SUBJECT_ANCHOR else None
            if owner is not None:
                entry["subject"] = {"id": owner.item_id, "name": owner.name}
            found.append((rank[f.scope_id], entry))
        for r in session.rules(ids):
            if text in r.text.casefold():
                entry = {
                    "type": "rule",
                    "id": r.item_id,
                    "text": r.text,
                    "scope": names.get(r.scope_id, ""),
                }
                found.append((rank[r.scope_id], entry))
        found.sort(key=lambda pair: pair[0])
        return {"results": [entry for _rank, entry in found[:SEARCH_LIMIT]]}

    # ── facts from chat (MEM-010, MEM-011, MEM-012) ─────────────────────────
    def _fact_add_scope(
        self, session: SqliteSession, inputs: Mapping[str, Any], scope_id: int
    ) -> int:
        """Where ``fact.add`` acts: its subject's scope, else the asking scope (MEM-012)."""
        text = str(inputs.get("text") or "")
        key = str(inputs.get("key") or "")
        declared = self.key(key) if key else None
        if sensitivity(text, bool(declared and (declared.sensitive or declared.always_sensitive))):
            raise ActionRefused(CHAT_SENSITIVE)
        if "subject_id" not in inputs:
            return scope_id
        try:
            live = session.live_subject(int(inputs["subject_id"]))
        except SubjectMissing:
            raise ActionRefused(NO_SUCH_SUBJECT) from None
        found = session.get_subject(live)
        if found is None:
            raise ActionRefused(NO_SUCH_SUBJECT)
        return found.scope_id

    def _run_fact_add(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        text = str(call.inputs.get("text") or "")
        key = str(call.inputs.get("key") or "") or None
        value = str(call.inputs.get("value") or "")
        source = "assistant" if call.actor == ASSISTANT else Source.USER.value
        if "subject_id" in call.inputs:
            item_id = self._store_fact(
                session, call.at, int(call.inputs["subject_id"]), text, key, value, False, source
            )
        else:
            if key:
                raise ActionRefused("a fact with a key belongs to a subject")
            try:
                text = check_text(text)
            except MemoryRejected as exc:
                raise ActionRefused(str(exc)) from None
            item_id = session.add_item(
                call.scope_id, FACT, title_of(text), source, call.actor, call.at
            )
            session.add_fact(
                item_id, text, PER_MILLE, False, None, call.at, SCOPE_ANCHOR, call.scope_id
            )
        fact = session.get_fact(item_id)
        if fact is None or fact.sensitive:
            raise ActionRefused(CHAT_SENSITIVE)
        return {"item_id": item_id, "facts": [item_id] if key else []}

    @staticmethod
    def _undo_fact_add(call: Call, result: Mapping[str, Any]) -> None:
        call.session.delete_item(int(result["item_id"]), call.at.at)

    @staticmethod
    def _fact_remove_scope(
        session: SqliteSession, inputs: Mapping[str, Any], _scope_id: int
    ) -> int:
        """Where ``fact.remove`` acts: the fact's own scope (MEM-011, MEM-012)."""
        fact = session.get_fact(int(inputs["fact_id"]))
        if fact is None:
            raise ActionRefused("there is no such fact")
        if fact.sensitive:
            raise ActionRefused("a sensitive fact can only be removed on the memory page")
        return fact.scope_id

    @staticmethod
    def _run_fact_remove(call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        fact = session.get_fact(int(call.inputs["fact_id"]))
        if fact is None or fact.sensitive:
            raise ActionRefused("there is no such fact")
        session.delete_item(fact.item_id, call.at.at)
        return {"item_id": fact.item_id, "text": fact.text}

    @staticmethod
    def _undo_fact_remove(call: Call, result: Mapping[str, Any]) -> None:
        call.session.restore_item(int(result["item_id"]))

    def _area_name(self, scope_id: object) -> str | None:
        names = {str(s.id): s.name for s in self.instance.scopes.scopes()}
        return names.get(str(scope_id))

    def _link_facts(self, link_id: object) -> dict[str, str | None]:
        with self._session() as session:
            link = session.get_link(int(str(link_id)))
        if link is None:
            return {}
        scopes = self.instance.scopes
        return {"title": scopes.title(link.from_item), "other": scopes.title(link.to_item)}

    def core_tools(self) -> list[Tool]:
        scopes = self.instance.scopes
        obj = "object"
        item_id = {"type": "integer", "minimum": 1}
        ratio = {"type": "number", "minimum": 0, "maximum": 1}
        fact = {
            "type": obj,
            "properties": {
                "text": {"type": "string"},
                "key": {"type": "string"},
                "value": {"type": "string"},
                "sensitive": {"type": "boolean"},
            },
            "additionalProperties": False,
        }

        def act(
            name: str,
            description: str,
            schema: dict[str, Any],
            run: Callable[[Call], dict[str, Any]],
            inverse: Callable[[Call, Mapping[str, Any]], None],
            describe: Describe,
            after: Callable[[Call, Mapping[str, Any]], None] | None = None,
            default_level: Level = Level.ACT,
            scope_of: ScopeOf | None = None,
        ) -> Tool:
            return Tool(
                name,
                description,
                {"type": obj, "additionalProperties": False, **schema},
                Kind.ACT,
                run,
                effect=Effect.INTERNAL,
                default_level=default_level,
                inverse=inverse,
                describe=describe,
                after=after,
                scope_of=scope_of,
            )

        def read(name: str, description: str, schema: dict[str, Any], run: Any) -> Tool:
            return Tool(
                name,
                description,
                {"type": obj, "additionalProperties": False, **schema},
                Kind.READ,
                run,
            )

        return [
            read(
                "memory.search",
                "Searches the facts and rules of every area for a text. Each result says whether "
                "it is a fact or a rule, its id and area, and the subject a fact is about.",
                {"properties": {"text": {"type": "string", "minLength": 1}}, "required": ["text"]},
                self._search_memory,
            ),
            read(
                "subject.find",
                "Finds subjects (people, houses, cars and other things) by name or alias, "
                "optionally of one kind. Returns their ids, names, kinds and areas.",
                {
                    "properties": {
                        "text": {"type": "string", "minLength": 1, "maxLength": 200},
                        "kind": {"type": "string", "minLength": 1, "maxLength": 40},
                    },
                    "required": ["text"],
                },
                self._find_subjects,
            ),
            read(
                "subject.read",
                "Reads a subject: its name, kind, facts with their ids, and related subjects.",
                {"properties": {"subject_id": item_id}, "required": ["subject_id"]},
                self._read_subject,
            ),
            act(
                "subject.create",
                "Creates a subject (a person, house, car or other thing) with optional facts.",
                {
                    "properties": {
                        "name": {"type": "string", "minLength": 1, "maxLength": 200},
                        "kind": {"type": "string", "minLength": 1, "maxLength": 40},
                        "facts": {"type": "array", "items": fact},
                    },
                    "required": ["name", "kind"],
                },
                run=self._run_create,
                inverse=self._undo_create,
                describe=lambda c: {"name": str(c.inputs["name"])},
                after=self._after_facts,
            ),
            act(
                "subject.merge",
                "Merges one subject into another; the first becomes an alias.",
                {
                    "properties": {"subject_id": item_id, "into": item_id},
                    "required": ["subject_id", "into"],
                },
                run=self._run_merge,
                inverse=self._undo_merge,
                describe=lambda c: {
                    "name": scopes.title(c.inputs["subject_id"]),
                    "into": scopes.title(c.inputs["into"]),
                },
            ),
            act(
                "subject.move_scope",
                "Moves a subject and its facts to another scope.",
                {
                    "properties": {"subject_id": item_id, "scope_id": item_id},
                    "required": ["subject_id", "scope_id"],
                },
                run=self._run_move,
                inverse=self._undo_move,
                describe=lambda c: {
                    "name": scopes.title(c.inputs["subject_id"]),
                    "area": self._area_name(c.inputs["scope_id"]),
                },
            ),
            act(
                "fact.add",
                "Adds a fact to the area, or to a subject when subject_id is given.",
                {
                    "properties": {
                        "text": {"type": "string", "minLength": 1, "maxLength": 1000},
                        "subject_id": item_id,
                        "key": {"type": "string"},
                        "value": {"type": "string"},
                    },
                    "required": ["text"],
                },
                run=self._run_fact_add,
                inverse=self._undo_fact_add,
                describe=lambda c: {"fact": str(c.inputs.get("text", ""))},
                after=self._after_facts,
                scope_of=self._fact_add_scope,
            ),
            act(
                "fact.remove",
                "Removes a fact by its id, as found with memory.search or subject.read.",
                {"properties": {"fact_id": item_id}, "required": ["fact_id"]},
                run=self._run_fact_remove,
                inverse=self._undo_fact_remove,
                describe=lambda c: {"fact": scopes.title(c.inputs["fact_id"])},
                default_level=Level.ACT_WITH_UNDO,
                scope_of=self._fact_remove_scope,
            ),
            act(
                "link.create",
                "Links two items with a declared link type, such as about.",
                {
                    "properties": {
                        "from_item": item_id,
                        "to_item": item_id,
                        "type": {"type": "string", "minLength": 1},
                        "confidence": ratio,
                        "threshold": ratio,
                    },
                    "required": ["from_item", "to_item", "type"],
                },
                run=self._run_link,
                inverse=self._undo_link,
                describe=lambda c: {
                    "title": scopes.title(c.inputs["from_item"]),
                    "other": scopes.title(c.inputs["to_item"]),
                },
            ),
            act(
                "link.remove",
                "Removes a link.",
                {"properties": {"link_id": item_id}, "required": ["link_id"]},
                run=self._run_unlink,
                inverse=self._undo_unlink,
                describe=lambda c: self._link_facts(c.inputs["link_id"]),
            ),
        ]
