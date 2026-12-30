"""What happened to an item, newest first (ACT-015 to ACT-017).

A query over what autodo already keeps: the item, the item it was made from, its triage, the items
made from it, the action log and the audit events about it. No log of its own. Steps are data and
codes; the frontend writes the sentences (ADR 0018).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from autodo.core import tuning as tu
from autodo.core.archive.fields import FILE, FILED_FROM
from autodo.core.archive.folders import Tree
from autodo.core.ledger.fetches import SOURCE_PREFIX as BANK
from autodo.core.mail import triage as tr
from autodo.core.reconciliation import PAYS
from autodo.core.todos.rules import FOLLOWS_UP
from autodo.ledger import TRANSACTION_KIND
from autodo.ports.assistant import ASSISTANT, Action, State
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession as Session
    from autodo.instance import Instance
    from autodo.ports.scopes import Item
    from autodo.ports.store import AuditEvent

AUTODO = "autodo"
MADE_FROM = (FOLLOWS_UP, FILED_FROM, PAYS)
"""Link types that say one item was made from, or goes with, another."""
TRIAGE = "mail.triage"
EXAMPLE_DAYS = 180
"""How far back a triage request's examples go (TUN-005)."""
EVENTS = 500
CAN, DONE, NEVER = "can", "done", "never"

ITEM_CODES = frozenset(
    {
        "document.fields",
        "document.moved",
        "mail.back_in_inbox",
        "mail.category",
        "mail.left_inbox",
        "mail.put_away",
        "mail.taken_back",
        "mail.wait_taken_back",
        "todo.added",
        "todo.changed",
        "todo.dismissed",
        "todo.done",
        "todo.later",
        "todo.later_undone",
        "todo.next",
        "todo.next_undone",
        "todo.open",
        "todo.steps",
        "item.moved",
    }
)
"""Audit codes whose subject is the item's id: a user's presses on it (USR-006)."""


@dataclass(frozen=True, slots=True)
class Step:
    id: str
    at: datetime
    who: str
    """``autodo``, or the name of the user who did it."""
    code: str
    """``came``, ``from``, ``triaged``, ``made``, ``action`` or an audit code."""
    facts: dict[str, str] = field(default_factory=dict[str, str])
    reason: str = ""
    learned: int = 0
    """How many of a user's corrections taught autodo this step (ACT-016); 0 when none."""
    how: str | None = None
    """For an action: ``own`` or ``asked``."""
    undo: str = NEVER
    """For an action: ``can`` (Put it back), ``done`` (put back) or ``never``."""
    action: int | None = None
    """The action a Put it back on this step undoes."""


def who(actor: str) -> str:
    """The name shown for an actor: a user's name, or autodo for the assistant and its jobs."""
    return actor.removeprefix("user:") if actor.startswith("user:") else AUTODO


