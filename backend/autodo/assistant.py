"""The assistant's tools on an instance: registries, the executor, autonomy and learning.

The composition root for ``core/assistant`` (assistant-core design D1, D2, D3, D9). Every acting
tool runs through :meth:`AssistantService.request` or a user's decision on a proposal, so hard
limits, the action log and autonomy cannot be bypassed.
"""

from __future__ import annotations

import dataclasses
import json
import logging
from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

from autodo.adapters.sqlite.store import SqliteSession
from autodo.core.assistant.keys import KeyRegistry
from autodo.core.assistant.links import LinkTypes, core_link_types
from autodo.core.assistant.tools import (
    Call,
    Effect,
    EffectiveLevel,
    InvalidInput,
    Kind,
    KindLevel,
    Level,
    Place,
    Tool,
    ToolRegistry,
    Trust,
    all_kept,
    allowed_levels,
    as_level,
    effective_level,
    kind_level,
    lowered,
    raised,
    too_many_undos,
)
from autodo.core.jobs import current_run
from autodo.core.scopes.modules import Module
from autodo.ports.assistant import ASSISTANT, Action, NewAction, State
from autodo.ports.scopes import Outcome
from autodo.ports.store import Attribution
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.instance import Instance

log = logging.getLogger(__name__)
RAISE_TOOL = "autonomy.raise"
REASON_REQUIRED = "reason required"
NEEDS_APPROVAL = "this tool needs an approval for each action, so it stays at suggest or off"
ALREADY_APPLIED = "already applied"
ACTION_IS: dict[State, str] = {
    State.PROPOSED: "this action is proposed",
    State.APPROVED: "this action is approved",
    State.APPLIED: "this action is applied",
    State.FAILED: "this action is failed",
    State.REJECTED: "this action is rejected",
    State.DISMISSED: "this action is dismissed",
    State.UNDONE: "this action is undone",
    State.STALE: "this action is stale",
}
"""Why an action can't be decided or undone, one sentence per state, so each has its own Dutch
text (#157)."""
OFF = "off"
LOCKED = "locked"
"""Refusal to change a kind that always asks, or the row for money (AUT-010.c, AUT-012.b)."""
GONE = "gone"
"""What a line says when a put back can't be applied again: its target is gone (ACT-012)."""
UNDO_FAILED = "undo failed"
STEPPED_DOWN = "stepped_down"
"""The audit kind of a step down (AUT-007); the receipt shows each as a line."""
DEFAULT = "default"
"""A level left to the default, as an audit entry names it."""
TRUST_KEY = "assistant.trust"
NEVER = "money.pay"
"""The fixed row of What I may do: paying or moving money, which has no tool (P3, AUT-012)."""


def _key(name: str, tool: str) -> str:
    return f"assistant.kind.{name}:{tool}"


@dataclass(frozen=True, slots=True)
class Number:
    """A whole-number setting on the settings page."""

    key: str
    label: str
    default: int
    low: int
    high: int


RAISE_AFTER = Number(
    "assistant.raise_after", "Propose more autonomy after kept actions", 10, 1, 1000
)
UNDO_COUNT = Number("assistant.undo_count", "Step down after undos", 3, 1, 1000)
UNDO_WINDOW = Number("assistant.undo_window", "… among the last applied actions", 10, 1, 1000)
NUMBERS = (RAISE_AFTER, UNDO_COUNT, UNDO_WINDOW)


@dataclass(frozen=True, slots=True)
class Requested:
    """What became of a tool call: ``off``, ``read``, or an action state."""

    state: str
    action_id: int | None = None
    result: dict[str, Any] | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class LevelRow:
    tool: Tool
    level: Level
    origin: str
    """``default`` or ``set here`` (AUT-013)."""
    own: Level | None
    allowed: tuple[Level, ...]


@dataclass(frozen=True, slots=True)
class KindRow:
    """A kind of action in What I may do (AUT-012)."""

    tool: Tool
    level: KindLevel
    by_hand: bool
    stepped_down: bool
    offered: bool
    overrides: tuple[tuple[int, Level], ...]
    """The areas with their own level for this kind (AUT-013, design D2)."""


@dataclass(frozen=True, slots=True)
class ProposalCard:
    """A proposed action as a card on Today (ACT-008)."""

    action: Action
    code: str
    kind: str
    """``question`` (answered on the card) or ``do`` (opened first: it cannot be undone)."""
    undoable: bool


@dataclass(frozen=True, slots=True)
class ActionView:
    action: Action
    scope: str
    undoable: bool
    code: str
    """The tool's name code: the frontend's words for it."""
    facts: dict[str, str]
    """What it is about (BRF-018)."""


def _when(action: Action) -> datetime:
    return action.decided_at or action.created_at


def _kept(action: Action) -> bool | None:
    """Whether an action counts as kept for AUT-006; ``None`` while it is undecided,
    also after a not now (ACT-023)."""
    if action.state in (State.PROPOSED, State.DISMISSED):
        return None
    if action.level == Level.SUGGEST.value:
        return action.state is State.APPLIED and not action.edited
    return action.state is State.APPLIED


