"""Subscriptions on an instance: found in payments, joined by contracts, their dates as deadlines,
one todo when new, one question per price rise, and a user's answers (finance/subscriptions).

Finding is deterministic (SUB-002): no model is called. Every change goes through an internal
acting tool, so it is in the action log and can be undone (ACT-005). Nothing here reaches a bank, an
account or a counterparty (SUB-010, P3): autodo can only look.
"""

from __future__ import annotations

from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.archive.fields import CONTRACT
from autodo.core.assistant.links import CONFIRMED, LinkType
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.scopes.modules import Module
from autodo.core.subscriptions import (
    ACTIVE,
    ANSWERS,
    DISMISSED,
    KEYS,
    KIND,
    MODULE,
    PAPER,
    STOPPED,
    USER,
    Payment,
    clean_name,
    deadline,
    find,
    group_key,
    per_month,
    went_up,
)
from autodo.core.todos.rules import CREATE
from autodo.find import amount_text
from autodo.ports.assistant import ASSISTANT
from autodo.ports.subscriptions import Subscription
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.ledger import Transaction
    from autodo.ports.store import Attribution

DESCRIPTION = "Subscriptions: what comes back every month, quarter or year, found in payments."
FIND = "subscription.find"
DISMISS = "subscription.dismiss"
STOP = "subscription.stop"
DATES = "subscription.set_dates"
ANSWER_TOOLS = (DISMISS, STOP, DATES)
SOURCE = "subscriptions"
FACT_KIND = "fact"
CONTRACT_OF = "contract_of"
NEW_TODO = "New subscription: {name}. Keep it?"
PERIODS = {"month": "month", "quarter": "quarter", "year": "year"}
NO_SUCH = "there is no such subscription"
REQUESTED = ("applied", "proposed")


def _dump(sub: Subscription) -> dict[str, Any]:
    raw = asdict(sub)
    return {k: v.isoformat() if isinstance(v, date) else v for k, v in raw.items()}


def _load(raw: Mapping[str, Any]) -> Subscription:
    values: dict[str, Any] = dict(raw)
    for key in ("first_paid", "last_paid", "renews_on", "cancel_by"):
        if values.get(key):
            values[key] = date.fromisoformat(str(values[key]))
    return Subscription(**values)


def _day(value: object) -> date | None:
    text = str(value or "").strip()
    return date.fromisoformat(text) if text else None


def _empty_facts() -> dict[str, list[int]]:
    return {"made": [], "replaced": [], "deleted": []}


