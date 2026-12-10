"""The assistant's records in the working database (assistant-core design D2 to D10).

Actions, autonomy settings, links, subjects, conversations, questions, the briefing's visits,
model feedback, kept call inputs and personal eval cases.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol

from autodo.ports.store import Attribution


class State(StrEnum):
    """The states of an action (ACT-002)."""

    PROPOSED = "proposed"
    APPROVED = "approved"
    APPLIED = "applied"
    FAILED = "failed"
    REJECTED = "rejected"
    UNDONE = "undone"
    STALE = "stale"


ASSISTANT = "assistant"
"""The actor of everything the assistant does on its own (P11)."""


@dataclass(frozen=True, slots=True)
class Action:
    id: int
    scope_id: int
    tool: str
    effect: str
    level: str
    actor: str
    instance_id: str
    inputs: dict[str, Any]
    proposed_inputs: dict[str, Any] | None
    """The inputs as proposed, when a user edited them before approving (ACT-003.b)."""
    reason: str
    call_ids: tuple[str, ...]
    context_items: tuple[int, ...]
    state: State
    result: dict[str, Any] | None
    error: str | None
    item_id: int | None
    created_at: datetime
    decided_by: str | None
    decided_at: datetime | None
    undone_by: str | None
    undone_at: datetime | None
    note: str | None
    job_run_id: int | None = None
    """The job run that applied it, so the receipt shows a run's similar actions as one line
    (ACT-010)."""
    restores: int | None = None
    """The put back action this one applies again (ACT-012)."""

    @property
    def edited(self) -> bool:
        return self.proposed_inputs is not None


@dataclass(frozen=True, slots=True)
class NewAction:
    scope_id: int
    tool: str
    effect: str
    level: str
    actor: str
    inputs: dict[str, Any]
    reason: str
    call_ids: tuple[str, ...]
    context_items: tuple[int, ...]
    state: State
    job_run_id: int | None = None
    restores: int | None = None


@dataclass(frozen=True, slots=True)
class AutonomySetting:
    scope_id: int
    tool: str
    level: str | None
    """``None`` records that the setting was cleared."""
    set_by: str
    set_at: datetime


@dataclass(frozen=True, slots=True)
class Link:
    id: int
    from_item: int
    to_item: int
    type: str
    confidence_pm: int
    state: str
    created_by: str
    matcher: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class Subject:
    item_id: int
    name: str
    kind_id: int
    kind: str
    scope_id: int
    merged_into: int | None
    possible_duplicate_of: int | None
    created_by: str
    created_at: datetime
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SubjectKind:
    id: int
    name: str


@dataclass(frozen=True, slots=True)
class Conversation:
    item_id: int
    scope_id: int
    user: str
    title: str
    mode: str
    step: int
    answers: dict[str, str]
    created_at: datetime
    model_id: int | None = None
    """The connection chosen for the conversation, or ``None`` for Auto (CHT-012)."""


@dataclass(frozen=True, slots=True)
class ChatMessage:
    id: int
    conversation_id: int
    role: str
    text: str
    call_id: str | None
    tool_events: tuple[dict[str, Any], ...]
    vote: str | None
    state: str
    """``done``, ``pending`` (not answered yet) or ``waiting`` (the call waited)."""
    waiting_reason: str | None
    at: datetime
    model_name: str | None = None
    model_class: str | None = None
    """The model that answered a reply, and its class (CHT-011)."""


@dataclass(frozen=True, slots=True)
class Question:
    id: int
    scope_id: int
    item_id: int | None
    text: str
    raised_by: str
    state: str
    """``open``, ``answered`` or ``dismissed``."""
    conversation_id: int | None
    at: datetime
    answers: tuple[str, ...] = ()
    """Fixed answers to pick from on Today (BRF-010, BRF-011), or none."""
    answer: str | None = None
    """The fixed answer it was closed with."""


@dataclass(frozen=True, slots=True)
class Feedback:
    call_id: str
    user: str
    outcome: str
    """``agree`` or ``disagree`` (MSC-006)."""
    at: datetime


@dataclass(frozen=True, slots=True)
class PersonalCase:
    id: int
    workload: str
    input: dict[str, Any]
    expect: dict[str, Any]
    at: datetime


@dataclass(frozen=True, slots=True)
class Graduation:
    """The escalation pause of one workload (LLM-012)."""

    workload: str
    enabled: bool
    window: int
    rate_pm: int
    paused: bool
    share_pm: int


class AssistantSession(Protocol):
    # autonomy (AUT-013, AUT-006, AUT-007)
    def set_autonomy(
        self, scope_id: int, tool: str, level: str | None, by: Attribution
    ) -> None: ...
    def autonomy(self, tool: str | None = None) -> list[AutonomySetting]: ...

    # actions (ACT)
    def add_action(self, new: NewAction, by: Attribution) -> int: ...
    def get_action(self, action_id: int) -> Action | None: ...
    def transition(self, action_id: int, old: State, new: State, by: Attribution) -> bool: ...
    def finish_action(
        self,
        action_id: int,
        state: State,
        result: dict[str, Any] | None,
        error: str | None,
        item_id: int | None,
    ) -> None: ...
    def edit_action(self, action_id: int, inputs: dict[str, Any]) -> None: ...
    def set_action_note(self, action_id: int, note: str | None) -> None: ...
    def mark_undone(self, action_id: int, by: Attribution) -> bool: ...
    def set_action_error(self, action_id: int, error: str | None) -> None: ...
    def actions(
        self,
        scope_ids: list[int] | None = None,
        tool: str | None = None,
        states: list[State] | None = None,
        actor: str | None = None,
        item_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
        since: datetime | None = None,
    ) -> list[Action]: ...
    def count_actions(
        self,
        scope_ids: list[int] | None = None,
        tool: str | None = None,
        states: list[State] | None = None,
    ) -> int: ...

    # links (LNK)
    def add_link(
        self,
        from_item: int,
        to_item: int,
        type: str,
        confidence_pm: int,
        state: str,
        by: Attribution,
    ) -> int: ...
    def restore_link(self, link: Link) -> None: ...
    def find_link(self, from_item: int, to_item: int, type: str) -> Link | None: ...
    def get_link(self, link_id: int) -> Link | None: ...
    def remove_link(self, link_id: int) -> None: ...
    def links_of(self, item_id: int) -> list[Link]: ...
    def confirm_link(self, link_id: int, matcher: str | None) -> None: ...
    def move_link_end(self, link_id: int, from_item: int, to_item: int) -> None: ...

    # subjects (SBJ)
    def kind_by_name(self, name: str) -> SubjectKind | None: ...
    def add_kind(self, name: str, by: Attribution) -> int: ...
    def kinds(self) -> list[SubjectKind]: ...
    def add_subject(self, item_id: int, kind_id: int, duplicate_of: int | None) -> None: ...
    def get_subject(self, item_id: int) -> Subject | None: ...
    def subjects(self, include_merged: bool = False) -> list[Subject]: ...
    def set_merged(self, item_id: int, into: int | None) -> None: ...
    def add_alias(self, subject_id: int, alias: str, from_subject: int | None) -> int: ...
    def remove_alias(self, alias_id: int) -> None: ...
    def aliases(self, subject_id: int) -> list[tuple[int, str, int | None]]: ...
    def move_alias(self, alias_id: int, subject_id: int) -> None: ...

    # conversations, messages and questions (CHT)
    def add_conversation(self, item_id: int, user: str, mode: str, by: Attribution) -> None: ...
    def get_conversation(self, item_id: int) -> Conversation | None: ...
    def conversations(self, user: str | None = None) -> list[Conversation]: ...
    def set_conversation_step(self, item_id: int, step: int, answers: dict[str, str]) -> None: ...
    def add_message(
        self,
        conversation_id: int,
        role: str,
        text: str,
        state: str,
        by: Attribution,
        call_id: str | None = None,
        tool_events: list[dict[str, Any]] | None = None,
        model: tuple[str, str] | None = None,
    ) -> int: ...
    def set_conversation_model(self, item_id: int, model_id: int | None) -> None: ...
    def get_message(self, message_id: int) -> ChatMessage | None: ...
    def messages(self, conversation_id: int) -> list[ChatMessage]: ...
    def set_message_state(
        self, message_id: int, state: str, waiting_reason: str | None
    ) -> None: ...
    def set_vote(self, message_id: int, vote: str) -> None: ...
    def add_question(
        self,
        scope_id: int,
        item_id: int | None,
        text: str,
        by: Attribution,
        answers: tuple[str, ...] = (),
    ) -> int: ...
    def get_question(self, question_id: int) -> Question | None: ...
    def questions(self, state: str | None = "open") -> list[Question]: ...
    def close_question(
        self, question_id: int, state: str, conversation_id: int | None, answer: str | None = None
    ) -> None: ...

    # the briefing (BRF-002)
    def visit_briefing(self, user: str, at: datetime) -> datetime | None: ...

    # feedback, call inputs and personal evals (MSC-006, MSC-007)
    def set_feedback(self, call_id: str, user: str, outcome: str, at: datetime) -> None: ...
    def feedback(self, since: datetime | None = None) -> list[Feedback]: ...
    def keep_input(
        self, call_id: str, workload: str, data: dict[str, Any], at: datetime
    ) -> None: ...
    def kept_input(self, call_id: str) -> tuple[str, dict[str, Any]] | None: ...
    def add_personal_case(
        self, workload: str, data: dict[str, Any], expect: dict[str, Any], at: datetime, keep: int
    ) -> None: ...
    def personal_cases(self, workload: str | None = None) -> list[PersonalCase]: ...
    def delete_personal_case(self, case_id: int) -> None: ...
    def add_personal_result(
        self, connection_id: int, workload: str, cases: int, accuracy_pm: int, at: datetime
    ) -> None: ...
    def personal_results(self) -> dict[tuple[int, str], tuple[int, int, datetime]]: ...
    def accepted_attempts(self, call_ids: list[str]) -> dict[str, tuple[int, str, str, str]]: ...
    def get_graduation(self, workload: str) -> Graduation | None: ...
    def set_graduation(self, graduation: Graduation, changed_at: datetime) -> None: ...
