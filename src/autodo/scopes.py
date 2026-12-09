"""Scopes and memory on an instance: the composition root for ``core/scopes`` and ``core/memory``.

It binds them to the instance's store, the LLM gateway and the audit log, validates what users
submit, and records episodes (SCP, MEM, RED-006; scopes-and-memory design D1).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

from autodo.adapters.sqlite.store import SqliteSession
from autodo.core.assistant.chat import CHAT_RESPOND
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.jobs import JobFailed
from autodo.core.llm.router import Answered, GatewayError
from autodo.core.llm.workloads import PER_MILLE, Profile, Workload
from autodo.core.memory import update as mu
from autodo.core.memory.items import (
    CONTAINS_IDENTIFIER,
    MemoryRejected,
    check_text,
    has_identifier,
    sensitivity,
)
from autodo.core.scopes import stocks, tree
from autodo.core.scopes.context import (
    ContextScope,
    EffectiveContext,
    Entry,
    ScopeSubject,
    build,
    fit_scope_subjects,
    render_scope_subjects,
    tokens,
)
from autodo.core.scopes.modules import EnabledModules, ModuleRegistry, effective_modules
from autodo.core.scopes.workloads import INTERVIEW, SCOPE_ASSIGN, SCOPE_DRAFT_CHARTER
from autodo.ports.assistant import Subject
from autodo.ports.scopes import (
    ASSISTANT,
    SCOPE_ANCHOR,
    CharterVersion,
    Episode,
    Fact,
    Item,
    Outcome,
    Proposal,
    Rule,
    Scope,
    Source,
)
from autodo.ports.store import Attribution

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
    SCOPE_DRAFT_CHARTER,
    mu.MEMORY_UPDATE,
    CHAT_RESPOND,
)


NOT_EMPTY: dict[tuple[str, str], str] = {
    ("one", "one"): "{name} has 1 area inside it and 1 item; move or remove them first",
    ("one", "other"): "{name} has 1 area inside it and {items} items; move or remove them first",
    ("other", "one"): "{name} has {children} areas inside it and 1 item; move or remove them first",
    ("other", "other"): (
        "{name} has {children} areas inside it and {items} items; move or remove them first"
    ),
}
"""Why a scope can't be removed, one sentence per form, so each has its own Dutch text (#157)."""


class ActionRefused(Exception):
    """A user action that may not be done. The message is user-facing."""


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
    """The scopes the view includes, in tree order (MEM-006.d)."""
    facts: list[Fact]
    """The facts anchored to the scopes themselves."""
    rules: list[Rule]
    proposals: list[ProposalRow]
    episodes: list[Episode]
    episode_total: int
    subjects: list[SubjectFacts] = dataclasses.field(default_factory=list[SubjectFacts])
    """Facts about subjects of the scopes, grouped by subject (MEM-006.e)."""


@dataclass(frozen=True, slots=True)
class Placement:
    """Where ``scope.assign`` left an item; ``waiting`` when no model could answer yet."""

    scope_id: int
    review: str | None
    waiting: bool