class SubscriptionService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def module(self) -> Module:
        contract = LinkType(
            CONTRACT_OF,
            "The contract sets the terms of the subscription.",
            ("document",),
            (KIND,),
            module=MODULE,
        )
        return Module(
            MODULE,
            DESCRIPTION,
            tools=(self._find_tool(), *self._answer_tools()),
            keys=KEYS,
            link_types=(contract,),
        )

    # ── reading (SUB-008, SUB-009) ──────────────────────────────────────────
    def listed(self, scope_ids: list[int] | None = None) -> list[Subscription]:
        """The active subscriptions in view, the dearest per month first."""
        with self._session() as session:
            found = [s for s in session.subscriptions(scope_ids) if s.state == ACTIVE]
        return sorted(found, key=lambda s: (-per_month(s.minor, s.cadence), s.name, s.item_id))

    def get(self, item_id: int) -> Subscription:
        with self._session() as session:
            found = session.subscription(item_id)
        if found is None:
            raise ActionRefused(NO_SUCH)
        return found

    def payments(self, sub: Subscription) -> list[Transaction]:
        """The payments of its group, newest first."""
        with self._session() as session:
            txs = session.bank_transactions(sub.account_id)
        return [
            t
            for t in txs
            if t.amount_minor < 0
            and t.currency == sub.currency
            and group_key(t.counterparty, t.counterparty_iban) == sub.key
        ]

    def cadence_of(self, transaction: Transaction) -> str | None:
        """How often a payment comes back, when it is one of an active subscription's (SUB-008)."""
        if transaction.amount_minor >= 0:
            return None
        key = group_key(transaction.counterparty, transaction.counterparty_iban)
        if key is None:
            return None
        with self._session() as session:
            found = session.subscription_by_key(transaction.account_id, key)
        if found is None or found.state != ACTIVE or found.currency != transaction.currency:
            return None
        return found.cadence

    def contracts(self, sub: Subscription) -> list[int]:
        """The papers that set its terms (SUB-003)."""
        with self._session() as session:
            return [
                link.from_item
                for link in session.links_of(sub.item_id)
                if link.type == CONTRACT_OF and link.to_item == sub.item_id
            ]

    # ── finding (SUB-002) ───────────────────────────────────────────────────
    @staticmethod
    def _outgoing(session: SqliteSession, account_id: int) -> list[Payment]:
        return [
            Payment(
                t.item_id,
                t.booked,
                -t.amount_minor,
                t.currency,
                t.counterparty or "",
                t.counterparty_iban,
            )
            for t in session.bank_transactions(account_id)
            if t.amount_minor < 0
        ]

    def _changes(self, session: SqliteSession, account_id: int) -> list[Subscription | None]:
        """What finding would change in an account: a new or an updated subscription each."""
        account = session.bank_account(account_id)
        if account is None:
            return []
        changes: list[Subscription | None] = []
        for found in find(self._outgoing(session, account_id)):
            old = session.subscription_by_key(account_id, found.key)
            if old is None:
                changes.append(None)
                continue
            if old.state == DISMISSED:
                continue
            state = ACTIVE if old.state == ACTIVE or found.last > old.last_paid else old.state
            new = old.changed(
                name=found.name,
                cadence=found.cadence,
                minor=found.minor,
                previous=found.previous,
                last_paid=found.last,
                state=state,
            )
            if new != old:
                changes.append(new)
        return changes

    def after_import(self, added: list[int]) -> None:
        """Look again at the accounts an import added payments to (SUB-002)."""
        with self._session() as session:
            accounts = sorted(
                {found[0].account_id for i in added if (found := session.bank_transaction(i))}
            )
        self._find(accounts, "an imported statement has payments that come back")
        self._follow_up()

    def check(self) -> str:
        """The daily look over every account, then the follow-ups (SUB-002, SUB-005, SUB-006)."""
        with self._session() as session:
            accounts = [a.id for a in session.bank_accounts()]
        found = self._find(accounts, "payments that come back, in the daily look")
        asked = self._follow_up()
        return f"{found} subscription finds, {asked} follow-ups"

    def _find(self, account_ids: Sequence[int], reason: str) -> int:
        by_scope: dict[int, list[int]] = {}
        with self._session() as session:
            for account_id in account_ids:
                account = session.bank_account(account_id)
                if account is not None and self._changes(session, account_id):
                    by_scope.setdefault(account.scope_id, []).append(account_id)
        for scope_id, ids in sorted(by_scope.items()):
            self.instance.assistant.request(FIND, scope_id, {"accounts": ids}, reason)
        return len(by_scope)

    def _run_find(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        made: list[int] = []
        changed: list[dict[str, Any]] = []
        facts = _empty_facts()
        for account_id in [int(a) for a in call.inputs.get("accounts", [])]:
            account = session.bank_account(account_id)
            if account is None or account.scope_id != call.scope_id:
                continue
            for found in find(self._outgoing(session, account_id)):
                old = session.subscription_by_key(account_id, found.key)
                if old is None:
                    item = session.add_item(
                        call.scope_id, KIND, found.name, SOURCE, call.actor, call.at
                    )
                    new = Subscription(
                        item,
                        call.scope_id,
                        found.name,
                        account_id,
                        found.key,
                        found.cadence,
                        found.minor,
                        found.currency,
                        found.previous,
                        found.first,
                        found.last,
                        ACTIVE,
                    )
                    session.add_subscription(new, call.at)
                    made.append(item)
                    continue
                if old.state == DISMISSED:
                    continue
                state = ACTIVE if old.state == ACTIVE or found.last > old.last_paid else old.state
                new = old.changed(
                    name=found.name,
                    cadence=found.cadence,
                    minor=found.minor,
                    previous=found.previous,
                    last_paid=found.last,
                    state=state,
                )
                if new == old:
                    continue
                self._put(session, new, call.at, facts)
                changed.append(_dump(old))
        if not made and not changed:
            raise ActionRefused("there is nothing new that comes back")
        return {"made": made, "changed": changed, "facts": facts}

    def _undo_find(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        self._undo_facts(session, call.at, result.get("facts") or {})
        for raw in result.get("changed", []):
            session.put_subscription(_load(raw), call.at)
        for item_id in result.get("made", []):
            sub = session.subscription(int(item_id))
            if sub is not None and sub.fact_item is not None:
                session.delete_item(sub.fact_item, call.at.at)
            session.remove_subscription(int(item_id))
            session.delete_item(int(item_id), call.at.at)

    def _after(self, _call: Call, _result: Mapping[str, Any]) -> None:
        """New dates may be deadlines that came up, or settle old ones (TSK-003, TSK-005)."""
        self.instance.deadlines.check()

    # ── follow-ups (SUB-005, SUB-006) ───────────────────────────────────────
    def _follow_up(self) -> int:
        asked = 0
        for sub in self.listed():
            if not sub.todo_asked:
                self.instance.assistant.request(
                    CREATE,
                    sub.scope_id,
                    {
                        "title": NEW_TODO.format(name=sub.name),
                        "follows_up": [sub.item_id],
                        "source": SOURCE,
                    },
                    f"{sub.name} was found among payments that come back",
                    context_items=(sub.item_id,),
                )
                self._mark(sub.changed(todo_asked=True))
                asked += 1
            if went_up(sub.previous, sub.minor) and sub.rise_asked != sub.minor:
                assert sub.previous is not None  # noqa: S101 - went_up says so
                text = (
                    f"{sub.name} went up from {amount_text(sub.previous, sub.currency)} "
                    f"to {amount_text(sub.minor, sub.currency)} a {PERIODS[sub.cadence]}. Keep it?"
                )
                self.instance.chat.raise_question(
                    sub.scope_id, text, item_id=sub.item_id, answers=ANSWERS
                )
                self._mark(self.get(sub.item_id).changed(rise_asked=sub.minor))
                asked += 1
        return asked

    def _mark(self, sub: Subscription) -> None:
        with self._session() as session:
            session.put_subscription(sub, self.instance.attribution(ASSISTANT))

    # ── filed contracts (SUB-003) ───────────────────────────────────────────
    def after_filing(self, document_id: int) -> None:
        with self._session() as session:
            doc = session.get_document(document_id)
            if doc is None or doc.doc_type != CONTRACT or doc.end_date is None:
                return
            name = clean_name(doc.counterparty)
            if not name:
                return
            key = group_key(doc.counterparty, None)
            matches = [
                s
                for s in session.subscriptions([doc.scope_id])
                if s.state == ACTIVE
                and (clean_name(s.name) == name or s.key == key)
                and (s.renews_on, s.renews_from) != (doc.end_date, PAPER)
            ]
        for sub in matches:
            self.instance.assistant.request(
                DATES,
                sub.scope_id,
                {
                    "subscription_id": sub.item_id,
                    "renews_on": doc.end_date.isoformat(),
                    "document_id": document_id,
                },
                f"the filed contract {doc.title} ends {doc.end_date.isoformat()}",
                context_items=(document_id, sub.item_id),
            )

    # ── a user's answers (SUB-007) ──────────────────────────────────────────
    def answer(self, by: str, tool: str, sub_id: int, **inputs: Any) -> int:
        """Not a subscription, It has stopped, or the dates; the action's id, for Undo."""
        sub = self.get(sub_id)
        done = self.instance.assistant.request(
            tool, sub.scope_id, {"subscription_id": sub_id, **inputs}, actor=f"user:{by}"
        )
        if done.error or done.action_id is None:
            raise ActionRefused(done.error or "that did not work")
        return done.action_id

    def undo(self, by: str, action_id: int) -> None:
        assistant = self.instance.assistant
        if assistant.action(action_id).tool not in ANSWER_TOOLS:
            raise ActionRefused("that is not an answer about a subscription")
        assistant.undo(by, action_id)

    def _live(self, session: SqliteSession, call: Call) -> Subscription:
        sub = session.subscription(int(call.inputs["subscription_id"]))
        if sub is None or sub.scope_id != call.scope_id:
            raise ActionRefused(NO_SUCH)
        return sub

    def _run_state(self, call: Call, state: str) -> dict[str, Any]:
        session: SqliteSession = call.session
        old = self._live(session, call)
        if old.state != ACTIVE:
            raise ActionRefused("that subscription is no longer in the list")
        facts = _empty_facts()
        self._put(session, old.changed(state=state), call.at, facts)
        return {"item_id": old.item_id, "before": _dump(old), "facts": facts}

    def _run_dismiss(self, call: Call) -> dict[str, Any]:
        return self._run_state(call, DISMISSED)

    def _run_stop(self, call: Call) -> dict[str, Any]:
        return self._run_state(call, STOPPED)

    def _run_dates(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        old = self._live(session, call)
        document = call.inputs.get("document_id")
        source = PAPER if isinstance(document, int) else USER
        new = old
        if "renews_on" in call.inputs:
            when = _day(call.inputs["renews_on"])
            new = new.changed(renews_on=when, renews_from=source if when else None)
        if "cancel_by" in call.inputs:
            when = _day(call.inputs["cancel_by"])
            new = new.changed(cancel_by=when, cancel_from=source if when else None)
        link: int | None = None
        if (
            isinstance(document, int)
            and session.find_link(document, old.item_id, CONTRACT_OF) is None
        ):
            link = session.add_link(document, old.item_id, CONTRACT_OF, 1000, CONFIRMED, call.at)
        if new == old and link is None:
            raise ActionRefused("those are its dates already")
        facts = _empty_facts()
        self._put(session, new, call.at, facts)
        return {"item_id": old.item_id, "before": _dump(old), "facts": facts, "link": link}

    def _undo_answer(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        self._undo_facts(session, call.at, result.get("facts") or {})
        session.put_subscription(_load(result["before"]), call.at)
        if result.get("link"):
            session.remove_link(int(result["link"]))

    # ── the date facts (SUB-004) ────────────────────────────────────────────
    def _put(
        self,
        session: SqliteSession,
        sub: Subscription,
        at: Attribution,
        facts: dict[str, list[int]],
    ) -> None:
        """Store a subscription and keep its date fact in step: a new value replaces the old one,
        so its deadline todo settles (TSK-005); no date or a monthly plan keeps none."""
        wanted = deadline(sub.cadence, sub.state, sub.cancel_by, sub.renews_on)
        current = session.get_fact(sub.fact_item) if sub.fact_item is not None else None
        same = wanted is not None and (wanted[0], wanted[1].isoformat())
        if current is not None and same == (current.fact_key, current.value):
            session.put_subscription(sub, at)
            return
        fact_item: int | None = None
        if wanted is not None:
            key, when = wanted
            fact_item = session.add_item(
                sub.scope_id, FACT_KIND, sub.name, f"{KIND}:{sub.item_id}", at.actor, at
            )
            label = "Cancel by" if key.endswith("cancel_by") else "Renews on"
            session.add_fact(
                fact_item,
                f"{sub.name}: {label} {when.isoformat()}",
                1000,
                False,
                None,
                at,
                fact_key=key,
                value=when.isoformat(),
            )
            facts["made"].append(fact_item)
        if current is not None:
            if fact_item is not None:
                session.set_fact_replaced(current.item_id, fact_item)
                facts["replaced"].append(current.item_id)
            else:
                session.delete_item(current.item_id, at.at)
                facts["deleted"].append(current.item_id)
        session.put_subscription(sub.changed(fact_item=fact_item), at)

    @staticmethod
    def _undo_facts(session: SqliteSession, at: Attribution, facts: Mapping[str, Any]) -> None:
        for item_id in facts.get("made", []):
            session.delete_item(int(item_id), at.at)
        for item_id in facts.get("replaced", []):
            session.set_fact_replaced(int(item_id), None)
        for item_id in facts.get("deleted", []):
            session.restore_item(int(item_id))

    # ── the tools ───────────────────────────────────────────────────────────
    def _describe(self, call: Call) -> dict[str, str | None]:
        sub_id = call.inputs.get("subscription_id")
        name = None
        if isinstance(sub_id, int):
            with self._session() as session:
                found = session.subscription(sub_id)
            name = found.name if found else None
        return {"name": name or ""}

    def _describe_find(self, call: Call) -> dict[str, str | None]:
        return {"accounts": str(len(call.inputs.get("accounts", [])))}

    def _find_tool(self) -> Tool:
        return Tool(
            FIND,
            "Notes the payments of bank accounts that come back as subscriptions.",
            {
                "type": "object",
                "properties": {
                    "accounts": {
                        "type": "array",
                        "items": {"type": "integer", "minimum": 1},
                        "minItems": 1,
                    }
                },
                "required": ["accounts"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_find,
            module=MODULE,
            effect=Effect.INTERNAL,
            default_level=Level.ACT,
            inverse=self._undo_find,
            describe=self._describe_find,
            after=self._after,
        )

    def _answer_tools(self) -> list[Tool]:
        one = {
            "type": "object",
            "properties": {"subscription_id": {"type": "integer", "minimum": 1}},
            "required": ["subscription_id"],
            "additionalProperties": False,
        }
        day = {"anyOf": [{"type": "string", "format": "date"}, {"type": "string", "maxLength": 0}]}
        dates = {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "integer", "minimum": 1},
                "renews_on": day,
                "cancel_by": day,
                "document_id": {"type": "integer", "minimum": 1},
            },
            "required": ["subscription_id"],
            "additionalProperties": False,
        }
        made = [
            (
                DISMISS,
                "Notes that payments that come back are not a subscription.",
                one,
                self._run_dismiss,
            ),
            (STOP, "Notes that a subscription has stopped.", one, self._run_stop),
            (
                DATES,
                "Sets when a subscription renews and the last day to cancel it.",
                dates,
                self._run_dates,
            ),
        ]
        return [
            Tool(
                name,
                text,
                schema,
                Kind.ACT,
                run,
                module=MODULE,
                effect=Effect.INTERNAL,
                default_level=Level.ACT,
                inverse=self._undo_answer,
                describe=self._describe,
                after=self._after,
            )
            for name, text, schema, run in made
        ]
