"""Scopes and memory on an instance: the composition root for ``core/scopes`` and ``core/memory``.

It binds them to the instance's store, the LLM gateway and the audit log, validates what users
submit, and records episodes (SCP, MEM; scopes-and-memory design D1).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

from autodo.adapters.sqlite.store import SqliteSession
from autodo.core import reasons as rs
from autodo.core.assistant.chat import CHAT_RESPOND
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.jobs import JobFailed
from autodo.core.llm.gateway import Answered, GatewayError
from autodo.core.llm.workloads import PER_MILLE, Workload
from autodo.core.memory import summary as ms
from autodo.core.memory import update as mu
from autodo.core.memory.items import (
    MemoryRejected,
    check_text,
    sensitivity,
)
from autodo.core.scopes import names, stocks
from autodo.core.scopes.context import (
    ContextScope,
    EffectiveContext,
    Entry,
    ScopeSubject,
    Standby,
    build,
    fit_scope_subjects,
    render_scope_subjects,
    share_budget,
    tokens,
)
from autodo.core.scopes.modules import EnabledModules, ModuleRegistry
from autodo.core.scopes.workloads import SCOPE_ASSIGN
from autodo.core.todos.rules import FOLLOWS_UP
from autodo.ports.assistant import Subject
from autodo.ports.scopes import (
    ASSISTANT,
    SCOPE_ANCHOR,
    CharterVersion,
    Episode,
    Fact,
    Item,
    MemorySummary,
    Outcome,
    Proposal,
    Rule,
    Scope,
    Source,
)
from autodo.ports.store import Attribution
from autodo.ports.todos import TodoState

if TYPE_CHECKING:
    from autodo.instance import Instance

MEMORY_JOB = "memory-update"
MEMORY_CHANGE, SET_CHARTER = "memory.change", "scope.set_charter"
STALE = "its target changed since it was made"
FACT, RULE = "fact", "rule"
EPISODE_PAGE = 50
UNKNOWN_SCOPE, LOW_CONFIDENCE = "unknown scope", "low confidence"
WORKLOADS: tuple[Workload, ...] = (
    SCOPE_ASSIGN,
    mu.MEMORY_UPDATE,
    ms.MEMORY_SUMMARISE,
    CHAT_RESPOND,
)


NOT_EMPTY: dict[str, str] = {
    "one": "{name} has 1 item; move or remove it first",
    "other": "{name} has {items} items; move or remove them first",
}
"""Why a scope can't be removed, one sentence per form, so each has its own Dutch text (#157)."""