class History:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    def steps(self, item_id: int) -> list[Step]:
        """The item's steps, newest first (ACT-015)."""
        with self.instance.store.session() as session:
            item = session.get_item(item_id)
            if item is None or item.deleted_at is not None:
                raise ActionRefused("there is no such item")
            scope = session.get_scope(item.scope_id)
            actions = self._actions(session, item_id, item.kind)
            again = {a.restores: a for a in actions if a.restores is not None}
            events = session.list_events(0, EVENTS, subject=str(item_id), codes=ITEM_CODES)
            steps = [*self._links(session, item_id), *self._triage(session, item, events)]
            shown = {a.id: s for a in actions if (s := self._action(session, a, again)) is not None}
            steps += shown.values()
            steps += [
                Step(
                    f"e{e.id}", e.at, who(e.actor), e.code, {k: str(v) for k, v in e.facts.items()}
                )
                for e in events
            ]
            triage = session.triage(item_id)
            answered = any(e.code == "mail.category" for e in events)
            said = {triage.reason} if answered and triage and triage.reason else set[str]()
            # A user added the paper, so its filing is no step of autodo: the first step names it.
            filing = next((a for a in actions if a.tool == FILE and a.actor != ASSISTANT), None)
            placed = self._named(session, filing) if filing else {}
            why = filing.reason if filing else ""
        made = any(
            a.id in shown and a.item_id == item_id and a.tool.endswith(".create") for a in actions
        )
        if not made:
            moved = [e for e in events if e.code == "item.moved"]
            area = str(moved[-1].facts["old"]) if moved else scope.name if scope else ""
            facts = {"kind": item.kind, "area": area, **placed}
            by = who(item.created_by)
            if item.kind == TRANSACTION_KIND:  # autodo reads the bank, whoever asked it to
                by, facts["by"] = AUTODO, "bank" if item.source.startswith(BANK) else "file"
            steps.append(Step(f"i{item_id}", item.created_at, by, "came", facts, why))
        return _said_once(sorted(steps, key=_order, reverse=True), said)

    def _actions(self, session: Session, item_id: int, kind: str) -> list[Action]:
        found = {a.id: a for a in session.actions(item_id=item_id, limit=EVENTS)}
        if kind == "mail":
            for action_id in session.mail_action_ids(item_id):
                if action_id not in found and (a := session.get_action(action_id)) is not None:
                    found[a.id] = a
        return list(found.values())

    def _action(self, session: Session, action: Action, again: dict[int, Action]) -> Step | None:
        """autodo's action as a step, as the receipt has it (ACT-009, ACT-017)."""
        tool = self.instance.assistant.tools.get(action.tool)
        if tool is None or not tool.kind_of_action or action.actor != ASSISTANT:
            return None
        if action.restores is not None or action.state not in (State.APPLIED, State.UNDONE):
            return None
        current = _current(action, again)
        undo = NEVER if not tool.undoable else CAN if current.state is State.APPLIED else DONE
        return Step(
            f"a{action.id}",
            action.decided_at or action.created_at,
            AUTODO,
            "action",
            {"name": tool.name_code, **self._named(session, action)},
            action.reason,
            how="asked" if action.decided_by is not None else "own",
            undo=undo,
            action=action.id,
        )

    def _named(self, session: Session, action: Action) -> dict[str, str]:
        """What the action's sentence names: the label, or the folder it put the item in."""
        result = action.result or {}
        if action.tool == tr.LABEL:
            return {"label": str(action.inputs["label"])}
        if action.tool == tr.MOVE and result.get("to"):
            return {"folder": str(result["to"])}
        if "folder_id" in result:
            names = self.instance.archive.subject_names(session)
            tree = Tree(session.folders(action.scope_id), names)
            folder = result["folder_id"]
            return {"folder": tree.path(folder)} if folder is None or folder in tree.folders else {}
        return {}

    def _links(self, session: Session, item_id: int) -> list[Step]:
        steps: list[Step] = []
        for link in session.links_of(item_id):
            if link.type not in MADE_FROM:
                continue
            outgoing = link.from_item == item_id
            other = session.get_item(link.to_item if outgoing else link.from_item)
            if other is None or other.deleted_at is not None:
                continue
            facts = {
                "kind": other.kind,
                "title": other.title,
                "item": str(other.id),
                "link": link.type,
            }
            code = "from" if outgoing else "made"
            steps.append(Step(f"l{link.id}", link.created_at, who(link.created_by), code, facts))
        return steps

    def _triage(self, session: Session, item: Item, events: list[AuditEvent]) -> list[Step]:
        """What autodo decided by itself: a user's answer since then is a step of its own."""
        triage = session.triage(item.id)
        if triage is None or triage.triaged_at is None:
            return []
        answers = [e for e in events if e.code == "mail.category"]
        category = triage.category or tr.REVIEW
        reason, at = triage.reason or "", triage.triaged_at
        if answers:
            first = answers[-1]
            category, reason = str(first.facts["old"]), str(first.facts.get("reason", ""))
            tries = session.attempts_for([triage.call_id]) if triage.call_id else []
            at = tries[-1].at if tries else item.created_at
        mail = session.get_mail(item.id)
        sender = tu.address(mail.sender) if mail is not None else ""
        since = at - timedelta(days=EXAMPLE_DAYS)
        learned = sum(
            1
            for e in session.examples([item.scope_id], TRIAGE)
            if sender and e.sender == sender and e.item_id != item.id
            if since <= e.created_at <= at
        )
        facts = {"category": category}
        return [Step(f"t{item.id}", at, AUTODO, "triaged", facts, reason, learned)]

    # ── Put it back, and back again (ACT-017) ───────────────────────────────
    def put_back(self, by: str, item_id: int, action_id: int) -> None:
        step = self._step(item_id, action_id)
        if step.undo != CAN:
            raise ActionRefused("there is nothing to put back")
        self.instance.assistant.put_back(by, [self._holder(item_id, action_id)])

    def undo(self, by: str, item_id: int, action_id: int) -> None:
        step = self._step(item_id, action_id)
        if step.undo != DONE:
            raise ActionRefused("this step is not put back")
        self.instance.assistant.restore(by, [self._holder(item_id, action_id)])

    def _holder(self, item_id: int, action_id: int) -> int:
        """The id of the action that holds the step's effect now."""
        with self.instance.store.session() as session:
            item = session.get_item(item_id)
            actions = self._actions(session, item_id, item.kind if item else "")
        again = {a.restores: a for a in actions if a.restores is not None}
        return _current(next(a for a in actions if a.id == action_id), again).id

    def _step(self, item_id: int, action_id: int) -> Step:
        found = next((s for s in self.steps(item_id) if s.action == action_id), None)
        if found is None:
            raise ActionRefused("there is no such step")
        return found


ORDER = {"came": 0, "from": 1, "triaged": 2, "made": 3}
"""Steps at the same moment come in the order they happen: in, triaged, then the rest."""


def _order(step: Step) -> tuple[datetime, int, int]:
    return (step.at, ORDER.get(step.code, 4), int(step.id[1:]))


def _said_once(steps: list[Step], said: set[str]) -> list[Step]:
    """Each reason on the oldest step that gives it, and none that ``said`` has: what a user's own
    answer says (ACT-019)."""
    found: list[Step] = []
    for step in reversed(steps):
        found.append(replace(step, reason="") if step.reason in said else step)
        said.add(step.reason)
    return found[::-1]


def _current(action: Action, again: dict[int, Action]) -> Action:
    """The action that holds its effect now: itself, or the newest that applied it again."""
    while action.id in again:
        action = again[action.id]
    return action
