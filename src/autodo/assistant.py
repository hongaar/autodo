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
    Level,
    Tool,
    ToolRegistry,
    all_kept,
    allowed_levels,
    effective_level,
    lowered,
    raised,
    too_many_undos,
)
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
    State.UNDONE: "this action is undone",
    State.STALE: "this action is stale",
}
"""Why an action can't be decided or undone, one sentence per state, so each has its own Dutch
text (#157)."""
OFF = "off"
AGREE, DISAGREE = "agree", "disagree"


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
    """``default``, ``set here`` or the name of the ancestor whose setting applies (AUT-003)."""
    own: Level | None
    allowed: tuple[Level, ...]


@dataclass(frozen=True, slots=True)
class ActionView:
    action: Action
    scope: str
    undoable: bool
    description: str


def _when(action: Action) -> datetime:
    return action.decided_at or action.created_at


def _kept(action: Action) -> bool | None:
    """Whether an action counts as kept for AUT-006; ``None`` while it is undecided."""
    if action.state is State.PROPOSED:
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
        if instance.options.builtin_modules:
            self.declare(instance.mail.module())
            self.declare(instance.todos.module())
            self.declare(instance.archive.module())
            self.declare(instance.ledger.module())
            self.declare(instance.reconciliation.module())
            self.declare(instance.net_worth.module())
            self.declare(instance.vat.module())
            self.declare(instance.inbox.module())
            instance.tuning.register("mail.triage", instance.mail.sorter())
            instance.tuning.register("mail.extract_actions", instance.mail.todo_sorter())
            instance.todos.listen(instance.mail.todo_changed)
            instance.ledger.listen(instance.reconciliation.after_import)
            instance.archive.listen(instance.reconciliation.after_filing)
            instance.archive.listen(instance.vat.after_filing)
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
            session.add_event(at, "setting", f"{by} set “{setting.label}” to {value}")

    def describe(self, action: Action) -> str:
        tool = self.tools.get(action.tool)
        if tool is not None and tool.describe is not None:
            call = Call(tool.name, action.inputs, action.scope_id, action.actor, None, None)
            try:
                return tool.describe(call)
            except Exception:
                log.debug("describing action %s failed", action.id)
        return f"{action.tool} {json.dumps(action.inputs, sort_keys=True)}"

    # ── autonomy (AUT-003) ──────────────────────────────────────────────────
    def _settings(self, tool: str) -> dict[int, Level]:
        with self._session() as session:
            rows = session.autonomy(tool)
        return {r.scope_id: Level(r.level) for r in rows if r.level is not None}

    def level(self, tool: Tool, scope_id: int) -> EffectiveLevel:
        return effective_level(tool, self.instance.scopes.path(scope_id), self._settings(tool.name))

    def levels(self, scope_id: int) -> list[LevelRow]:
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        rows: list[LevelRow] = []
        for tool in self.tools.acting():
            settings = self._settings(tool.name)
            found = effective_level(tool, self.instance.scopes.path(scope_id), settings)
            if found.from_scope is None:
                origin = "default"
            elif found.from_scope == scope_id:
                origin = "set here"
            else:
                origin = names.get(found.from_scope, "?")
            rows.append(
                LevelRow(tool, found.level, origin, settings.get(scope_id), allowed_levels(tool))
            )
        return rows

    def set_level(self, by: str, scope_id: int, tool_name: str, level: str) -> None:
        """Set or (with ``""``) clear a tool's level on a scope, audited (AUT-003)."""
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
        what = chosen.value if chosen else "inherit"
        with self._session() as session:
            session.set_autonomy(scope_id, tool.name, chosen.value if chosen else None, at)
            session.add_event(
                at,
                "autonomy",
                f"{by} set {tool.name} in {scope.name} from "
                f"{old.value if old else 'inherited'} to {what}",
                scope.name,
            )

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
            reason or f"{actor.removeprefix('user:')} did it",
            tuple(call_ids),
            tuple(context_items),
            state,
        )
        with self._session() as session:
            action_id = session.add_action(new, at)
            if state is State.PROPOSED:
                session.add_event(
                    at, "action", f"the assistant proposed {tool.name} in {scope.name}", scope.name
                )
                return Requested(State.PROPOSED.value, action_id)
            call = Call(tool.name, inputs, scope_id, actor, session, at)
            done = self._run(session, tool, action_id, call, reraise=user)
            who = actor.removeprefix("user:") if user else "the assistant"
            session.add_event(
                at, "action", f"{who} applied {tool.name} in {scope.name}", scope.name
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

    # ── decisions (ACT-002, ACT-003, ACT-005, ACT-007) ──────────────────────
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
            how = " with edits" if edited else ""
            session.add_event(
                at, "action", f"{by} approved action {action_id} ({tool.name}){how}", str(action_id)
            )
            call = Call(tool.name, chosen, action.scope_id, actor, session, at)
            done = self._run(session, tool, action_id, call, reraise=False)
            outcome = Outcome.CORRECTED if edited else Outcome.APPROVED
            self._learn(session, action, outcome, by, at, chosen if edited else None)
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
            session.add_event(at, "action", f"{by} rejected action {action_id}", str(action_id))
            self._learn(session, action, Outcome.REJECTED, by, at)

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
                session.add_event(at, "action", f"{by} undid action {action_id}", str(action_id))
                self._learn(session, action, Outcome.UNDONE, by, at)
        if error is not None:
            raise ActionRefused(error)
        self._after_undo(tool, action.scope_id)

    def _learn(
        self,
        session: SqliteSession,
        action: Action,
        outcome: Outcome,
        by: str,
        at: Attribution,
        corrected: Mapping[str, Any] | None = None,
    ) -> None:
        """An episode and model feedback for a decision on the assistant's action (ACT-007)."""
        if action.actor != ASSISTANT:
            return
        session.add_episode(
            action.scope_id,
            action.item_id,
            f"action {action.id}: {self.describe(action)}",
            action.reason,
            outcome,
            at,
        )
        verdict = AGREE if outcome is Outcome.APPROVED else DISAGREE
        for call_id in action.call_ids:
            session.set_feedback(call_id, by, verdict, at.at)
            if corrected is not None:
                self.instance.llm.keep_case(session, call_id, dict(corrected), at.at)

    # ── more and less autonomy (AUT-006, AUT-007) ───────────────────────────
    def _last_change(self, tool: str, scope_id: int) -> datetime | None:
        """When the level of ``tool`` in ``scope_id`` last changed or a raise was decided."""
        with self._session() as session:
            times = [r.set_at for r in session.autonomy(tool) if r.scope_id == scope_id]
            raises = session.actions(scope_ids=[scope_id], tool=RAISE_TOOL, limit=500)
        times += [_when(a) for a in raises if a.inputs.get("tool") == tool and a.decided_at]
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
        """Propose one step more autonomy after N kept actions in a row (AUT-006)."""
        if not tool.acting or tool.name == RAISE_TOOL:
            return
        up = raised(tool, self.level(tool, scope_id).level)
        if up is None or self.pending_raise(tool.name, scope_id) is not None:
            return
        n = self.number(RAISE_AFTER)
        kept = [k for k in (_kept(a) for a in self._recent(tool.name, scope_id)) if k is not None]
        if not all_kept(kept, n):
            return
        scope = self.instance.scopes.scope(scope_id)
        self.request(
            RAISE_TOOL,
            scope_id,
            {"tool": tool.name, "level": up.value},
            f"The last {n} actions of {tool.name} in {scope.name} were all kept.",
        )

    def _after_undo(self, tool: Tool, scope_id: int) -> None:
        """Step one level down after U undos among the last W applied actions (AUT-007)."""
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
                f"the assistant lowered {tool.name} in {scope.name} from {current.value} to "
                f"{down.value} after {undos} undos",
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
                f"{call.actor.removeprefix('user:')} raised {tool.name} in {name} to {level.value}",
                name,
            )
            return {"tool": tool.name, "before": before}

        def inverse(call: Call, result: Mapping[str, Any]) -> None:
            session: SqliteSession = call.session
            before = result.get("before")
            session.set_autonomy(
                call.scope_id, str(result["tool"]), None if before is None else str(before), call.at
            )

        def describe(call: Call) -> str:
            return f"raise {call.inputs['tool']} to {call.inputs['level']}"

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

    # ── pages (ACT-003, ACT-004, ACT-006) ───────────────────────────────────
    def views(self, actions: list[Action]) -> list[ActionView]:
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        out: list[ActionView] = []
        for a in actions:
            tool = self.tools.get(a.tool)
            undoable = tool is not None and tool.undoable and a.state is State.APPLIED
            out.append(ActionView(a, names.get(a.scope_id, "?"), undoable, self.describe(a)))
        return out

    def scope_ids(self, scope_id: int | None, descendants: bool) -> list[int] | None:
        if scope_id is None:
            return None
        from autodo.core.scopes import tree

        if not descendants:
            return [scope_id]
        return tree.descendants(scope_id, tree.parents(self.instance.scopes.scopes()))

    def list_actions(
        self,
        scope_id: int | None = None,
        descendants: bool = False,
        tool: str | None = None,
        states: list[State] | None = None,
        page: int = 0,
        size: int = 50,
    ) -> tuple[list[ActionView], int]:
        ids = self.scope_ids(scope_id, descendants)
        with self._session() as session:
            found = session.actions(
                scope_ids=ids, tool=tool or None, states=states, offset=page * size, limit=size
            )
            total = session.count_actions(scope_ids=ids, tool=tool or None, states=states)
        return self.views(found), total

    def waiting_count(self) -> int:
        """Proposals waiting for a user, for the sidebar's `Waiting for you` (UIX-002)."""
        with self._session() as session:
            return session.count_actions(
                scope_ids=None, tool=None, states=[State.PROPOSED, State.STALE]
            )


__all__ = ["ActionRefused", "AssistantService", "InvalidInput", "Requested"]
