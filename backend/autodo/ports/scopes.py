"""Scopes, items and memory in the working database (SCP, MEM; scopes-and-memory D2)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol

from autodo.ports.store import Attribution


class Outcome(StrEnum):
    """What became of something the assistant did or proposed (MEM-003)."""

    APPROVED = "approved"
    REJECTED = "rejected"
    UNDONE = "undone"
    CORRECTED = "corrected"
    IGNORED = "ignored"
    ANSWERED = "answered"
    """A user picked one of a question's fixed answers (BRF-011)."""


class Source(StrEnum):
    """Where a fact or rule came from (MEM-008)."""

    USER = "user"
    ONBOARDING = "onboarding"
    MEMORY_UPDATE = "memory.update"


ASSISTANT = "assistant"
"""``placed_by`` of an item the ``scope.assign`` workload placed (SCP-007)."""


class ScopeMissing(Exception):
    """An item named no scope, or one that does not exist (SCP-006.a)."""


class SubjectMissing(Exception):
    """A fact for a subject that does not exist (MEM-008.c)."""

    def __init__(self) -> None:
        super().__init__("there is no such subject")


SCOPE_ANCHOR = "scope"
SUBJECT_ANCHOR = "subject"


@dataclass(frozen=True, slots=True)
class Scope:
    id: int
    name: str
    own_modules: bool
    created_at: datetime
    created_by: str
    stock: str | None = None
    """The paper stock of the area: mint, sky, butter or lilac (SCP-010)."""
    is_default: bool = False
    """Where things go that are made with no area given (SCP-011)."""


@dataclass(frozen=True, slots=True)
class CharterVersion:
    scope_id: int
    version: int
    text: str
    saved_by: str
    saved_at: datetime


@dataclass(frozen=True, slots=True)
class Item:
    id: int
    scope_id: int
    kind: str
    title: str
    source: str
    placed_by: str
    needs_review: str | None
    created_at: datetime
    created_by: str
    deleted_at: datetime | None
    call_id: str | None = None
    """The workload call that placed the item, if any."""


@dataclass(frozen=True, slots=True)
class Fact:
    item_id: int
    scope_id: int
    text: str
    anchor_kind: str
    anchor_id: int
    source: str
    confidence_pm: int
    sensitive: bool
    fact_key: str | None
    proposal_id: int | None
    created_at: datetime
    updated_at: datetime
    updated_by: str
    value: str | None = None
    """The value of a fact with a well-known key (SBJ-002)."""
    replaced_by: int | None = None
    """The fact that replaced this one for its subject and key (SBJ-003)."""


@dataclass(frozen=True, slots=True)
class Rule:
    item_id: int
    scope_id: int
    text: str
    source: str
    proposal_id: int | None
    created_at: datetime
    updated_at: datetime
    updated_by: str
    workload: str | None = None
    """The one workload it is for, or ``None`` for every workload (MEM-002)."""


@dataclass(frozen=True, slots=True)
class MemorySummary:
    """An area's summary of its facts and rules, and the items it was made from (MEM-015)."""

    scope_id: int
    text: str
    item_ids: tuple[int, ...]
    made_at: datetime
    call_id: str | None = None


@dataclass(frozen=True, slots=True)
class Episode:
    id: int
    scope_id: int
    item_id: int | None
    actor: str
    what: str
    why: str
    outcome: Outcome
    at: datetime


@dataclass(frozen=True, slots=True)
class Proposal:
    id: int
    scope_id: int
    op: str
    target_item_id: int | None
    text: str
    reason: str
    episode_ids: tuple[int, ...]
    confidence_pm: int
    status: str
    """``pending``, ``accepted`` or ``rejected``."""
    call_id: str
    base_charter_version: int
    created_at: datetime
    decided_by: str | None
    decided_at: datetime | None
    action_id: int | None = None
    """The ``memory.change`` action the proposal is (MEM-007)."""