class ActionRefused(Exception):
    """A user action that may not be done. The message is user-facing; ``code`` says why, and
    ``field`` which value it is about, for a screen that holds its own sentences."""

    def __init__(self, message: str, code: str = "refused", field: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.field = field


def title_of(text: str) -> str:
    return text if len(text) <= 80 else text[:79] + "…"


@dataclass(frozen=True, slots=True)
class ProposalRow:
    proposal: Proposal
    stale: bool
    target_text: str


@dataclass(frozen=True, slots=True)
class SubjectFacts:
    subject: Subject
    facts: list[Fact]


@dataclass(frozen=True, slots=True)
class MemoryView:
    scopes: list[Scope]
    """The areas the view includes, by name (MEM-014.d)."""
    facts: list[Fact]
    """The facts anchored to the scopes themselves."""
    rules: list[Rule]
    proposals: list[ProposalRow]
    episodes: list[Episode]
    episode_total: int
    subjects: list[SubjectFacts] = dataclasses.field(default_factory=list[SubjectFacts])
    """Facts about subjects of the scopes, grouped by subject (MEM-014.e)."""


@dataclass(frozen=True, slots=True)
class Placement:
    """Where ``scope.assign`` left an item; ``waiting`` when no model could answer yet."""

    scope_id: int
    review: str | None
    waiting: bool


class ScopeService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.modules = ModuleRegistry()

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _at(self, actor: str) -> Attribution:
        return self.instance.attribution(actor)

    # ── areas (SCP-002, SCP-011, SCP-013) ───────────────────────────────────
    def scopes(self) -> list[Scope]:
        """Every area, by name."""
        with self._session() as session:
            return session.list_scopes()

    def areas(self) -> list[Scope]:
        """Every area, by name (SCP-010, API-006)."""
        return self.scopes()

    def scope(self, scope_id: int) -> Scope:
        with self._session() as session:
            found = session.get_scope(scope_id)
        if found is None:
            raise ActionRefused("there is no such area", "not_found")
        return found

    def default_area(self) -> Scope:
        """Where things go that are made with no area given (SCP-011)."""
        scopes = self.scopes()
        for s in scopes:
            if s.is_default:
                return s
        raise ActionRefused("there is no area yet")

    def _names(self) -> dict[int, str]:
        return {s.id: s.name for s in self.scopes()}

    def add_scope(self, by: str, name: str) -> Scope:
        scopes = self.scopes()
        try:
            name = names.check_name(name, scopes)
        except names.ScopeRejected as exc:
            raise ActionRefused(str(exc), exc.code, "name") from None
        at = self._at(f"user:{by}")
        with self._session() as session:
            new_id = session.add_scope(name, at)
            session.set_scope_stock(new_id, stocks.next_stock(s.stock for s in scopes))
            if not scopes:
                session.set_default_scope(new_id)
            session.add_event(at, "scope", "area.created", {"area": name}, name)
        return self.scope(new_id)

    def set_default(self, by: str, scope_id: int) -> None:
        """Make another area the default (SCP-011.d)."""
        area = self.scope(scope_id)
        if area.is_default:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_default_scope(scope_id)
            session.add_event(at, "scope", "area.default", {"area": area.name}, area.name)

    def set_stock(self, by: str, scope_id: int, stock: str) -> None:
        """Give an area another paper stock (SCP-010.b)."""
        area = self.scope(scope_id)
        try:
            stock = stocks.check_stock(stock)
        except stocks.StockRejected as exc:
            raise ActionRefused(str(exc)) from None
        if stock == area.stock:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_scope_stock(scope_id, stock)
            session.add_event(
                at, "scope", "area.paper", {"area": area.name, "paper": stock}, area.name
            )

    def rename_scope(self, by: str, scope_id: int, name: str) -> None:
        old = self.scope(scope_id)
        try:
            name = names.check_name(name, self.scopes(), except_id=scope_id)
        except names.ScopeRejected as exc:
            raise ActionRefused(str(exc), exc.code, "name") from None
        if name == old.name:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.rename_scope(scope_id, name)
            session.add_event(at, "scope", "area.renamed", {"old": old.name, "area": name}, name)

    def add_area(self, by: str, name: str, charter: str) -> Scope:
        """Add an area with its charter; a charter that is refused adds nothing (CFG-033.b)."""
        try:
            names.check_charter(charter)
        except names.ScopeRejected as exc:
            raise ActionRefused(str(exc), exc.code, "charter") from None
        made = self.add_scope(by, name)
        self.set_charter(by, made.id, charter)
        return made

    def change(self, by: str, scope_id: int, name: str, charter: str) -> None:
        """Rename an area and save its charter together: both are checked before either is
        stored (CFG-033.b)."""
        self.scope(scope_id)
        try:
            names.check_name(name, self.scopes(), except_id=scope_id)
        except names.ScopeRejected as exc:
            raise ActionRefused(str(exc), exc.code, "name") from None
        try:
            names.check_charter(charter)
        except names.ScopeRejected as exc:
            raise ActionRefused(str(exc), exc.code, "charter") from None
        self.rename_scope(by, scope_id, name)
        self.set_charter(by, scope_id, charter)

    def item_counts(self) -> dict[int, int]:
        """How many live items each area holds (CFG-033.a)."""
        with self._session() as session:
            return {s.id: session.count_items(s.id) for s in session.list_scopes()}

    def remove_scope(self, by: str, scope_id: int) -> None:
        """Remove an empty area that is not the default (SCP-002)."""
        old = self.scope(scope_id)
        if old.is_default:
            raise ActionRefused(
                f"{old.name} is the default area; make another area the default first", "default"
            )
        with self._session() as session:
            items = session.count_items(scope_id)
        if items:
            raise ActionRefused(
                NOT_EMPTY["one" if items == 1 else "other"].format(name=old.name, items=items),
                "not_empty",
            )
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.remove_scope(scope_id)
            session.add_event(at, "scope", "area.removed", {"area": old.name}, old.name)

    # ── charter (SCP-003) ───────────────────────────────────────────────────
    def charter_versions(self, scope_id: int) -> list[CharterVersion]:
        with self._session() as session:
            return session.charters(scope_id)

    def charter(self, scope_id: int) -> str:
        versions = self.charter_versions(scope_id)
        return versions[0].text if versions else ""

    def set_charter(self, by: str, scope_id: int, text: str) -> None:
        found = self.scope(scope_id)
        try:
            text = names.check_charter(text)
        except names.ScopeRejected as exc:
            raise ActionRefused(str(exc), exc.code, "charter") from None
        if text == self.charter(scope_id):
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            version = session.add_charter(scope_id, text, at)
            session.add_event(
                at,
                "charter",
                "charter.saved",
                {"area": found.name, "version": version},
                found.name,
            )

    # ── modules (SCP-014) ───────────────────────────────────────────────────
    def enabled_modules(self, scope_id: int) -> EnabledModules:
        with self._session() as session:
            return EnabledModules(tuple(session.own_modules(scope_id)))

    def set_modules(self, by: str, scope_id: int, chosen_names: list[str]) -> None:
        found = self.scope(scope_id)
        unknown = [n for n in chosen_names if n not in self.modules.modules]
        if unknown:
            raise ActionRefused(f"there is no module {unknown[0]}")
        chosen = sorted(set(chosen_names))
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_modules(scope_id, chosen)
            session.add_event(
                at,
                "scope",
                "area.modules",
                {"area": found.name, "modules": ", ".join(chosen) or None},
                found.name,
            )

    # ── effective context (SCP-015, MEM-004) ────────────────────────────────
    def context_scopes(
        self, session: SqliteSession, ids: list[int], workload: str | None = None
    ) -> list[ContextScope]:
        """The scopes of ``ids`` as context sees them: sensitive facts are never loaded.

        A rule for one workload is part of that workload's context only (MEM-002).
        """
        facts = session.facts(ids, include_sensitive=False, anchor_kind=SCOPE_ANCHOR)
        every_rule = session.rules(ids)
        rules = [r for r in every_rule if r.workload in (None, workload)]
        out: list[ContextScope] = []
        for scope_id in ids:
            found = session.get_scope(scope_id)
            if found is None:
                continue
            versions = session.charters(scope_id)
            summary = session.summary(scope_id)
            known = _known(scope_id, facts, every_rule)
            standby = (
                Standby(summary.text, frozenset(summary.item_ids))
                if summary is not None and ms.current(summary.item_ids, summary.made_at, known)
                else None
            )
            out.append(
                ContextScope(
                    scope_id,
                    found.name,
                    versions[0].text if versions else "",
                    tuple(
                        Entry(r.item_id, r.text, r.created_at)
                        for r in rules
                        if r.scope_id == scope_id
                    ),
                    tuple(
                        Entry(f.item_id, f.text, f.created_at, f.confidence_pm)
                        for f in facts
                        if f.scope_id == scope_id
                    ),
                    standby=standby,
                )
            )
        return out

    def summary(self, scope_id: int) -> tuple[MemorySummary, list[ms.Known]] | None:
        """An area's current summary and the items it was made from, or ``None`` (CFG-044)."""
        with self._session() as session:
            found = session.summary(scope_id)
            if found is None:
                return None
            facts = session.facts([scope_id], include_sensitive=False, anchor_kind=SCOPE_ANCHOR)
            known = _known(scope_id, facts, session.rules([scope_id]))
        if not ms.current(found.item_ids, found.made_at, known):
            return None
        ids = set(found.item_ids)
        return found, [k for k in known if k.item_id in ids]

    def context(
        self,
        scope_id: int,
        budget: int | None = None,
        workload: str | None = None,
        *,
        unbounded: bool = False,
    ) -> EffectiveContext:
        with self._session() as session:
            scopes = self.context_scopes(session, [scope_id], workload)
        if unbounded:
            return EffectiveContext(tuple(scopes))
        return build(scopes, SCOPE_ASSIGN.context_tokens if budget is None else budget)

    def assign_context(self, scope_id: int, budget: int) -> str:
        """A scope's context for ``scope.assign``: its effective context, then its subjects.

        When it doesn't all fit, the subjects take at most half of ``budget`` (SCP-009); never
        their facts (SBJ-004).
        """
        with self._session() as session:
            found = [
                ScopeSubject(s.name, s.kind, s.created_at, s.aliases)
                for s in session.subjects()
                if s.scope_id == scope_id
            ]
        whole = render_scope_subjects(tuple(sorted(found, key=lambda s: s.created_at)))
        full = self.context(scope_id, None, SCOPE_ASSIGN.name, unbounded=True).text
        if tokens(f"{full}\n\n{whole}" if whole else full) <= budget:
            return f"{full}\n\n{whole}" if whole else full
        block = render_scope_subjects(fit_scope_subjects(found, budget // 2))
        if not block:
            return self.context(scope_id, budget, SCOPE_ASSIGN.name).text
        rest = max(0, budget - tokens(f"\n\n{block}"))
        return f"{self.context(scope_id, rest, SCOPE_ASSIGN.name).text}\n\n{block}"

    def preview(self, scope_id: int, workload: str) -> EffectiveContext:
        declared = self.instance.llm.registry.get(workload)
        if declared is None:
            raise ActionRefused(f"there is no workload {workload}")
        return self.context(scope_id, declared.context_tokens, workload)

    # ── items (SCP-006, SCP-007) ────────────────────────────────────────────
    def title(self, item_id: object) -> str | None:
        """An item's title for a proposal's facts, ``None`` when there is no such item."""
        try:
            return self.item(int(str(item_id))).title
        except (ActionRefused, ValueError):
            return None

    def item(self, item_id: int) -> Item:
        with self._session() as session:
            found = session.get_item(item_id)
        if found is None or found.deleted_at is not None:
            raise ActionRefused("there is no such item")
        return found

    def add_item(self, actor: str, scope_id: int, kind: str, title: str, source: str) -> int:
        """Store an item header; a missing scope raises ``ScopeMissing`` (SCP-006.a)."""
        with self._session() as session:
            return session.add_item(scope_id, kind, title, source, actor, self._at(actor))

    def move_item(self, by: str, item_id: int, scope_id: int, *, back: bool = False) -> None:
        """A user moves an item; correcting the assistant is an episode (SCP-006.b, MEM-014).

        Its open todos go along (SCP-016). ``back`` undoes a move: no correction is recorded.
        """
        found = self.item(item_id)
        if found.scope_id == scope_id:
            return
        with self._session() as session:
            self.record_move(session, found, scope_id, by, back=back)

    def record_move(
        self, session: SqliteSession, found: Item, scope_id: int, by: str, *, back: bool = False
    ) -> None:
        """Put ``found`` in ``scope_id`` with its open todos, audited (SCP-006, SCP-016)."""
        names = {s.id: s.name for s in session.list_scopes()}
        if scope_id not in names:
            raise ActionRefused("there is no such area", "not_found")
        target = names[scope_id]
        old = names.get(found.scope_id, "?")
        actor = f"user:{by}"
        at = self._at(actor)
        corrected = not back and (
            found.placed_by == ASSISTANT
            or (found.kind in (FACT, RULE) and found.source != Source.USER)
        )
        session.place_item(found.id, scope_id, actor, None)
        for todo in along(session, found.id):
            session.place_item(todo, scope_id, actor, None)
        session.add_event(
            at,
            "item",
            "item.moved",
            {"title": found.title, "kind": found.kind, "old": old, "area": target},
            str(found.id),
        )
        if corrected:
            session.add_episode(
                scope_id,
                found.id,
                f"moved {found.kind} {found.id} from {old} to {target}",
                f"{by} put it in {target}, not {old}",
                Outcome.CORRECTED,
                at,
            )

    def assign(self, actor: str, kind: str, title: str, text: str, default_scope: int) -> Item:
        """Store an item in ``default_scope``, then let ``scope.assign`` place it (SCP-007)."""
        item_id = self.add_item(actor, default_scope, kind, title, actor)
        self.place(actor, item_id, text, default_scope)
        return self.item(item_id)

    def place(self, actor: str, item_id: int, text: str, default_scope: int) -> Placement:
        """Let ``scope.assign`` place a stored item; unsure or waiting, it stays (SCP-007.c)."""
        scopes = self.scopes()
        whole = SCOPE_ASSIGN.context_tokens
        needs = {s.id: tokens(self.assign_context(s.id, whole)) for s in scopes}
        shares = share_budget(needs, whole, self.default_area().id)
        data = {
            "item": text,
            "default_scope": default_scope,
            "scopes": [
                {"id": s.id, "context": self.assign_context(s.id, shares[s.id])} for s in scopes
            ],
        }
        threshold = self.instance.llm.gateway.threshold_pm()
        review: str | None = None
        target = default_scope
        placed_by = actor
        call_id: str | None = None
        waiting = False
        try:
            outcome = self.instance.llm.gateway.call(SCOPE_ASSIGN.name, data, actor)
        except GatewayError as exc:
            outcome = None
            review = exc.kind
        if isinstance(outcome, Answered):
            call_id = outcome.call_id
            chosen = outcome.output.get("scope_id")
            confidence = round(float(outcome.output.get("confidence", 0)) * PER_MILLE)
            if chosen not in {s.id for s in scopes}:
                review = UNKNOWN_SCOPE
            elif confidence < threshold:
                review = LOW_CONFIDENCE
            else:
                review, target, placed_by = None, int(chosen), ASSISTANT
        elif outcome is not None:
            review = outcome.reason
            waiting = True
        with self._session() as session:
            session.place_item(item_id, target, placed_by, review)
            if call_id is not None:
                session.set_item_call(item_id, call_id)
        return Placement(target, review, waiting)

    # ── facts and rules (MEM-002, MEM-004, MEM-008, MEM-014) ────────────────
    def add_fact(
        self,
        by: str,
        scope_id: int,
        text: str,
        sensitive: bool = False,
        source: Source = Source.USER,
    ) -> int:
        found = self.scope(scope_id)
        try:
            text = check_text(text)
        except MemoryRejected as exc:
            raise ActionRefused(str(exc)) from None
        flag = sensitivity(text, sensitive)
        actor = f"user:{by}"
        at = self._at(actor)
        with self._session() as session:
            item_id = session.add_item(scope_id, FACT, title_of(text), source.value, actor, at)
            session.add_fact(item_id, text, PER_MILLE, flag, None, at)
            if flag:
                facts = {"area": found.name}
                session.add_event(at, "memory", "fact.added_sensitive_area", facts, found.name)
            else:
                facts = {"fact": text, "area": found.name}
                session.add_event(at, "memory", "fact.added", facts, found.name)
        return item_id

    def add_rule(self, by: str, scope_id: int, text: str, workload: str | None = None) -> int:
        """A user's rule; with ``workload``, it is for that one workload only (MEM-002)."""
        found = self.scope(scope_id)
        try:
            text = check_text(text, "a rule")
        except MemoryRejected as exc:
            raise ActionRefused(str(exc)) from None
        if workload is not None and self.instance.llm.registry.get(workload) is None:
            raise ActionRefused(f"there is no workload {workload}")
        actor = f"user:{by}"
        at = self._at(actor)
        with self._session() as session:
            item_id = session.add_item(scope_id, RULE, title_of(text), Source.USER, actor, at)
            session.add_rule(item_id, text, None, at, workload)
            session.add_event(
                at,
                "memory",
                "rule.added",
                {"rule": text, "area": found.name, "workload": workload},
                found.name,
            )
        return item_id

    def _memory_item(self, item_id: int) -> tuple[Item, Fact | Rule]:
        found = self.item(item_id)
        with self._session() as session:
            detail = session.get_fact(item_id) if found.kind == FACT else session.get_rule(item_id)
        if detail is None:
            raise ActionRefused("there is no such fact or rule")
        return found, detail

    def _correction(
        self, session: SqliteSession, found: Item, what: str, by: str, at: Attribution
    ) -> None:
        if found.source != Source.USER:
            session.add_episode(
                found.scope_id,
                found.id,
                what,
                f"{by} corrected what the assistant had learned",
                Outcome.CORRECTED,
                at,
            )

    def edit_text(self, by: str, item_id: int, text: str) -> None:
        found, detail = self._memory_item(item_id)
        try:
            text = check_text(text, f"a {found.kind}")
        except MemoryRejected as exc:
            raise ActionRefused(str(exc)) from None
        if text == detail.text:
            return
        actor = f"user:{by}"
        at = self._at(actor)
        with self._session() as session:
            if isinstance(detail, Fact):
                flag = sensitivity(text, detail.sensitive)
                session.update_fact(item_id, at, text=text, sensitive=flag)
                hidden = detail.sensitive or flag
            else:
                session.update_rule(item_id, at, text=text)
                hidden = False
            if hidden:
                session.add_event(at, "memory", "fact.changed_sensitive", subject=str(item_id))
            else:
                facts = {"old": detail.text, "text": text}
                session.add_event(at, "memory", f"{found.kind}.changed", facts, str(item_id))
            self._correction(session, found, f"changed {found.kind} {item_id}", by, at)

    def delete(self, by: str, item_id: int) -> None:
        found, _detail = self._memory_item(item_id)
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.delete_item(item_id, at.at)
            session.add_event(
                at, "memory", f"{found.kind}.deleted", {"title": found.title}, str(item_id)
            )
            self._correction(session, found, f"deleted {found.kind} {item_id}", by, at)

    def restore(self, by: str, item_id: int) -> None:
        """Bring back a fact or rule a user just forgot (Forget this, then Undo; CFG-010)."""
        with self._session() as session:
            found = session.get_item(item_id)
            if found is None or found.kind not in (FACT, RULE):
                raise ActionRefused("there is no such fact or rule")
            if found.deleted_at is None:
                return
            at = self._at(f"user:{by}")
            session.restore_item(item_id)
            session.add_event(
                at, "memory", f"{found.kind}.restored", {"title": found.title}, str(item_id)
            )

    def learned_from(self, proposal_ids: list[int]) -> dict[int, int | None]:
        """The ``memory.change`` action each accepted proposal became (MEM-007)."""
        with self._session() as session:
            found = {i: session.get_proposal(i) for i in proposal_ids}
        return {i: None if p is None else p.action_id for i, p in found.items()}

    # ── the memory page (MEM-003, MEM-007, MEM-014) ─────────────────────────
    def memory(self, scope_id: int | None, page: int = 0) -> MemoryView:
        """One area's memory, or with ``None`` that of all areas, naming them (MEM-014.d)."""
        scopes = self.scopes()
        if scope_id is not None:
            self.scope(scope_id)
        ids = [s.id for s in scopes] if scope_id is None else [scope_id]
        by_id = {s.id: s for s in scopes}
        with self._session() as session:
            every = session.facts(ids, include_sensitive=True)
            subjects = {s.item_id: s for s in session.subjects(include_merged=True)}
            rules = session.rules(ids)
            proposals = session.proposals(ids, pending_only=True)
            episodes = session.episodes(ids, page * EPISODE_PAGE, EPISODE_PAGE)
            total = session.count_episodes(ids)
            versions = {i: (session.charters(i) or [None])[0] for i in ids}
        facts = [f for f in every if f.anchor_kind == SCOPE_ANCHOR]
        grouped: dict[int, list[Fact]] = {}
        for f in every:
            if f.anchor_kind != SCOPE_ANCHOR and f.anchor_id in subjects:
                grouped.setdefault(f.anchor_id, []).append(f)
        listed = [
            s
            for s in subjects.values()
            if s.merged_into is None and (s.scope_id in ids or s.item_id in grouped)
        ]
        by_subject = [
            SubjectFacts(s, grouped.get(s.item_id, []))
            for s in sorted(listed, key=lambda s: s.name.casefold())
        ]
        changed: dict[int, datetime] = {f.item_id: f.updated_at for f in every}
        changed.update({r.item_id: r.updated_at for r in rules})
        texts = {f.item_id: f.text for f in every} | {r.item_id: r.text for r in rules}
        rows = [
            ProposalRow(
                p,
                mu.stale(p, changed, self._version(versions.get(p.scope_id))),
                texts.get(p.target_item_id, "") if p.target_item_id else "",
            )
            for p in proposals
        ]
        return MemoryView([by_id[i] for i in ids], facts, rules, rows, episodes, total, by_subject)

    @staticmethod
    def _version(found: CharterVersion | None) -> int:
        return 0 if found is None else found.version

    def _proposal(self, proposal_id: int) -> ProposalRow:
        with self._session() as session:
            found = session.get_proposal(proposal_id)
        if found is None or found.status != "pending":
            raise ActionRefused("there is no such pending proposal")
        view = self.memory(found.scope_id)
        for row in view.proposals:
            if row.proposal.id == proposal_id:
                return row
        raise ActionRefused("there is no such pending proposal")

    def _proposal_action(self, proposal_id: int) -> int:
        """The ``memory.change`` action of a pending proposal (design D10)."""
        p = self._proposal(proposal_id).proposal
        if p.action_id is not None:
            return p.action_id
        done = self.instance.assistant.request(
            MEMORY_CHANGE,
            p.scope_id,
            {"proposal_id": p.id},
            p.reason or rs.reason("memory.noticed", self.instance.language()),
            call_ids=(p.call_id,),
        )
        if done.action_id is None:
            raise ActionRefused("memory.change is off in this area")
        with self._session() as session:
            session.set_proposal_action(p.id, done.action_id)
        return done.action_id

    def reject(self, by: str, proposal_id: int) -> None:
        self.instance.assistant.reject(by, self._proposal_action(proposal_id))

    def accept(self, by: str, proposal_id: int) -> None:
        self.instance.assistant.approve(by, self._proposal_action(proposal_id))

    # ── the memory.change and scope.set_charter tools (MEM-007) ─────────────
    def _apply_proposal(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        p = session.get_proposal(int(call.inputs["proposal_id"]))
        if p is None or p.status != "pending":
            raise ActionRefused("there is no such pending proposal")
        actor, at = call.actor, call.at
        source = Source.MEMORY_UPDATE.value
        target = p.target_item_id
        before: dict[str, Any] = {}
        if p.op in (mu.ADD_FACT, mu.ADD_RULE):
            kind = FACT if p.op == mu.ADD_FACT else RULE
            target = session.add_item(p.scope_id, kind, title_of(p.text), source, actor, at)
            if kind == FACT:
                flag = sensitivity(p.text, False)
                session.add_fact(target, p.text, p.confidence_pm, flag, p.id, at)
            else:
                session.add_rule(target, p.text, p.id, at)
        elif p.op == mu.CHANGE_FACT and target is not None:
            old = session.get_fact(target)
            item = session.get_item(target)
            if old is not None and item is not None:
                before = {
                    "text": old.text,
                    "sensitive": old.sensitive,
                    "source": item.source,
                    "confidence_pm": old.confidence_pm,
                    "proposal_id": old.proposal_id,
                }
            session.update_fact(
                target,
                at,
                text=p.text,
                sensitive=sensitivity(p.text, False) or None,
                source=source,
                confidence_pm=p.confidence_pm,
                proposal_id=p.id,
            )
        elif p.op == mu.CHANGE_RULE and target is not None:
            old_rule = session.get_rule(target)
            item = session.get_item(target)
            if old_rule is not None and item is not None:
                before = {
                    "text": old_rule.text,
                    "source": item.source,
                    "proposal_id": old_rule.proposal_id,
                }
            session.update_rule(target, at, text=p.text, source=source, proposal_id=p.id)
        elif p.op in (mu.REMOVE_FACT, mu.REMOVE_RULE) and target is not None:
            session.delete_item(target, at.at)
        elif p.op == mu.CHANGE_CHARTER:
            versions = session.charters(p.scope_id)
            before = {"text": versions[0].text if versions else ""}
            session.add_charter(p.scope_id, p.text, at)
        session.decide_proposal(p.id, "accepted", at)
        session.add_event(
            at, "proposal", "proposal.accepted", {"op": p.op, "text": p.text}, str(p.id)
        )
        return {"item_id": target, "op": p.op, "proposal_id": p.id, "before": before}

    @staticmethod
    def _undo_proposal(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        op, target = result["op"], result.get("item_id")
        before: dict[str, Any] = dict(result.get("before") or {})
        at = call.at
        if op in (mu.ADD_FACT, mu.ADD_RULE) and target is not None:
            session.delete_item(int(target), at.at)
        elif op == mu.CHANGE_FACT and target is not None and before:
            session.update_fact(
                int(target),
                at,
                text=str(before["text"]),
                sensitive=bool(before["sensitive"]),
                source=str(before["source"]),
                confidence_pm=int(before["confidence_pm"]),
                proposal_id=before.get("proposal_id"),
            )
        elif op == mu.CHANGE_RULE and target is not None and before:
            session.update_rule(
                int(target),
                at,
                text=str(before["text"]),
                source=str(before["source"]),
                proposal_id=before.get("proposal_id"),
            )
        elif op in (mu.REMOVE_FACT, mu.REMOVE_RULE) and target is not None:
            session.restore_item(int(target))
        elif op == mu.CHANGE_CHARTER:
            proposal = session.get_proposal(int(result["proposal_id"]))
            if proposal is not None:
                session.add_charter(proposal.scope_id, str(before.get("text", "")), at)

    def _proposal_stale(self, call: Call) -> str | None:
        try:
            row = self._proposal(int(call.inputs["proposal_id"]))
        except ActionRefused as exc:
            return str(exc)
        return STALE if row.stale else None

    @staticmethod
    def _proposal_rejected(call: Call) -> None:
        session: SqliteSession = call.session
        session.decide_proposal(int(call.inputs["proposal_id"]), "rejected", call.at)

    @staticmethod
    def _proposal_dismissed(call: Call) -> None:
        session: SqliteSession = call.session
        session.decide_proposal(int(call.inputs["proposal_id"]), "dismissed", call.at)

    @staticmethod
    def _proposal_reopened(call: Call) -> None:
        session: SqliteSession = call.session
        session.reopen_proposal(int(call.inputs["proposal_id"]))

    def _describe_proposal(self, call: Call) -> dict[str, str]:
        proposal_id = int(call.inputs["proposal_id"])
        with self._session() as session:
            p = session.get_proposal(proposal_id)
            old = "" if p is None else self._now(session, p)
            area = None if p is None else session.get_scope(p.scope_id)
        if p is None:
            return {}
        removed = p.op in (mu.REMOVE_FACT, mu.REMOVE_RULE)
        facts = (
            {"case": p.op, "text": old} if removed else {"case": p.op, "text": p.text, "old": old}
        )
        if p.op in mu.RULE_OPS and area is not None:
            facts["area"] = area.name
        return facts

    @staticmethod
    def _now(session: SqliteSession, p: Proposal) -> str:
        """What the fact or rule a proposal changes says now; never a sensitive one (MEM-004)."""
        if p.target_item_id is None:
            return ""
        if p.op in mu.FACT_OPS:
            fact = session.get_fact(p.target_item_id)
            return "" if fact is None or fact.sensitive else fact.text
        rule = session.get_rule(p.target_item_id)
        return "" if rule is None else rule.text

    @staticmethod
    def _run_set_charter(call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        found = session.get_scope(call.scope_id)
        if found is None:
            raise ActionRefused("there is no such area")
        try:
            text = names.check_charter(str(call.inputs["text"]))
        except names.ScopeRejected as exc:
            raise ActionRefused(str(exc)) from None
        versions = session.charters(call.scope_id)
        before = versions[0].text if versions else ""
        version = session.add_charter(call.scope_id, text, call.at)
        session.add_event(
            call.at,
            "charter",
            "charter.saved",
            {"area": found.name, "version": version},
            found.name,
        )
        return {"version": version, "before": before}

    @staticmethod
    def _undo_set_charter(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        session.add_charter(call.scope_id, str(result.get("before", "")), call.at)

    def core_tools(self) -> list[Tool]:
        return [
            Tool(
                MEMORY_CHANGE,
                "Applies a memory.update proposal: adds, changes or removes a fact, rule or "
                "charter.",
                {
                    "type": "object",
                    "properties": {"proposal_id": {"type": "integer", "minimum": 1}},
                    "required": ["proposal_id"],
                    "additionalProperties": False,
                },
                Kind.ACT,
                self._apply_proposal,
                effect=Effect.INTERNAL,
                default_level=Level.SUGGEST,
                inverse=self._undo_proposal,
                still_applies=self._proposal_stale,
                rejected=self._proposal_rejected,
                dismissed=self._proposal_dismissed,
                reopened=self._proposal_reopened,
                describe=self._describe_proposal,
            ),
            Tool(
                SET_CHARTER,
                "Saves a new version of the scope's charter.",
                {
                    "type": "object",
                    "properties": {"text": {"type": "string", "minLength": 1}},
                    "required": ["text"],
                    "additionalProperties": False,
                },
                Kind.ACT,
                self._run_set_charter,
                effect=Effect.INTERNAL,
                default_level=Level.SUGGEST,
                inverse=self._undo_set_charter,
                describe=lambda c: {"charter": title_of(str(c.inputs["text"]))},
            ),
        ]

    # ── memory.update (MEM-005) ─────────────────────────────────────────────
    def run_memory_update(self, actor: str = f"job:{MEMORY_JOB}") -> str:
        """One ``memory.update`` call per scope with new episodes; proposals wait (MEM-005)."""
        made = waited = dropped = called = 0
        failures: list[str] = []
        for found in self.scopes():
            with self._session() as session:
                last = session.last_memory_run(found.id)
                new = mu.to_learn_from(session.episodes_after(found.id, last))
            if not new:
                continue
            called += 1
            outcome_text = self._update_scope(found, new, actor)
            if outcome_text is None:
                waited += 1
            elif outcome_text.startswith("!"):
                failures.append(f"{found.name}: {outcome_text[1:]}")
            else:
                m, d = (int(x) for x in outcome_text.split("/"))
                made += m
                dropped += d
        summed, sum_waited, sum_failed = self._summarise_all(actor)
        if not called and not summed and not sum_waited and not sum_failed:
            return "nothing to do: no scope has new episodes"
        if sum_failed:
            failures.extend(sum_failed)
        if not called:
            parts = [f"{summed} summar{'y' if summed == 1 else 'ies'} made"]
            if sum_waited:
                parts.append(f"{sum_waited} summary waiting, retried at the next run")
            if sum_failed:
                parts.append("failed: " + "; ".join(sum_failed))
            return ", ".join(parts)
        if failures and not made and not waited:
            raise JobFailed("; ".join(failures))
        plural = "" if called == 1 else "s"
        parts = [f"{made} proposal{'s' if made != 1 else ''} from {called} scope{plural}"]
        if dropped:
            parts.append(f"{dropped} invalid proposal{'s' if dropped != 1 else ''} dropped")
        if waited:
            parts.append(f"{waited} waiting, retried at the next run")
        if summed:
            parts.append(f"{summed} summar{'y' if summed == 1 else 'ies'} made")
        if sum_waited:
            parts.append(f"{sum_waited} summary waiting, retried at the next run")
        if failures:
            parts.append("failed: " + "; ".join(failures))
        return ", ".join(parts)

    def _summarise_all(self, actor: str) -> tuple[int, int, list[str]]:
        """Make or drop each area's summary (MEM-015): made, waiting, failures."""
        made = waited = 0
        failures: list[str] = []
        for found in self.scopes():
            outcome = self._summarise(found, actor)
            if outcome == "made":
                made += 1
            elif outcome == "waiting":
                waited += 1
            elif outcome.startswith("!"):
                failures.append(f"{found.name}: {outcome[1:]}")
        return made, waited, failures

    def _summarise(self, found: Scope, actor: str) -> str:
        with self._session() as session:
            facts = session.facts([found.id], include_sensitive=False, anchor_kind=SCOPE_ANCHOR)
            known = _known(found.id, facts, session.rules([found.id]))
            had = session.summary(found.id)
            versions = session.charters(found.id)
            if not ms.needed(known):
                if had is not None:
                    session.drop_summary(found.id)
                return "none"
        if (
            had is not None
            and ms.same_items(had.item_ids, known)
            and ms.current(had.item_ids, had.made_at, known)
        ):
            return "kept"
        data = {
            "charter": versions[0].text if versions else "",
            "facts": [k.text for k in known if not k.is_rule],
            "rules": [k.text for k in known if k.is_rule],
        }
        try:
            outcome = self.instance.llm.gateway.call(ms.MEMORY_SUMMARISE.name, data, actor)
        except GatewayError as exc:
            return f"!{exc}"
        if not isinstance(outcome, Answered):
            return "waiting"
        text = ms.cut(str(outcome.output.get("summary", "")))
        if not text:
            return "!the summary was empty"
        with self._session() as session:
            session.set_summary(
                MemorySummary(
                    found.id,
                    text,
                    tuple(k.item_id for k in known),
                    self.instance.clock(),
                    outcome.call_id,
                )
            )
        return "made"

    def _update_scope(self, found: Scope, new: list[Episode], actor: str) -> str | None:
        context = self.context(found.id, mu.MEMORY_UPDATE.context_tokens // 2)
        with self._session() as session:
            facts = session.facts([found.id], include_sensitive=False)
            rules = session.rules([found.id])
            versions = session.charters(found.id)
        episodes, older = mu.episode_input(new)
        about = {e.id: e.item_id for e in new}
        data: dict[str, Any] = {
            "context": context.text,
            "charter": versions[0].text if versions else "",
            "facts": [
                {"id": f.item_id, "text": f.text, "confidence": f.confidence_pm / PER_MILLE}
                for f in facts
            ],
            "rules": [{"id": r.item_id, "text": r.text} for r in rules],
            "episodes": episodes,
            "older_episodes": older,
        }
        try:
            outcome = self.instance.llm.gateway.call(mu.MEMORY_UPDATE.name, data, actor)
        except GatewayError as exc:
            return f"!{exc}"
        if not isinstance(outcome, Answered):
            return None
        language = self.instance.language()
        if outcome.wrong_language or mu.begun_in_other_language(outcome.output, language):
            return None
        proposals, dropped = mu.parse_proposals(
            outcome.output,
            {f.item_id for f in facts},
            {r.item_id for r in rules},
            {e["id"]: about[e["id"]] for e in episodes},
            found.name,
            {e.id for e in new if mu.is_area_answer(e)},
            self.instance.llm.gateway.threshold_pm(),
        )
        at = self._at(actor)
        made: list[tuple[int, str]] = []
        with self._session() as session:
            for p in proposals:
                pid = session.add_proposal(
                    found.id,
                    p.op,
                    p.target_id,
                    p.text,
                    p.reason,
                    p.episode_ids,
                    p.confidence_pm,
                    outcome.call_id,
                    versions[0].version if versions else 0,
                    at,
                )
                made.append((pid, p.reason))
            session.set_memory_run(found.id, new[-1].id)
        for (pid, reason), p in zip(made, proposals, strict=True):
            items = {i for e in p.episode_ids if (i := about[e]) is not None}
            done = self.instance.assistant.request(
                MEMORY_CHANGE,
                found.id,
                {"proposal_id": pid},
                reason or rs.reason("memory.noticed", self.instance.language()),
                call_ids=(outcome.call_id,),
                context_items=tuple(items) if len(items) == 1 else (),
            )
            with self._session() as session:
                if done.action_id is not None:
                    session.set_proposal_action(pid, done.action_id)
                else:
                    session.decide_proposal(pid, "rejected", self._at(ASSISTANT))
        return f"{len(proposals)}/{dropped}"


def _known(scope_id: int, facts: list[Fact], rules: list[Rule]) -> list[ms.Known]:
    """What a summary of ``scope_id`` is made from: its facts, and its rules for every workload."""
    return [
        *(
            ms.Known(f.item_id, f.text, False, f.updated_at)
            for f in facts
            if f.scope_id == scope_id and not f.sensitive and f.anchor_kind == SCOPE_ANCHOR
        ),
        *(
            ms.Known(r.item_id, r.text, True, r.updated_at)
            for r in rules
            if r.scope_id == scope_id and r.workload is None
        ),
    ]


def along(session: SqliteSession, item_id: int) -> list[int]:
    """The open todos that follow up only ``item_id``: they move with it (SCP-016)."""
    found: list[int] = []
    for link in session.links_of(item_id):
        if link.type != FOLLOWS_UP or link.to_item != item_id:
            continue
        todo = session.get_todo(link.from_item)
        if todo is None or todo.state != TodoState.OPEN:
            continue
        others = [
            x
            for x in session.links_of(todo.item_id)
            if x.type == FOLLOWS_UP and x.from_item == todo.item_id and x.to_item != item_id
        ]
        if not others:
            found.append(todo.item_id)
    return found