@dataclass(frozen=True, slots=True)
class Draft:
    charter: str | None
    waiting: str | None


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

    # ── the tree (SCP-001, SCP-002) ─────────────────────────────────────────
    def scopes(self) -> list[Scope]:
        with self._session() as session:
            return session.list_scopes()

    def tree(self) -> list[tuple[Scope, int]]:
        return tree.tree_order(self.scopes())

    def scope(self, scope_id: int) -> Scope:
        with self._session() as session:
            found = session.get_scope(scope_id)
        if found is None:
            raise ActionRefused("there is no such area")
        return found

    def _names(self) -> dict[int, str]:
        return {s.id: s.name for s in self.scopes()}

    def path(self, scope_id: int) -> list[int]:
        return tree.path(scope_id, tree.parents(self.scopes()))

    def add_scope(self, by: str, name: str, parent_id: int | None) -> Scope:
        scopes = self.scopes()
        try:
            name = tree.check_name(name, scopes)
        except tree.ScopeRejected as exc:
            raise ActionRefused(str(exc)) from None
        parent = None if parent_id is None else self.scope(parent_id)
        at = self._at(f"user:{by}")
        with self._session() as session:
            new_id = session.add_scope(name, parent_id, at)
            if parent_id is None:
                session.set_scope_stock(new_id, stocks.next_stock(s.stock for s in scopes))
            where = f" under {parent.name}" if parent else ""
            session.add_event(at, "scope", f"{by} created the scope {name}{where}", name)
        return self.scope(new_id)

    def areas(self) -> list[Scope]:
        """The top-level scopes in the order of the tree (SCP-010, API-006)."""
        return [s for s, depth in self.tree() if depth == 0]

    def set_stock(self, by: str, scope_id: int, stock: str) -> None:
        """Give an area another paper stock (SCP-010.b)."""
        area = self.scope(scope_id)
        if area.parent_id is not None:
            raise ActionRefused("only an area at the top has its own paper")
        try:
            stock = stocks.check_stock(stock)
        except stocks.StockRejected as exc:
            raise ActionRefused(str(exc)) from None
        if stock == area.stock:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_scope_stock(scope_id, stock)
            session.add_event(at, "scope", f"{by} gave {area.name} the {stock} paper", area.name)

    def rename_scope(self, by: str, scope_id: int, name: str) -> None:
        old = self.scope(scope_id)
        try:
            name = tree.check_name(name, self.scopes(), except_id=scope_id)
        except tree.ScopeRejected as exc:
            raise ActionRefused(str(exc)) from None
        if name == old.name:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.rename_scope(scope_id, name)
            session.add_event(at, "scope", f"{by} renamed the scope {old.name} to {name}", name)

    def move_scope(self, by: str, scope_id: int, parent_id: int | None) -> None:
        old = self.scope(scope_id)
        scopes = self.scopes()
        try:
            tree.check_move(scope_id, parent_id, tree.parents(scopes))
        except tree.ScopeRejected as exc:
            raise ActionRefused(str(exc)) from None
        if parent_id == old.parent_id:
            return
        names = {s.id: s.name for s in scopes}
        where = "to the top level" if parent_id is None else f"under {names[parent_id]}"
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.move_scope(scope_id, parent_id)
            if parent_id is None and old.stock is None:
                used = (s.stock for s in scopes if s.parent_id is None)
                session.set_scope_stock(scope_id, stocks.next_stock(used))
            session.add_event(at, "scope", f"{by} moved the scope {old.name} {where}", old.name)

    def remove_scope(self, by: str, scope_id: int) -> None:
        old = self.scope(scope_id)
        children = sum(1 for s in self.scopes() if s.parent_id == scope_id)
        with self._session() as session:
            items = session.count_items(scope_id)
        if children or items:
            form = ("one" if children == 1 else "other", "one" if items == 1 else "other")
            raise ActionRefused(
                NOT_EMPTY[form].format(name=old.name, children=children, items=items)
            )
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.remove_scope(scope_id)
            session.add_event(at, "scope", f"{by} removed the scope {old.name}", old.name)

    # ── charter (SCP-003, SCP-008) ──────────────────────────────────────────
    def charter_versions(self, scope_id: int) -> list[CharterVersion]:
        with self._session() as session:
            return session.charters(scope_id)

    def charter(self, scope_id: int) -> str:
        versions = self.charter_versions(scope_id)
        return versions[0].text if versions else ""

    def set_charter(self, by: str, scope_id: int, text: str, onboarding: bool = False) -> None:
        found = self.scope(scope_id)
        try:
            text = tree.check_charter(text)
        except tree.ScopeRejected as exc:
            raise ActionRefused(str(exc)) from None
        if text == self.charter(scope_id):
            return
        at = self._at(f"user:{by}")
        how = " from the onboarding interview" if onboarding else ""
        with self._session() as session:
            version = session.add_charter(scope_id, text, at)
            session.add_event(
                at,
                "charter",
                f"{by} saved version {version} of the charter of {found.name}{how}",
                found.name,
            )

    def draft_charter(self, by: str, scope_id: int, answers: Mapping[str, str]) -> Draft:
        """Ask ``scope.draft_charter`` for a draft; nothing is stored (SCP-008, design D7)."""
        found = self.scope(scope_id)
        parent = "" if found.parent_id is None else self.context(found.parent_id).text
        data = {
            "scope_name": found.name,
            "parent_context": parent,
            "answers": {key: answers.get(key, "").strip() for key, _ in INTERVIEW},
        }
        try:
            outcome = self.instance.llm.gateway.call(
                SCOPE_DRAFT_CHARTER.name, data, f"user:{by}", scope=scope_id
            )
        except GatewayError as exc:
            return Draft(None, str(exc))
        if isinstance(outcome, Answered):
            return Draft(str(outcome.output.get("charter", "")).strip(), None)
        return Draft(None, outcome.reason)

    # ── modules (SCP-004) ───────────────────────────────────────────────────
    def enabled_modules(self, scope_id: int) -> EnabledModules:
        scopes = self.scopes()
        own = {s.id: s.own_modules for s in scopes}
        with self._session() as session:
            return effective_modules(
                tree.path(scope_id, tree.parents(scopes)), own, session.own_modules
            )

    def set_modules(self, by: str, scope_id: int, inherit: bool, names: list[str]) -> None:
        found = self.scope(scope_id)
        unknown = [n for n in names if n not in self.modules.modules]
        if unknown:
            raise ActionRefused(f"there is no module {unknown[0]}")
        chosen = None if inherit else sorted(set(names))
        at = self._at(f"user:{by}")
        what = (
            "inherit its modules"
            if chosen is None
            else "enable " + (", ".join(chosen) or "no modules")
        )
        with self._session() as session:
            session.set_modules(scope_id, chosen)
            session.add_event(at, "scope", f"{by} set {found.name} to {what}", found.name)

    # ── redaction (RED-006) ─────────────────────────────────────────────────
    def own_redactions(self, scope_id: int) -> dict[str, str]:
        with self._session() as session:
            return {w: p for (s, w), p in session.redactions().items() if s == scope_id}

    def redaction_overrides(self) -> dict[str, list[tuple[str, str]]]:
        """Per workload, the scopes that set a profile and the profile (for the workloads page)."""
        names = self._names()
        with self._session() as session:
            rows = session.redactions()
        found: dict[str, list[tuple[str, str]]] = {}
        for (scope_id, workload), profile in sorted(rows.items()):
            found.setdefault(workload, []).append((names.get(scope_id, "?"), profile))
        return found

    def scope_profile(self, workload: str, scope_id: int) -> Profile | None:
        """The profile of the nearest scope up the tree that sets one (RED-006)."""
        with self._session() as session:
            rows = session.redactions()
            parent_of = tree.parents(session.list_scopes())
        for current in reversed(tree.path(scope_id, parent_of)):
            profile = rows.get((current, workload))
            if profile is not None:
                return Profile(profile)
        return None

    def set_redaction(self, by: str, scope_id: int, workload: str, profile: str) -> None:
        found = self.scope(scope_id)
        declared = self.instance.llm.registry.get(workload)
        if declared is None:
            raise ActionRefused(f"there is no workload {workload}")
        if declared.locked:
            raise ActionRefused(f"the policy of {workload} is fixed")
        chosen: Profile | None = None
        if profile:
            try:
                chosen = Profile(profile)
            except ValueError:
                raise ActionRefused(f"there is no redaction profile {profile}") from None
        old = self.own_redactions(scope_id).get(workload)
        if (chosen.value if chosen else None) == old:
            return
        at = self._at(f"user:{by}")
        new = chosen.value if chosen else "the inherited profile"
        with self._session() as session:
            session.set_redaction(scope_id, workload, chosen.value if chosen else None, at)
            session.add_event(
                at,
                "redaction",
                f"{by} set the redaction profile of {workload} in {found.name} from "
                f"{old or 'the inherited profile'} to {new}",
                found.name,
            )

    # ── effective context (SCP-005, MEM-004) ────────────────────────────────
    def context_scopes(
        self, session: SqliteSession, ids: list[int], workload: str | None = None
    ) -> list[ContextScope]:
        """The scopes of ``ids`` as context sees them: sensitive facts are never loaded.

        A rule for one workload is part of that workload's context only (MEM-002).
        """
        facts = session.facts(ids, include_sensitive=False, anchor_kind=SCOPE_ANCHOR)
        rules = [r for r in session.rules(ids) if r.workload in (None, workload)]
        out: list[ContextScope] = []
        for scope_id in ids:
            found = session.get_scope(scope_id)
            if found is None:
                continue
            versions = session.charters(scope_id)
            out.append(
                ContextScope(
                    scope_id,
                    found.name,
                    versions[0].text if versions else "",
                    tuple(
                        Entry(r.item_id, r.text, r.pinned, r.created_at)
                        for r in rules
                        if r.scope_id == scope_id
                    ),
                    tuple(
                        Entry(f.item_id, f.text, f.pinned, f.created_at, f.confidence_pm)
                        for f in facts
                        if f.scope_id == scope_id
                    ),
                )
            )
        return out

    def context(
        self, scope_id: int, budget: int | None = None, workload: str | None = None
    ) -> EffectiveContext:
        ids = self.path(scope_id)
        with self._session() as session:
            scopes = self.context_scopes(session, ids, workload)
        return build(scopes, SCOPE_ASSIGN.context_tokens if budget is None else budget)

    def assign_context(self, scope_id: int, budget: int) -> str:
        """A scope's context for ``scope.assign``: its effective context, then its subjects.

        The subjects take at most half of ``budget`` (SCP-009); never their facts (SBJ-004).
        """
        with self._session() as session:
            found = [
                ScopeSubject(s.name, s.kind, s.created_at, s.aliases)
                for s in session.subjects()
                if s.scope_id == scope_id
            ]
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

    def move_item(self, by: str, item_id: int, scope_id: int) -> None:
        """A user moves an item; correcting the assistant is an episode (SCP-006.b, MEM-006)."""
        found = self.item(item_id)
        target = self.scope(scope_id)
        if found.scope_id == scope_id:
            return
        names = self._names()
        old = names.get(found.scope_id, "?")
        actor = f"user:{by}"
        at = self._at(actor)
        corrected = found.placed_by == ASSISTANT or (
            found.kind in (FACT, RULE) and found.source != Source.USER
        )
        with self._session() as session:
            session.place_item(item_id, scope_id, actor, None)
            session.add_event(
                at,
                "item",
                f"{by} moved {found.kind} {item_id} from {old} to {target.name}",
                target.name,
            )
            if corrected:
                session.add_episode(
                    scope_id,
                    item_id,
                    f"moved {found.kind} {item_id} from {old} to {target.name}",
                    f"{by} put it in {target.name}, not {old}",
                    Outcome.CORRECTED,
                    at,
                )
            if found.placed_by == ASSISTANT and found.call_id:
                # The user's correction is feedback and a personal eval case (MSC-006, MSC-007).
                session.set_feedback(found.call_id, by, "disagree", at.at)
                self.instance.llm.keep_case(session, found.call_id, {"scope_id": scope_id}, at.at)

    def assign(self, actor: str, kind: str, title: str, text: str, default_scope: int) -> Item:
        """Store an item in ``default_scope``, then let ``scope.assign`` place it (SCP-007)."""
        item_id = self.add_item(actor, default_scope, kind, title, actor)
        self.place(actor, item_id, text, default_scope)
        return self.item(item_id)

    def place(self, actor: str, item_id: int, text: str, default_scope: int) -> Placement:
        """Let ``scope.assign`` place a stored item; unsure or waiting, it stays (SCP-007.c)."""
        scopes = self.scopes()
        budget = max(1, SCOPE_ASSIGN.context_tokens // max(1, len(scopes)))
        data = {
            "item": text,
            "default_scope": default_scope,
            "scopes": [{"id": s.id, "context": self.assign_context(s.id, budget)} for s in scopes],
        }
        threshold = self.instance.llm.gateway.policy(SCOPE_ASSIGN).threshold_pm
        review: str | None = None
        target = default_scope
        placed_by = actor
        call_id: str | None = None
        waiting = False
        try:
            outcome = self.instance.llm.gateway.call(
                SCOPE_ASSIGN.name, data, actor, scope=default_scope
            )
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
                session.keep_input(call_id, SCOPE_ASSIGN.name, data, self.instance.clock())
        return Placement(target, review, waiting)

    # ── facts and rules (MEM-001, MEM-002, MEM-004, MEM-006) ────────────────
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
            shown = "a sensitive fact" if flag else f"the fact “{text}”"
            session.add_event(at, "memory", f"{by} added {shown} to {found.name}", found.name)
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
        what = f"the rule “{text}”" + (f" for {workload}" if workload else "")
        with self._session() as session:
            item_id = session.add_item(scope_id, RULE, title_of(text), Source.USER, actor, at)
            session.add_rule(item_id, text, None, at, workload)
            session.add_event(at, "memory", f"{by} added {what} to {found.name}", found.name)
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
            summary = (
                f"{by} changed a sensitive fact"
                if hidden
                else f"{by} changed the {found.kind} “{detail.text}” to “{text}”"
            )
            session.add_event(at, "memory", summary, str(item_id))
            self._correction(session, found, f"changed {found.kind} {item_id}", by, at)

    def set_pinned(self, by: str, item_id: int, pinned: bool) -> None:
        found, detail = self._memory_item(item_id)
        if detail.pinned == pinned:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            if isinstance(detail, Fact):
                session.update_fact(item_id, at, pinned=pinned)
            else:
                session.update_rule(item_id, at, pinned=pinned)
            how = "pinned" if pinned else "unpinned"
            session.add_event(at, "memory", f"{by} {how} {found.kind} {item_id}", str(item_id))

    def set_sensitive(self, by: str, item_id: int, sensitive: bool) -> None:
        found, detail = self._memory_item(item_id)
        if not isinstance(detail, Fact):
            raise ActionRefused("only facts can be sensitive")
        if detail.sensitive == sensitive:
            return
        if not sensitive and has_identifier(detail.text):
            raise ActionRefused(CONTAINS_IDENTIFIER)
        key = self.instance.assistant.keys.get(detail.fact_key or "")
        if not sensitive and key is not None and key.always_sensitive:
            raise ActionRefused("this fact holds an identifier, so it stays sensitive")
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.update_fact(item_id, at, sensitive=sensitive)
            how = "marked" if sensitive else "unmarked"
            session.add_event(at, "memory", f"{by} {how} fact {item_id} as sensitive", str(item_id))
            self._correction(session, found, f"{how} fact {item_id} as sensitive", by, at)

    def delete(self, by: str, item_id: int) -> None:
        found, _detail = self._memory_item(item_id)
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.delete_item(item_id, at.at)
            session.add_event(at, "memory", f"{by} deleted {found.kind} {item_id}", str(item_id))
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
            session.add_event(at, "memory", f"{by} restored {found.kind} {item_id}", str(item_id))

    def learned_from(self, proposal_ids: list[int]) -> dict[int, int | None]:
        """The ``memory.change`` action each accepted proposal became (MEM-007)."""
        with self._session() as session:
            found = {i: session.get_proposal(i) for i in proposal_ids}
        return {i: None if p is None else p.action_id for i, p in found.items()}

    def subtree(self, scope_id: int) -> list[int]:
        """A scope and its descendants."""
        self.scope(scope_id)
        return tree.descendants(scope_id, tree.parents(self.scopes()))

    # ── the memory page (MEM-003, MEM-006, MEM-007) ─────────────────────────
    def memory(self, scope_id: int, descendants: bool = False, page: int = 0) -> MemoryView:
        self.scope(scope_id)
        scopes = self.scopes()
        parent_of = tree.parents(scopes)
        ids = tree.descendants(scope_id, parent_of) if descendants else [scope_id]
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
        by_subject = [
            SubjectFacts(subjects[i], grouped[i])
            for i in sorted(grouped, key=lambda i: subjects[i].name.casefold())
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
            p.reason or "memory.update proposed it",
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

    # ── the memory.change and scope.set_charter tools (MEM-007, CHT-005) ────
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
        who = "the assistant" if actor == ASSISTANT else actor.removeprefix("user:")
        session.add_event(at, "proposal", f"{who} accepted proposal {p.id}", str(p.id))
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

    def _describe_proposal(self, call: Call) -> str:
        proposal_id = int(call.inputs["proposal_id"])
        with self._session() as session:
            p = session.get_proposal(proposal_id)
        if p is None:
            return f"proposal {proposal_id}"
        return f"proposal {proposal_id}: {p.op} {p.text}".strip()

    @staticmethod
    def _run_set_charter(call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        found = session.get_scope(call.scope_id)
        if found is None:
            raise ActionRefused("there is no such area")
        try:
            text = tree.check_charter(str(call.inputs["text"]))
        except tree.ScopeRejected as exc:
            raise ActionRefused(str(exc)) from None
        versions = session.charters(call.scope_id)
        before = versions[0].text if versions else ""
        version = session.add_charter(call.scope_id, text, call.at)
        how = " from the onboarding interview" if call.inputs.get("onboarding") else ""
        who = "the assistant" if call.actor == ASSISTANT else call.actor.removeprefix("user:")
        session.add_event(
            call.at,
            "charter",
            f"{who} saved version {version} of the charter of {found.name}{how}",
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
                describe=self._describe_proposal,
            ),
            Tool(
                SET_CHARTER,
                "Saves a new version of the scope's charter.",
                {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "minLength": 1},
                        "onboarding": {"type": "boolean"},
                    },
                    "required": ["text"],
                    "additionalProperties": False,
                },
                Kind.ACT,
                self._run_set_charter,
                effect=Effect.INTERNAL,
                default_level=Level.SUGGEST,
                inverse=self._undo_set_charter,
                describe=lambda c: f"set the charter to “{title_of(str(c.inputs['text']))}”",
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
                new = session.episodes_after(found.id, last)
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
        if not called:
            return "nothing to do: no scope has new episodes"
        if failures and not made and not waited:
            raise JobFailed("; ".join(failures))
        plural = "" if called == 1 else "s"
        parts = [f"{made} proposal{'s' if made != 1 else ''} from {called} scope{plural}"]
        if dropped:
            parts.append(f"{dropped} invalid proposal{'s' if dropped != 1 else ''} dropped")
        if waited:
            parts.append(f"{waited} waiting, retried at the next run")
        if failures:
            parts.append("failed: " + "; ".join(failures))
        return ", ".join(parts)

    def _update_scope(self, found: Scope, new: list[Episode], actor: str) -> str | None:
        context = self.context(found.id, mu.MEMORY_UPDATE.context_tokens // 2)
        with self._session() as session:
            facts = session.facts([found.id], include_sensitive=False)
            rules = session.rules([found.id])
            versions = session.charters(found.id)
        episodes, older = mu.episode_input(new)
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
            outcome = self.instance.llm.gateway.call(
                mu.MEMORY_UPDATE.name, data, actor, scope=found.id
            )
        except GatewayError as exc:
            return f"!{exc}"
        if not isinstance(outcome, Answered):
            return None
        proposals, dropped = mu.parse_proposals(
            outcome.output,
            {f.item_id for f in facts},
            {r.item_id for r in rules},
            {e["id"] for e in episodes},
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
        for pid, reason in made:
            done = self.instance.assistant.request(
                MEMORY_CHANGE,
                found.id,
                {"proposal_id": pid},
                reason or "memory.update proposed it",
                call_ids=(outcome.call_id,),
            )
            with self._session() as session:
                if done.action_id is not None:
                    session.set_proposal_action(pid, done.action_id)
                else:
                    session.decide_proposal(pid, "rejected", self._at(ASSISTANT))
        return f"{len(proposals)}/{dropped}"