class ScopeSession(Protocol):
    # areas (SCP-002, SCP-003, SCP-011, SCP-013, SCP-014)
    def add_scope(self, name: str, by: Attribution) -> int: ...
    def get_scope(self, scope_id: int) -> Scope | None: ...
    def list_scopes(self) -> list[Scope]: ...
    def rename_scope(self, scope_id: int, name: str) -> None: ...
    def set_default_scope(self, scope_id: int) -> None: ...
    def set_scope_stock(self, scope_id: int, stock: str | None) -> None: ...
    def remove_scope(self, scope_id: int) -> None: ...
    def count_items(self, scope_id: int) -> int: ...
    def add_charter(self, scope_id: int, text: str, by: Attribution) -> int: ...
    def charters(self, scope_id: int) -> list[CharterVersion]: ...
    def set_modules(self, scope_id: int, modules: list[str] | None) -> None: ...
    def own_modules(self, scope_id: int) -> list[str]: ...

    # items (SCP-006, SCP-007)
    def add_item(
        self, scope_id: int, kind: str, title: str, source: str, placed_by: str, by: Attribution
    ) -> int: ...
    def get_item(self, item_id: int) -> Item | None: ...
    def place_item(
        self, item_id: int, scope_id: int, placed_by: str, needs_review: str | None
    ) -> None: ...
    def delete_item(self, item_id: int, at: datetime) -> None: ...
    def restore_item(self, item_id: int) -> None: ...
    def set_item_scope(self, item_id: int, scope_id: int) -> None: ...
    def set_item_call(self, item_id: int, call_id: str | None) -> None: ...
    def items(self, kind: str | None = None) -> list[Item]: ...

    # memory (MEM-002, MEM-008)
    def add_fact(
        self,
        item_id: int,
        text: str,
        confidence_pm: int,
        sensitive: bool,
        proposal_id: int | None,
        by: Attribution,
        anchor_kind: str = SCOPE_ANCHOR,
        anchor_id: int | None = None,
        fact_key: str | None = None,
        value: str | None = None,
    ) -> int: ...
    def live_subject(self, subject_id: int | None) -> int: ...
    def set_fact_anchor(self, item_id: int, anchor_id: int, replaced_by: int | None) -> None: ...
    def update_fact(
        self,
        item_id: int,
        by: Attribution,
        *,
        text: str | None = None,
        sensitive: bool | None = None,
        source: str | None = None,
        confidence_pm: int | None = None,
        proposal_id: int | None = None,
    ) -> None: ...
    def get_fact(self, item_id: int) -> Fact | None: ...
    def facts(
        self,
        scope_ids: list[int],
        include_sensitive: bool,
        anchor_kind: str | None = None,
        current_only: bool = True,
    ) -> list[Fact]: ...
    def subject_facts(
        self, subject_ids: list[int], include_sensitive: bool, current_only: bool = True
    ) -> list[Fact]: ...
    def keyed_facts(self) -> list[Fact]: ...
    def add_rule(
        self,
        item_id: int,
        text: str,
        proposal_id: int | None,
        by: Attribution,
        workload: str | None = None,
    ) -> None: ...
    def update_rule(
        self,
        item_id: int,
        by: Attribution,
        *,
        text: str | None = None,
        source: str | None = None,
        proposal_id: int | None = None,
    ) -> None: ...
    def get_rule(self, item_id: int) -> Rule | None: ...
    def rules(self, scope_ids: list[int]) -> list[Rule]: ...

    # episodes (MEM-003)
    def add_episode(
        self,
        scope_id: int,
        item_id: int | None,
        what: str,
        why: str,
        outcome: Outcome,
        by: Attribution,
    ) -> int: ...
    def episodes(self, scope_ids: list[int], offset: int, limit: int) -> list[Episode]: ...
    def get_episode(self, episode_id: int) -> Episode | None: ...
    def count_episodes(self, scope_ids: list[int]) -> int: ...
    def episodes_after(self, scope_id: int, after_id: int) -> list[Episode]: ...

    # proposals and runs (MEM-005, MEM-007)
    def add_proposal(
        self,
        scope_id: int,
        op: str,
        target_item_id: int | None,
        text: str,
        reason: str,
        episode_ids: tuple[int, ...],
        confidence_pm: int,
        call_id: str,
        base_charter_version: int,
        by: Attribution,
    ) -> int: ...
    def get_proposal(self, proposal_id: int) -> Proposal | None: ...
    def proposals(self, scope_ids: list[int], pending_only: bool) -> list[Proposal]: ...
    def decide_proposal(self, proposal_id: int, status: str, by: Attribution) -> None: ...
    def set_proposal_action(self, proposal_id: int, action_id: int) -> None: ...
    def last_memory_run(self, scope_id: int) -> int: ...
    def set_memory_run(self, scope_id: int, last_episode_id: int) -> None: ...

    # summaries (MEM-015)
    def summary(self, scope_id: int) -> MemorySummary | None: ...
    def set_summary(self, found: MemorySummary) -> None: ...
    def drop_summary(self, scope_id: int) -> None: ...