class AssistantService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.tools = ToolRegistry()
        self.keys = KeyRegistry()
        self.link_types: LinkTypes = core_link_types()
        self.register(self._raise_tool())
        for tool in instance.scopes.core_tools():
            self.register(tool)
        for tool in instance.subjects.core_tools():
            self.register(tool)
        for tool in instance.search.core_tools():
            self.register(tool)
        for tool in instance.id_papers.core_tools():
            self.register(tool)
        for tool in instance.warranties.core_tools():
            self.register(tool)
        if instance.options.builtin_modules:
            self.declare(instance.mail.module())
            self.declare(instance.todos.module())
            self.declare(instance.events.module())
            self.declare(instance.archive.module())
            self.declare(instance.id_papers.module())
            self.declare(instance.warranties.module())
            self.declare(instance.ledger.module())
            self.declare(instance.reconciliation.module())
            self.declare(instance.net_worth.module())
            self.declare(instance.vat.module())
            self.declare(instance.subscriptions.module())
            self.declare(instance.categories.module())
            self.declare(instance.inbox.module())
            instance.tuning.register("mail.triage", instance.mail.sorter())
            instance.tuning.register("mail.extract_actions", instance.mail.todo_sorter())
            instance.todos.listen(instance.mail.todo_changed)
            instance.ledger.listen(instance.reconciliation.after_import)
            instance.archive.listen(instance.reconciliation.after_filing)
            instance.archive.listen(instance.vat.after_filing)
            instance.ledger.listen(instance.subscriptions.after_import)
            instance.archive.listen(instance.subscriptions.after_filing)
            instance.ledger.listen(instance.categories.after_import)
        for module in instance.options.modules:
            self.declare(module)

    # ── declarations (AUT-001, SBJ-002, LNK-001; design D1) ─────────────────
    def register(self, tool: Tool) -> None:
        self.tools.register(tool)

    def declare(self, module: Module) -> None:
        """Register a module and everything it declares; a bad declaration raises at start."""
        named = module.name
        tools = [dataclasses.replace(t, module=named) for t in module.tools]
        keys = [dataclasses.replace(k, module=named) for k in module.keys]
        types = [dataclasses.replace(lt, module=named) for lt in module.link_types]
        scratch = ToolRegistry(dict(self.tools.tools))
        for tool in tools:
            scratch.register(tool)
        key_scratch = KeyRegistry(dict(self.keys.keys))
        for key in keys:
            key_scratch.register(key)
        self.instance.scopes.modules.register(module)
        self.tools = scratch
        self.keys = key_scratch
        for link_type in types:
            self.link_types.register(link_type)
        for matcher in module.matchers:
            self.link_types.add_matcher(dataclasses.replace(matcher, module=named))

    # ── plumbing ────────────────────────────────────────────────────────────
    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _at(self, actor: str) -> Attribution:
        return self.instance.attribution(actor)

    def tool(self, name: str) -> Tool:
        found = self.tools.get(name)
        if found is None:
            raise ActionRefused(f"there is no tool {name}")
        return found

    def action(self, action_id: int) -> Action:
        with self._session() as session:
            found = session.get_action(action_id)
        if found is None:
            raise ActionRefused("there is no such action")
        return found

    def number(self, setting: Number) -> int:
        with self._session() as session:
            raw = session.get_setting(setting.key)
        try:
            return int(raw) if raw is not None else setting.default
        except ValueError:
            return setting.default

    def set_number(self, by: str, setting: Number, text: str) -> None:
        try:
            value = int(text.strip())
        except ValueError:
            raise ActionRefused(f"{setting.label}: a whole number, please") from None
        if not setting.low <= value <= setting.high:
            raise ActionRefused(f"{setting.label}: between {setting.low} and {setting.high}")
        if value == self.number(setting):
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_setting(setting.key, str(value), at)
            session.add_event(at, "setting", "setting.set", {"key": setting.key, "new": value})

    def describe(self, action: Action) -> dict[str, str]:
        """What an action is about, as facts for its sentence (BRF-018); ``{}`` when unknown."""
        tool = self.tools.get(action.tool)
        if tool is not None and tool.describe is not None:
            call = Call(tool.name, action.inputs, action.scope_id, action.actor, None, None)
            try:
                found = tool.describe(call)
            except Exception:
                log.debug("describing action %s failed", action.id)
            else:
                return {k: str(v) for k, v in found.items() if v is not None}
        return {}

    # ── autonomy (AUT-013) ──────────────────────────────────────────────────
    def _settings(self, tool: str) -> dict[int, Level]:
        with self._session() as session:
            rows = session.autonomy(tool)
        return {r.scope_id: Level(r.level) for r in rows if r.level is not None}

    def level(self, tool: Tool, scope_id: int) -> EffectiveLevel:
        return effective_level(tool, scope_id, self._settings(tool.name), self._fallback(tool))

    def _fallback(self, tool: Tool) -> Level | None:
        """A kind's level stands in for its default where no area sets one (AUT-010, D2)."""
        return as_level(self.kind(tool).level) if tool.kind_of_action else None

    def levels(self, scope_id: int) -> list[LevelRow]:
        rows: list[LevelRow] = []
        for tool in self.tools.acting():
            settings = self._settings(tool.name)
            found = effective_level(tool, scope_id, settings, self._fallback(tool))
            origin = "set here" if found.set_here else "default"
            rows.append(
                LevelRow(tool, found.level, origin, settings.get(scope_id), allowed_levels(tool))
            )
        return rows

    def set_level(self, by: str, scope_id: int, tool_name: str, level: str) -> None:
        """Set or (with ``""``) clear a tool's level on an area, audited (AUT-013)."""
        tool = self.tool(tool_name)
        if not tool.acting:
            raise ActionRefused(f"{tool.name} only reads, so it has no level")
        scope = self.instance.scopes.scope(scope_id)
        chosen: Level | None = None
        if level:
            try:
                chosen = Level(level)
            except ValueError:
                raise ActionRefused(f"there is no level {level}") from None
            if chosen not in allowed_levels(tool):
                raise ActionRefused(NEEDS_APPROVAL)
        old = self._settings(tool.name).get(scope_id)
        if old == chosen:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_autonomy(scope_id, tool.name, chosen.value if chosen else None, at)
            session.add_event(
                at,
                "autonomy",
                "autonomy.area",
                {
                    "tool": tool.name_code,
                    "area": scope.name,
                    "old_level": old.value if old else DEFAULT,
                    "level": chosen.value if chosen else DEFAULT,
                },
                scope.name,
            )

    # ── kinds of action and how much I do on my own (AUT-008 to AUT-012) ────
    def _get(self, key: str) -> str:
        with self._session() as session:
            return session.get_setting(key) or ""

    def trust(self) -> Trust:
        """How much I do on my own; a new instance acts when it is sure (AUT-009)."""
        try:
            return Trust(self._get(TRUST_KEY))
        except ValueError:
            return Trust.WHEN_SURE

    def set_trust(self, by: str, value: str) -> None:
        try:
            chosen = Trust(value)
        except ValueError:
            raise ActionRefused(f"there is no setting {value}") from None
        old = self.trust()
        if chosen is old:
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_setting(TRUST_KEY, chosen.value, at)
            session.add_event(at, "autonomy", "autonomy.trust", {"old_trust": old, "trust": chosen})

    def kind_tools(self) -> list[Tool]:
        return [t for t in self.tools.acting() if t.kind_of_action]

    def kind_tool(self, name: str) -> Tool:
        tool = self.tools.get(name)
        if tool is None or not tool.kind_of_action:
            raise ActionRefused(f"there is no kind of action {name}")
        return tool

    def kind(self, tool: Tool) -> KindRow:
        """A kind's level, whether it is set by hand, stepped down or offered (AUT-010)."""
        with self._session() as session:
            raw = session.get_setting(_key("level", tool.name)) or ""
            down = session.get_setting(_key("down", tool.name)) == "1"
            offered = session.get_setting(_key("offer", tool.name)) == "1"
        by_hand = KindLevel(raw) if raw in (KindLevel.ASK, KindLevel.DO) else None
        if tool.locked:
            by_hand, down, offered = None, False, False
        overrides = tuple(sorted(self._settings(tool.name).items()))
        return KindRow(
            tool,
            kind_level(tool, self.trust(), by_hand),
            by_hand is not None,
            down,
            offered,
            overrides,
        )

    def kinds(self) -> list[KindRow]:
        return [self.kind(t) for t in self.kind_tools()]

    def _write_kind(
        self, session: SqliteSession, tool: Tool, level: KindLevel | None, at: Attribution
    ) -> None:
        """Set or clear a kind's level by hand; its counts start over (AUT-006, AUT-007)."""
        session.set_setting(_key("level", tool.name), level.value if level else "", at)
        session.set_setting(_key("down", tool.name), "", at)
        session.set_setting(_key("offer", tool.name), "", at)
        session.set_setting(_key("from", tool.name), at.at.isoformat(), at)

    def set_kind(self, by: str, name: str, level: str | None) -> None:
        """Set a kind by hand to ``ask`` or ``do``, or (``None``) reset it (AUT-010, AUT-011)."""
        if name == NEVER:
            raise ActionRefused(LOCKED)
        tool = self.kind_tool(name)
        if tool.locked:
            raise ActionRefused(LOCKED)
        chosen = self._kind_level(level)
        at = self._at(f"user:{by}")
        with self._session() as session:
            self._write_kind(session, tool, chosen, at)
            self._kind_event(session, tool, chosen, at)

    def _code(self, name: str) -> str:
        """A tool's name code for an audit entry, also for a tool no longer declared."""
        tool = self.tools.get(name)
        return tool.name_code if tool is not None else name.replace(".", "_")

    @staticmethod
    def _kind_event(
        session: SqliteSession, tool: Tool, chosen: KindLevel | None, at: Attribution
    ) -> None:
        code = "autonomy.kind" if chosen else "autonomy.kind_follows"
        facts = {"tool": tool.name_code, "kind_level": chosen.value if chosen else None}
        session.add_event(at, "autonomy", code, facts, tool.name)

    @staticmethod
    def _kind_level(level: str | None) -> KindLevel | None:
        if level is None:
            return None
        try:
            return KindLevel(level)
        except ValueError:
            raise ActionRefused(f"there is no level {level}") from None

    def set_place(self, by: str, place: str, level: str | None) -> None:
        """Set (or reset) every kind of one place at once; locked kinds stay (AUT-011.a)."""
        try:
            where = Place(place)
        except ValueError:
            raise ActionRefused(f"there is no place {place}") from None
        chosen = self._kind_level(level)
        at = self._at(f"user:{by}")
        with self._session() as session:
            for tool in self.kind_tools():
                if tool.place is not where or tool.locked:
                    continue
                self._write_kind(session, tool, chosen, at)
                self._kind_event(session, tool, chosen, at)

    def reset_kinds(self, by: str) -> None:
        """Every kind follows the setting again (AUT-011)."""
        at = self._at(f"user:{by}")
        with self._session() as session:
            for row in self.kinds():
                if row.by_hand:
                    self._write_kind(session, row.tool, None, at)
                    self._kind_event(session, row.tool, None, at)

    def answer_offer(self, by: str, name: str, accept: bool) -> None:
        """Accept an offer to do a kind on its own (``do``, by hand), or decline it (AUT-006)."""
        tool = self.kind_tool(name)
        if not self.kind(tool).offered:
            raise ActionRefused("there is no such offer")
        at = self._at(f"user:{by}")
        with self._session() as session:
            if accept:
                self._write_kind(session, tool, KindLevel.DO, at)
                session.add_event(
                    at, "autonomy", "autonomy.offer_accepted", {"tool": tool.name_code}
                )
            else:
                session.set_setting(_key("offer", tool.name), "", at)
                session.set_setting(_key("from", tool.name), at.at.isoformat(), at)
                session.add_event(
                    at, "autonomy", "autonomy.offer_declined", {"tool": tool.name_code}
                )

    def _counted_from(self, tool: str) -> datetime | None:
        raw = self._get(_key("from", tool))
        return datetime.fromisoformat(raw) if raw else None

    # ── the executor (AUT-004, AUT-005, ACT-001, ACT-002; design D1) ────────
    def read(
        self,
        tool_name: str,
        scope_id: int,
        inputs: Mapping[str, Any],
        actor: str,
        context: Mapping[str, Any] | None = None,
    ) -> Any:
        """Run a read tool: always allowed, never logged as an action (AUT-002).

        ``context`` says where it is called from, such as the chat's user and conversation.
        """
        tool = self.tool(tool_name)
        if tool.acting:
            raise ActionRefused(f"{tool.name} acts, so it goes through autonomy")
        tool.check(inputs)
        with self._session() as session:
            call = Call(
                tool.name, inputs, scope_id, actor, session, self._at(actor), dict(context or {})
            )
            return tool.run(call)

    def request(
        self,
        tool_name: str,
        scope_id: int,
        inputs: Mapping[str, Any],
        reason: str = "",
        *,
        actor: str = ASSISTANT,
        call_ids: Sequence[str] = (),
        context_items: Sequence[int] = (),
        propose: bool = False,
    ) -> Requested:
        """Run an acting tool as its level in ``scope_id`` allows (design D1).

        The assistant gets ``off``, a proposal or an applied (or failed) action. A user's own
        action is applied directly with the user as actor (AUT-004). With ``propose``, the
        assistant's action is at most a proposal, whatever the level (MTR-010.b).
        """
        tool = self.tool(tool_name)
        if not tool.acting:
            return Requested("read", None, self.read(tool_name, scope_id, inputs, actor))
        tool.check(inputs)
        reason = reason.strip()
        user = actor != ASSISTANT
        if not reason and not user:
            raise ActionRefused(REASON_REQUIRED)
        if tool.scope_of is not None:
            with self._session() as session:
                scope_id = tool.scope_of(session, inputs, scope_id)
        scope = self.instance.scopes.scope(scope_id)
        level = Level.ACT if user else self.level(tool, scope_id).level
        if level is Level.OFF:
            return Requested(OFF)
        if propose and not user:
            level = Level.SUGGEST
        if user and not tool.undoable:
            raise ActionRefused(f"{tool.name} cannot be undone, so it needs a proposal first")
        at = self._at(actor)
        state = State.PROPOSED if level is Level.SUGGEST else State.APPLIED
        new = NewAction(
            scope_id,
            tool.name,
            (tool.effect or Effect.INTERNAL).value,
            level.value,
            actor,
            dict(inputs),
            reason or "",
            tuple(call_ids),
            tuple(context_items),
            state,
            job_run_id=current_run.get(),
        )
        with self._session() as session:
            action_id = session.add_action(new, at)
            if state is State.PROPOSED:
                session.add_event(
                    at,
                    "action",
                    "action.proposed",
                    {"tool": tool.name_code, "area": scope.name, "action": action_id},
                    scope.name,
                )
                return Requested(State.PROPOSED.value, action_id)
            call = Call(tool.name, inputs, scope_id, actor, session, at)
            done = self._run(session, tool, action_id, call, reraise=user)
            session.add_event(
                at,
                "action",
                "action.applied",
                {"tool": tool.name_code, "area": scope.name, "action": action_id},
                scope.name,
            )
        if not user:
            self._after_decision(tool, scope_id)
        self._follow(tool, Call(tool.name, inputs, scope_id, actor, None, at), done)
        return done

    @staticmethod
    def _follow(tool: Tool, call: Call, done: Requested) -> None:
        """A tool's follow-up requests, once its applied run is committed (ARC-004)."""
        if tool.after is not None and done.state == State.APPLIED.value and done.result:
            tool.after(call, done.result)

    def _run(
        self, session: SqliteSession, tool: Tool, action_id: int, call: Call, reraise: bool
    ) -> Requested:
        """Run ``tool`` inside a savepoint: applied, or failed with nothing changed (ACT-002.b)."""
        savepoint = session.c.begin_nested()
        try:
            result = tool.run(call)
        except Exception as exc:
            savepoint.rollback()
            if reraise:
                raise
            error = str(exc) or type(exc).__name__
            session.finish_action(action_id, State.FAILED, None, error, None)
            return Requested(State.FAILED.value, action_id, None, error)
        savepoint.commit()
        item = result.get("item_id")
        session.finish_action(
            action_id, State.APPLIED, result, None, item if isinstance(item, int) else None
        )
        return Requested(State.APPLIED.value, action_id, result)

    # ── decisions (ACT-002, ACT-003, ACT-005, ACT-014) ──────────────────────
    @staticmethod
    def _not_open(action: Action) -> str:
        if action.state in (State.APPLIED, State.APPROVED, State.UNDONE):
            return ALREADY_APPLIED
        return ACTION_IS[action.state]

    def stale_reason(self, action: Action) -> str | None:
        tool = self.tools.get(action.tool)
        if tool is None or tool.still_applies is None or action.state is not State.PROPOSED:
            return None
        call = Call(tool.name, action.inputs, action.scope_id, action.actor, None, None)
        return tool.still_applies(call)

    def approve(
        self, by: str, action_id: int, inputs: Mapping[str, Any] | None = None
    ) -> Requested:
        """A user approves a proposal, maybe with edited inputs (ACT-003.a/b/d, AUT-005)."""
        action = self.action(action_id)
        if action.state is not State.PROPOSED:
            raise ActionRefused(self._not_open(action))
        tool = self.tool(action.tool)
        chosen = dict(action.inputs if inputs is None else inputs)
        edited = chosen != action.inputs
        if edited:
            tool.check(chosen)
        actor = f"user:{by}"
        at = self._at(actor)
        why = self.stale_reason(dataclasses.replace(action, inputs=chosen))
        if why is not None:
            with self._session() as session:
                if session.transition(action_id, State.PROPOSED, State.STALE, at):
                    session.set_action_error(action_id, why)
            raise ActionRefused(f"this proposal is stale: {why}")
        with self._session() as session:
            if not session.transition(action_id, State.PROPOSED, State.APPROVED, at):
                raise ActionRefused(ALREADY_APPLIED)
            if edited:
                session.edit_action(action_id, chosen)
            session.add_event(
                at,
                "action",
                "action.approved_edited" if edited else "action.approved",
                {"tool": tool.name_code, "action": action_id},
                str(action_id),
            )
            call = Call(tool.name, chosen, action.scope_id, actor, session, at)
            done = self._run(session, tool, action_id, call, reraise=False)
            outcome = Outcome.CORRECTED if edited else Outcome.APPROVED
            self._learn(session, action, outcome, at)
        self._after_decision(tool, action.scope_id)
        self._follow(tool, Call(tool.name, chosen, action.scope_id, ASSISTANT, None, at), done)
        return done

    def reject(self, by: str, action_id: int, note: str = "") -> None:
        """A user rejects a proposal, maybe with a note (ACT-003.c)."""
        action = self.action(action_id)
        if action.state not in (State.PROPOSED, State.STALE):
            raise ActionRefused(self._not_open(action))
        tool = self.tools.get(action.tool)
        at = self._at(f"user:{by}")
        with self._session() as session:
            if not session.transition(action_id, action.state, State.REJECTED, at):
                raise ActionRefused(self._not_open(self.action(action_id)))
            session.set_action_note(action_id, note.strip() or None)
            if tool is not None and tool.rejected is not None:
                tool.rejected(
                    Call(tool.name, action.inputs, action.scope_id, at.actor, session, at)
                )
            session.add_event(
                at,
                "action",
                "action.rejected",
                {"tool": self._code(action.tool), "action": action_id},
                str(action_id),
            )
            self._learn(session, action, Outcome.REJECTED, at)

    def dismiss(self, by: str, action_id: int) -> None:
        """A user says not now: the proposal goes, and nothing is learned from it (ACT-023)."""
        action = self.action(action_id)
        tool = self.tools.get(action.tool)
        at = self._at(f"user:{by}")
        with self._session() as session:
            if not session.transition(action_id, State.PROPOSED, State.DISMISSED, at):
                raise ActionRefused(self._not_open(self.action(action_id)))
            if tool is not None and tool.dismissed is not None:
                tool.dismissed(
                    Call(tool.name, action.inputs, action.scope_id, at.actor, session, at)
                )
            session.add_event(
                at,
                "action",
                "action.dismissed",
                {"tool": self._code(action.tool), "action": action_id},
                str(action_id),
            )

    def reopen(self, by: str, action_id: int) -> None:
        """A user takes back a rejection or a not now: the proposal waits again (BRF-011)."""
        action = self.action(action_id)
        if action.state not in (State.REJECTED, State.DISMISSED):
            raise ActionRefused(self._not_open(action))
        tool = self.tools.get(action.tool)
        at = self._at(f"user:{by}")
        with self._session() as session:
            if not session.transition(action_id, action.state, State.PROPOSED, at):
                raise ActionRefused(self._not_open(self.action(action_id)))
            if tool is not None and tool.reopened is not None:
                tool.reopened(
                    Call(tool.name, action.inputs, action.scope_id, at.actor, session, at)
                )

    def undo(self, by: str, action_id: int) -> None:
        """Run a tool's inverse with the action's result (ACT-005)."""
        action = self.action(action_id)
        tool = self.tool(action.tool)
        if not tool.undoable or tool.inverse is None:
            raise ActionRefused(f"{tool.name} cannot be undone")
        if action.state is not State.APPLIED:
            raise ActionRefused(ACTION_IS[action.state])
        actor = f"user:{by}"
        at = self._at(actor)
        error: str | None = None
        with self._session() as session:
            session.set_action_error(action_id, None)
            savepoint = session.c.begin_nested()
            try:
                tool.inverse(
                    Call(tool.name, action.inputs, action.scope_id, actor, session, at),
                    action.result or {},
                )
            except Exception as exc:
                savepoint.rollback()
                error = f"undo failed: {exc or type(exc).__name__}"
                session.set_action_error(action_id, error)
            else:
                savepoint.commit()
                if not session.mark_undone(action_id, at):
                    raise ActionRefused(ACTION_IS[self.action(action_id).state])
                session.add_event(
                    at,
                    "action",
                    "action.undone",
                    {"tool": tool.name_code, "action": action_id},
                    str(action_id),
                )
                self._learn(session, action, Outcome.UNDONE, at)
        if error is not None:
            raise ActionRefused(error)
        self._after_undo(tool, action.scope_id)

    def put_back(self, by: str, action_ids: Sequence[int]) -> None:
        """Undo a receipt line's actions, all of them or none (ACT-011, design D6).

        The inverses run in one savepoint. When one fails, the external effects already undone
        are applied again with their inputs and the savepoint is rolled back, so every action
        stays ``applied``; each carries the error.
        """
        actions = [self.action(i) for i in action_ids]
        for action in actions:
            tool = self.tool(action.tool)
            if not tool.undoable or tool.inverse is None:
                raise ActionRefused(f"{tool.name} cannot be undone")
            if action.state is not State.APPLIED:
                raise ActionRefused(ACTION_IS[action.state])
        actor = f"user:{by}"
        at = self._at(actor)
        error: str | None = None
        with self._session() as session:
            for action in actions:
                session.set_action_error(action.id, None)
            group = session.c.begin_nested()
            done: list[Action] = []
            try:
                for action in actions:
                    tool = self.tool(action.tool)
                    call = Call(tool.name, action.inputs, action.scope_id, actor, session, at)
                    if tool.inverse is not None:
                        tool.inverse(call, action.result or {})
                    done.append(action)
                    if not session.mark_undone(action.id, at):
                        raise ActionRefused(ACTION_IS[self.action(action.id).state])
            except Exception as exc:
                self._compensate(session, done, actor, at)
                group.rollback()
                error = f"{UNDO_FAILED}: {exc or type(exc).__name__}"
                for action in actions:
                    session.set_action_error(action.id, error)
            else:
                group.commit()
                for action in actions:
                    session.add_event(
                        at,
                        "action",
                        "action.undone",
                        {"tool": self._code(action.tool), "action": action.id},
                        str(action.id),
                    )
                    self._learn(session, action, Outcome.UNDONE, at)
        if error is not None:
            raise ActionRefused(error)
        for tool_name, scope_id in dict.fromkeys((a.tool, a.scope_id) for a in actions):
            self._after_undo(self.tool(tool_name), scope_id)

    def _compensate(
        self, session: SqliteSession, done: Sequence[Action], actor: str, at: Attribution
    ) -> None:
        """Apply external effects again whose inverse ran before a later one failed (D6)."""
        for action in reversed(done):
            tool = self.tool(action.tool)
            if tool.effect is not Effect.EXTERNAL_REVERSIBLE:
                continue
            try:
                tool.run(Call(tool.name, action.inputs, action.scope_id, actor, session, at))
            except Exception:
                log.exception("applying action %s again after a failed put back", action.id)

    def restore(self, by: str, action_ids: Sequence[int]) -> list[int]:
        """Undo a put back: apply the actions again with their inputs, as new actions by the
        user that name the ones they restore (ACT-012, design D7). All or none."""
        actions = [self.action(i) for i in action_ids]
        for action in actions:
            if action.state is not State.UNDONE:
                raise ActionRefused(ACTION_IS[action.state])
        actor = f"user:{by}"
        at = self._at(actor)
        for action in actions:
            tool = self.tool(action.tool)
            call = Call(tool.name, action.inputs, action.scope_id, actor, None, at)
            why = tool.still_applies(call) if tool.still_applies is not None else None
            if why is not None:
                with self._session() as session:
                    session.set_action_error(action.id, f"{GONE}: {why}")
                raise ActionRefused(GONE)
        made: list[int] = []
        error: str | None = None
        with self._session() as session:
            group = session.c.begin_nested()
            try:
                for action in actions:
                    tool = self.tool(action.tool)
                    new = NewAction(
                        action.scope_id,
                        tool.name,
                        action.effect,
                        Level.ACT.value,
                        actor,
                        dict(action.inputs),
                        f"{by} put it back again",
                        (),
                        (),
                        State.APPLIED,
                        restores=action.id,
                    )
                    action_id = session.add_action(new, at)
                    call = Call(tool.name, action.inputs, action.scope_id, actor, session, at)
                    self._run(session, tool, action_id, call, reraise=True)
                    made.append(action_id)
            except Exception as exc:
                group.rollback()
                error = f"{GONE}: {exc or type(exc).__name__}"
                for action in actions:
                    session.set_action_error(action.id, error)
            else:
                group.commit()
                for action, action_id in zip(actions, made, strict=True):
                    session.set_action_error(action.id, None)
                    session.add_event(
                        at,
                        "action",
                        "action.again",
                        {
                            "tool": self._code(action.tool),
                            "old": action.id,
                            "action": action_id,
                        },
                        str(action_id),
                    )
        if error is not None:
            raise ActionRefused(GONE)
        return made

    # ── proposals as questions on Today (ACT-008) ───────────────────────────
    def proposal_cards(self) -> list[ProposalCard]:
        """Every proposed action as a card: a question, or (irreversible) a card to open."""
        with self._session() as session:
            found = session.actions(states=[State.PROPOSED], limit=1000)
        cards: list[ProposalCard] = []
        for action in found:
            tool = self.tools.get(action.tool)
            if tool is None or tool.name == RAISE_TOOL:
                continue
            undoable = tool.undoable and not tool.always_ask
            kind = "question" if undoable else "do"
            cards.append(ProposalCard(action, tool.name_code, kind, undoable))
        return cards

    def answer_proposal(self, by: str, action_id: int, yes: bool) -> Requested | None:
        """The yes or no on a question card: ACT-003's approve or reject (ACT-008.a/c). A card of
        an action that cannot be undone has no answers; it is opened and approved there."""
        action = self.action(action_id)
        tool = self.tool(action.tool)
        if yes and not tool.undoable:
            raise ActionRefused("this action cannot be undone, so open it to approve it")
        if yes:
            return self.approve(by, action_id)
        self.reject(by, action_id)
        return None

    def _learn(
        self,
        session: SqliteSession,
        action: Action,
        outcome: Outcome,
        at: Attribution,
    ) -> None:
        """An episode for a decision on the assistant's action (ACT-014), on the item it made or was
        asked for, so decisions about one mail count as one thing (MEM-016)."""
        if action.actor != ASSISTANT:
            return
        about = action.context_items
        item_id = about[0] if action.item_id is None and len(about) == 1 else action.item_id
        session.add_episode(
            action.scope_id,
            item_id,
            f"action {action.id}: {self._code(action.tool)} "
            f"{json.dumps(self.describe(action), ensure_ascii=False, sort_keys=True)}",
            action.reason,
            outcome,
            at,
        )

    # ── more and less autonomy (AUT-006, AUT-007) ───────────────────────────
    def _last_change(self, tool: str, scope_id: int) -> datetime | None:
        """When the level of ``tool`` in ``scope_id`` last changed or a raise was decided."""
        with self._session() as session:
            times = [r.set_at for r in session.autonomy(tool) if r.scope_id == scope_id]
            raises = session.actions(scope_ids=[scope_id], tool=RAISE_TOOL, limit=500)
        times += [_when(a) for a in raises if a.inputs.get("tool") == tool and a.decided_at]
        counted = self._counted_from(tool)
        if counted is not None:
            times.append(counted)
        return max(times, default=None)

    def _recent(self, tool: str, scope_id: int) -> list[Action]:
        since = self._last_change(tool, scope_id)
        with self._session() as session:
            found = session.actions(scope_ids=[scope_id], tool=tool, actor=ASSISTANT, limit=1000)
        return [a for a in found if since is None or _when(a) > since]

    def pending_raise(self, tool: str, scope_id: int) -> Action | None:
        with self._session() as session:
            found = session.actions(
                scope_ids=[scope_id], tool=RAISE_TOOL, states=[State.PROPOSED], limit=500
            )
        return next((a for a in found if a.inputs.get("tool") == tool), None)

    def _after_decision(self, tool: Tool, scope_id: int) -> None:
        """Offer to do a kind on its own after N approvals in a row (AUT-006); a tool that is not
        a kind proposes one step more in its scope."""
        if not tool.acting or tool.name == RAISE_TOOL:
            return
        if tool.kind_of_action:
            self._offer(tool)
            return
        up = raised(tool, self.level(tool, scope_id).level)
        if up is None or self.pending_raise(tool.name, scope_id) is not None:
            return
        n = self.number(RAISE_AFTER)
        kept = [k for k in (_kept(a) for a in self._recent(tool.name, scope_id)) if k is not None]
        if not all_kept(kept, n):
            return
        self.request(
            RAISE_TOOL,
            scope_id,
            {"tool": tool.name, "level": up.value},
            _ALL_KEPT.get(self.instance.language(), _ALL_KEPT["en"]).format(n=n),
        )

    def _offer(self, tool: Tool) -> None:
        """Offer, in What I may do only, to do a kind at ``ask`` on its own (AUT-006)."""
        row = self.kind(tool)
        if tool.locked or row.level is not KindLevel.ASK or row.offered:
            return
        since = self._counted_from(tool.name)
        with self._session() as session:
            found = session.actions(tool=tool.name, actor=ASSISTANT, limit=1000)
        asked = [
            a
            for a in found
            if a.level == Level.SUGGEST.value
            and a.state not in (State.PROPOSED, State.DISMISSED)
            and (since is None or _when(a) > since)
        ]
        asked.sort(key=_when, reverse=True)
        n = self.number(RAISE_AFTER)
        if not all_kept([_kept(a) is True for a in asked], n):
            return
        at = self._at(ASSISTANT)
        with self._session() as session:
            session.set_setting(_key("offer", tool.name), "1", at)

    def _step_down(self, tool: Tool, scope_id: int) -> None:
        """Lower a kind to ``ask`` where its level came from after U put backs (AUT-007)."""
        found = self.level(tool, scope_id)
        if found.level not in (Level.ACT_WITH_UNDO, Level.ACT):
            return
        own = [
            a
            for a in self._recent(tool.name, scope_id)
            if a.state in (State.APPLIED, State.UNDONE) and a.decided_by is None
        ]
        undos = self.number(UNDO_COUNT)
        if not too_many_undos(
            [a.state is State.UNDONE for a in own], undos, self.number(UNDO_WINDOW)
        ):
            return
        at = self._at(ASSISTANT)
        with self._session() as session:
            if found.set_here:
                area = self.instance.scopes.scope(scope_id)
                session.set_autonomy(scope_id, tool.name, Level.SUGGEST.value, at)
                facts = {"tool": tool.name_code, "area": area.name, "undos": undos}
                code = "autonomy.stepped_down_area"
                session.add_event(at, STEPPED_DOWN, code, facts, f"{tool.name}@{area.id}")
            else:
                self._write_kind(session, tool, KindLevel.ASK, at)
                session.set_setting(_key("down", tool.name), "1", at)
                facts = {"tool": tool.name_code, "undos": undos}
                session.add_event(at, STEPPED_DOWN, "autonomy.stepped_down", facts, tool.name)

    def _after_undo(self, tool: Tool, scope_id: int) -> None:
        """Step one level down after U undos among the last W applied actions (AUT-007)."""
        if tool.kind_of_action:
            self._step_down(tool, scope_id)
            return
        current = self.level(tool, scope_id).level
        down = lowered(current)
        if down is None:
            return
        applied = [
            a for a in self._recent(tool.name, scope_id) if a.state in (State.APPLIED, State.UNDONE)
        ]
        undos = self.number(UNDO_COUNT)
        if not too_many_undos(
            [a.state is State.UNDONE for a in applied], undos, self.number(UNDO_WINDOW)
        ):
            return
        scope = self.instance.scopes.scope(scope_id)
        at = self._at(ASSISTANT)
        with self._session() as session:
            session.set_autonomy(scope_id, tool.name, down.value, at)
            session.add_event(
                at,
                "autonomy",
                "autonomy.lowered",
                {
                    "tool": tool.name_code,
                    "area": scope.name,
                    "old_level": current.value,
                    "level": down.value,
                    "undos": undos,
                },
                scope.name,
            )

    def _raise_tool(self) -> Tool:
        def run(call: Call) -> dict[str, Any]:
            tool = self.tool(str(call.inputs["tool"]))
            level = Level(str(call.inputs["level"]))
            if level not in allowed_levels(tool):
                raise ActionRefused(NEEDS_APPROVAL)
            session: SqliteSession = call.session
            before = next(
                (r.level for r in session.autonomy(tool.name) if r.scope_id == call.scope_id), None
            )
            session.set_autonomy(call.scope_id, tool.name, level.value, call.at)
            scope = session.get_scope(call.scope_id)
            name = scope.name if scope else "?"
            session.add_event(
                call.at,
                "autonomy",
                "autonomy.raised",
                {"tool": tool.name_code, "area": name, "level": level.value},
                name,
            )
            return {"tool": tool.name, "before": before}

        def inverse(call: Call, result: Mapping[str, Any]) -> None:
            session: SqliteSession = call.session
            before = result.get("before")
            session.set_autonomy(
                call.scope_id, str(result["tool"]), None if before is None else str(before), call.at
            )

        def describe(call: Call) -> dict[str, str]:
            return {
                "tool": self._code(str(call.inputs["tool"])),
                "level": str(call.inputs["level"]),
            }

        levels = [lv.value for lv in Level if lv is not Level.OFF]
        return Tool(
            RAISE_TOOL,
            "Raises a tool's autonomy level in a scope by one step.",
            {
                "type": "object",
                "properties": {
                    "tool": {"type": "string", "minLength": 1},
                    "level": {"enum": levels},
                },
                "required": ["tool", "level"],
                "additionalProperties": False,
            },
            Kind.ACT,
            run,
            effect=Effect.INTERNAL,
            default_level=Level.SUGGEST,
            inverse=inverse,
            describe=describe,
            always_ask=True,
        )

    # ── action views (ACT-003, ACT-005) ─────────────────────────────────────
    def views(self, actions: list[Action]) -> list[ActionView]:
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        out: list[ActionView] = []
        for a in actions:
            tool = self.tools.get(a.tool)
            undoable = tool is not None and tool.undoable and a.state is State.APPLIED
            out.append(
                ActionView(
                    a, names.get(a.scope_id, "?"), undoable, self._code(a.tool), self.describe(a)
                )
            )
        return out


_ALL_KEPT = {
    "en": "You kept the last {n} times I did this.",
    "nl": "De laatste {n} keer dat ik dit deed, liet je het zo.",
}
"""The reason on a proposal to do more on its own (AUT-006), in the person's language."""

__all__ = [
    "ActionRefused",
    "AssistantService",
    "InvalidInput",
    "KindRow",
    "ProposalCard",
    "Requested",
]
