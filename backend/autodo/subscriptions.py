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

from autodo.core import reasons as rs
from autodo.core.archive.fields import CONTRACT_KINDS as KINDS
from autodo.core.archive.fields import CONTRACT_TYPES, contract_kind
from autodo.core.assistant.links import ABOUT, CONFIRMED, SUBJECT_KIND, LinkType
from autodo.core.assistant.subjects import SubjectRejected, check_name
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.categories import OWN
from autodo.core.scopes.modules import Module
from autodo.core.subscriptions import (
    ACTIVE,
    DEVICE_PAID_OFF,
    DISMISSED,
    FIXED_UNTIL,
    KEYS,
    KIND,
    MODULE,
    MONTH,
    PAPER,
    STOPPED,
    USER,
    UTILITY_KINDS,
    Found,
    Payment,
    clean_name,
    compare_on,
    deadline,
    find,
    group_key,
    is_new,
    paid_off_on,
    per_month,
    went_up,
)
from autodo.core.todos import words as wd
from autodo.core.todos.rules import CREATE, LEAD_MAX
from autodo.find import amount_text
from autodo.ports.assistant import ASSISTANT
from autodo.ports.scopes import Source
from autodo.ports.statements import EVERYDAY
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
TERMS = "subscription.set_terms"
RENAME = "subscription.rename"
ANSWER_TOOLS = (DISMISS, STOP, DATES, TERMS, RENAME)
FOR_KINDS = {"phone": "person", "insurance": "person", "energy": "house", "internet": "house"}
"""The kind of a subject a contract names when there is none yet (SUB-015)."""
NAME_LENGTH = 60
"""The longest name a user can give one (SUB-019)."""
SOURCE = wd.FROM_SUBSCRIPTIONS
FACT_KIND = "fact"
CONTRACT_OF = "contract_of"
NO_SUCH = "there is no such subscription"
REQUESTED = ("applied", "proposed")


def _dump(sub: Subscription) -> dict[str, Any]:
    raw = asdict(sub)
    return {k: v.isoformat() if isinstance(v, date) else v for k, v in raw.items()}


def _load(raw: Mapping[str, Any]) -> Subscription:
    values: dict[str, Any] = dict(raw)
    for key in (
        "first_paid",
        "last_paid",
        "renews_on",
        "cancel_by",
        "fixed_until",
        "device_paid_off",
    ):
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
            found = self._not_moves(session, found)
        return sorted(found, key=lambda s: (-per_month(s.minor, s.cadence), s.called, s.item_id))

    @staticmethod
    def _not_moves(session: SqliteSession, subs: list[Subscription]) -> list[Subscription]:
        """Without the ones on a savings or investment account, and the ones whose every payment
        is between the user's own accounts (SUB-020)."""
        own = session.category_by_key(OWN)
        everyday = {a.id for a in session.bank_accounts() if a.kind == EVERYDAY}
        moved: dict[int, dict[tuple[str | None, str], bool]] = {}
        for account_id in {s.account_id for s in subs if s.account_id in everyday}:
            txs = [t for t in session.bank_transactions(account_id) if t.amount_minor < 0]
            placed = session.placed([t.item_id for t in txs])
            groups = moved.setdefault(account_id, {})
            for t in txs:
                p = placed.get(t.item_id)
                is_own = p is not None and own is not None and p.category_id == own.id
                key = (group_key(t.payee, t.payee_iban), t.currency)
                groups[key] = groups.get(key, True) and is_own
        return [
            s
            for s in subs
            if s.account_id is None
            or (s.account_id in everyday and not moved[s.account_id].get((s.key, s.currency)))
        ]

    def get(self, item_id: int) -> Subscription:
        with self._session() as session:
            found = session.subscription(item_id)
        if found is None:
            raise ActionRefused(NO_SUCH)
        return found

    def payments(self, sub: Subscription) -> list[Transaction]:
        """The payments of its group, newest first; none for a plan made from a paper."""
        if sub.account_id is None:
            return []
        with self._session() as session:
            txs = session.bank_transactions(sub.account_id)
        return [
            t
            for t in txs
            if t.amount_minor < 0
            and t.currency == sub.currency
            and group_key(t.payee, t.payee_iban) == sub.key
        ]

    def cadence_of(self, transaction: Transaction) -> str | None:
        """How often a payment comes back, when it is one of an active subscription's (SUB-008)."""
        if transaction.amount_minor >= 0:
            return None
        key = group_key(transaction.payee, transaction.payee_iban)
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
    def _outgoing(session: SqliteSession, account_id: int, moves: set[int]) -> list[Payment]:
        """What may come back: nothing between the user's own accounts (``moves``, SUB-020)."""
        return [
            Payment(
                t.item_id,
                t.booked,
                -t.amount_minor,
                t.currency,
                t.payee or "",
                t.payee_iban,
                group_key(t.counterparty, t.counterparty_iban),
            )
            for t in session.bank_transactions(account_id)
            if t.amount_minor < 0 and t.item_id not in moves
        ]

    def _changes(
        self, session: SqliteSession, account_id: int, moves: set[int]
    ) -> list[Subscription | None]:
        """What finding would change in an account: a new or an updated subscription each."""
        account = session.bank_account(account_id)
        if account is None or account.kind != EVERYDAY:
            return []
        changes: list[Subscription | None] = []
        payments = self._outgoing(session, account_id, moves)
        changes.extend(self._emptied(session, account_id, payments))
        for found in find(payments):
            old = self._known(session, account_id, found)
            if old is None:
                changes.append(None)
                continue
            if old.state == DISMISSED and old.key == found.key:
                continue
            new = self._found_again(old, found)
            if new != old:
                changes.append(new)
        return changes

    @staticmethod
    def _found_again(old: Subscription, found: Found) -> Subscription:
        """A group found again: its latest payment, and active again after a new one (SUB-007)."""
        if old.state == DISMISSED:  # only its payee is read differently now
            return old.changed(name=found.name, key=found.key)
        newer = old.last_paid is None or found.last > old.last_paid
        state = ACTIVE if old.state == ACTIVE or newer else old.state
        return old.changed(
            name=old.name if old.kind else found.name,
            key=found.key,
            cadence=found.cadence,
            minor=found.minor,
            previous=found.previous,
            last_paid=found.last,
            state=state,
        )

    @staticmethod
    def _known(session: SqliteSession, account_id: int, found: Found) -> Subscription | None:
        """The subscription of a group: by its key, else the one that held its payments while they
        were known by what the bank called the other side (LED-031)."""
        known = session.subscription_by_key(account_id, found.key)
        bank_key = found.payments[0].bank_key
        if known is not None or bank_key is None:
            return known
        old = session.subscription_by_key(account_id, bank_key)
        if old is None or (old.last_paid, old.minor) not in {
            (p.booked, p.minor) for p in found.payments
        }:
            return None
        return old

    def _emptied(
        self, session: SqliteSession, account_id: int, payments: Sequence[Payment]
    ) -> list[Subscription]:
        """Active subscriptions that mixed several payees under one name of the bank's, stopped:
        none of their payments is known by it any more, and no group takes them over (LED-031)."""
        keys = {group_key(p.name, p.iban) for p in payments}
        gone = {p.bank_key for p in payments} - keys
        taken = {
            old.item_id for f in find(payments) if (old := self._known(session, account_id, f))
        }
        return [
            sub.changed(state=STOPPED)
            for sub in session.subscriptions(account_ids=[account_id])
            if sub.state == ACTIVE and sub.key in gone and sub.item_id not in taken
        ]

    @staticmethod
    def _paper_plan(session: SqliteSession, call: Call, name: str) -> Subscription | None:
        """An active plan made from a paper with no payments yet, named as the group (SUB-012)."""
        want = clean_name(name)
        for sub in session.subscriptions([call.scope_id]):
            if sub.account_id is None and sub.state == ACTIVE and clean_name(sub.name) == want:
                return sub
        return None

    def after_import(self, added: list[int]) -> None:
        """Look again at the accounts an import added payments to (SUB-002)."""
        with self._session() as session:
            accounts = sorted(
                {found[0].account_id for i in added if (found := session.bank_transaction(i))}
            )
        self._find(accounts, rs.reason("subs.statement", self.instance.language()))
        self._follow_up()

    def check(self) -> str:
        """The daily look over every account, then the follow-ups (SUB-002, SUB-005, SUB-006)."""
        with self._session() as session:
            accounts = [a.id for a in session.bank_accounts()]
        found = self._find(accounts, rs.reason("subs.daily", self.instance.language()))
        asked = self._follow_up()
        rolled = self._roll()
        return f"{found} subscription finds, {asked} follow-ups, {rolled} contract dates"

    def _roll(self) -> int:
        """Keep the contract dates of energy, phone and internet plans in step with today: the
        next Compare offers of energy that runs on (SUB-013, SUB-014)."""
        rolled = 0
        with self._session() as session:
            due = [s for s in self.listed() if s.kind and self._facts_differ(session, s)]
        for sub in due:
            done = self.instance.assistant.request(
                TERMS,
                sub.scope_id,
                {"subscription_id": sub.item_id},
                rs.reason("subs.rolled", self.instance.language(), name=sub.called),
            )
            rolled += done.error is None
        return rolled

    def _find(self, account_ids: Sequence[int], reason: str) -> int:
        by_scope: dict[int, list[int]] = {}
        with self._session() as session:
            moves = self.instance.categories.between_own(session)
            for account_id in account_ids:
                account = session.bank_account(account_id)
                if account is not None and self._changes(session, account_id, moves):
                    by_scope.setdefault(account.scope_id, []).append(account_id)
        for scope_id, ids in sorted(by_scope.items()):
            self.instance.assistant.request(FIND, scope_id, {"accounts": ids}, reason)
        return len(by_scope)

    def _run_find(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        made: list[int] = []
        changed: list[dict[str, Any]] = []
        facts = _empty_facts()
        moves = self.instance.categories.between_own(session)
        for account_id in [int(a) for a in call.inputs.get("accounts", [])]:
            account = session.bank_account(account_id)
            if account is None or account.scope_id != call.scope_id or account.kind != EVERYDAY:
                continue
            payments = self._outgoing(session, account_id, moves)
            for new in self._emptied(session, account_id, payments):
                old = session.subscription(new.item_id)
                assert old is not None  # noqa: S101 - it was just listed
                self._put(session, new, call.at, facts)
                changed.append(_dump(old))
            for found in find(payments):
                old = self._known(session, account_id, found)
                paper = None if old is not None else self._paper_plan(session, call, found.name)
                if paper is not None:
                    self._put(
                        session,
                        paper.changed(
                            account_id=account_id,
                            key=found.key,
                            cadence=found.cadence,
                            minor=found.minor,
                            currency=found.currency,
                            previous=found.previous,
                            first_paid=found.first,
                            last_paid=found.last,
                        ),
                        call.at,
                        facts,
                    )
                    changed.append(_dump(paper))
                    continue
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
                if old.state == DISMISSED and old.key == found.key:
                    continue
                new = self._found_again(old, found)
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
            self._store(session, _load(raw), call.at)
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
        language = self.instance.language()
        for sub in self.listed():
            if not sub.todo_asked:
                if self._is_new(sub):
                    self.instance.assistant.request(
                        CREATE,
                        sub.scope_id,
                        {
                            "title": rs.reason("subs.new", language, name=sub.called),
                            "follows_up": [sub.item_id],
                            "source": SOURCE,
                        },
                        rs.reason("subs.found", language, name=sub.called),
                        context_items=(sub.item_id,),
                    )
                    asked += 1
                self._mark(sub.changed(todo_asked=True))
            if went_up(sub.previous, sub.minor) and sub.rise_asked != sub.minor:
                assert sub.previous is not None  # noqa: S101 - went_up says so
                text = rs.reason(
                    f"subs.up.{sub.cadence}",
                    language,
                    name=sub.called,
                    old=amount_text(sub.previous, sub.currency),
                    new=amount_text(sub.minor, sub.currency),
                )
                answers = tuple(text for _, text in wd.answers(wd.CANCEL, language))
                self.instance.chat.raise_question(
                    sub.scope_id, text, item_id=sub.item_id, answers=answers
                )
                self._mark(self.get(sub.item_id).changed(rise_asked=sub.minor))
                asked += 1
        return asked

    def cancel_todo(self, by: str, item_id: int) -> dict[str, Any]:
        """The user cancels a subscription after a price rise (SUB-017): the todo that asks
        whether to keep it becomes the one to cancel it, else there is a new one. Answers what
        :meth:`undo_cancel_todo` needs."""
        todos = self.instance.todos
        sub = self.get(item_id)
        language = self.instance.language()
        new = wd.turned(wd.CANCEL, sub.called, language)
        about = [item_id, *([sub.fact_item] if sub.fact_item is not None else [])]
        for todo in (t for i in about for t in todos.following(i) if not t.closed):
            choice = todos.choice(todo)
            if choice is not None and choice.kind == wd.CANCEL:
                return {"turned": todo.item_id, "was": todos.turn(by, todo.item_id)}
            if todo.title == new.title:
                return {}
        inputs: dict[str, Any] = {
            "title": new.title,
            "follows_up": [item_id],
            "details": {"open_words": new.words.open, "done_words": new.words.done},
        }
        due = sub.cancel_by or sub.renews_on
        if due is not None and due >= self.instance.clock().date():
            inputs |= {"due": due.isoformat(), "lead_days": LEAD_MAX}
        done = self.instance.assistant.request(CREATE, sub.scope_id, inputs, actor=f"user:{by}")
        return {"action": done.action_id}

    def undo_cancel_todo(self, by: str, made: Mapping[str, Any]) -> None:
        if isinstance(made.get("turned"), int):
            self.instance.todos.turn_back(by, int(made["turned"]), str(made["was"]))
        elif isinstance(made.get("action"), int):
            self.instance.assistant.undo(by, int(made["action"]))

    def _is_new(self, sub: Subscription) -> bool:
        """Whether it began after its account was added, not found in its history (SUB-005)."""
        if sub.account_id is None:
            return False
        with self._session() as session:
            account = session.bank_account(sub.account_id)
            moves = self.instance.categories.between_own(session)
            payments = self._outgoing(session, sub.account_id, moves)
        return account is not None and is_new(payments, sub.key, sub.cadence, account.added_on)

    def _mark(self, sub: Subscription) -> None:
        with self._session() as session:
            self._store(session, sub, self.instance.attribution(ASSISTANT))

    # ── filed contracts (SUB-003) ───────────────────────────────────────────
    def after_filing(self, document_id: int) -> None:
        """A filed contract or policy joins the plan of its counterparty with its terms, or makes
        one when it states a monthly amount (SUB-003, SUB-011, SUB-012)."""
        with self._session() as session:
            doc = session.get_document(document_id)
            if doc is None or doc.doc_type not in CONTRACT_TYPES:
                return
            terms = session.extracted_terms(document_id) or {}
            name = clean_name(doc.counterparty)
            if not name or doc.counterparty is None:
                return
            key = group_key(doc.counterparty, None)
            subs = session.subscriptions([doc.scope_id])
            if any(session.find_link(document_id, s.item_id, CONTRACT_OF) for s in subs):
                return
            matches = [
                s
                for s in subs
                if s.state == ACTIVE and (clean_name(s.name) == name or s.key == key)
            ]
        inputs: dict[str, Any] = {
            "document_id": document_id,
            "kind": contract_kind(doc.doc_type, terms) or "other",
        }
        if doc.end_date is not None:
            inputs["fixed_until"] = doc.end_date.isoformat()
        for field, given in (
            ("notice", "notice"),
            ("after_term", "after"),
            ("device_paid_off", "device_paid_off"),
            ("for", "for"),
        ):
            if terms.get(given):
                inputs[field] = terms[given]
        reason = rs.reason("subs.terms", self.instance.language(), title=doc.title)
        if matches:
            for sub in matches:
                self.instance.assistant.request(
                    TERMS,
                    sub.scope_id,
                    {"subscription_id": sub.item_id, **inputs},
                    reason,
                    context_items=(document_id, sub.item_id),
                )
            return
        if isinstance(terms.get("monthly"), int) and terms.get("currency"):
            inputs |= {
                "name": doc.counterparty,
                "monthly": terms["monthly"],
                "currency": terms["currency"],
            }
            self.instance.assistant.request(
                TERMS,
                doc.scope_id,
                inputs,
                rs.reason("subs.monthly", self.instance.language(), title=doc.title),
                context_items=(document_id,),
            )

    # ── a user's answers (SUB-007) ──────────────────────────────────────────
    def answer(self, by: str, tool: str, sub_id: int, **inputs: Any) -> int:
        """What a user says of a subscription (ANSWER_TOOLS); the action's id, for Undo."""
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

    def _run_rename(self, call: Call) -> dict[str, Any]:
        """Call it by the user's own name; an empty one, or the name its payments say, takes that
        away again (SUB-019)."""
        session: SqliteSession = call.session
        old = self._live(session, call)
        if old.state != ACTIVE:
            raise ActionRefused("that subscription is no longer in the list")
        name = " ".join(str(call.inputs["name"]).split())
        new = old.changed(given=name if name and name != old.name else None)
        if new == old:
            raise ActionRefused("that is its name already")
        self._store(session, new, call.at)
        return {"item_id": old.item_id, "before": _dump(old), "facts": _empty_facts()}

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

    def _run_terms(self, call: Call) -> dict[str, Any]:
        """A contract's terms on its plan, from its paper or a user; a paper with a monthly
        amount and no plan makes one (SUB-011, SUB-012, SUB-015, SUB-016)."""
        session: SqliteSession = call.session
        i = call.inputs
        document = i.get("document_id")
        source = PAPER if isinstance(document, int) else USER
        created = False
        if isinstance(i.get("subscription_id"), int):
            old = self._live(session, call)
            if old.state != ACTIVE:
                raise ActionRefused("that subscription is no longer in the list")
        else:
            if not isinstance(document, int) or not i.get("name") or not i.get("monthly"):
                raise ActionRefused(NO_SUCH)
            name = " ".join(str(i["name"]).split())
            key = group_key(name, None)
            if key is None:
                raise ActionRefused("a plan needs a name")
            old = Subscription(
                0,
                call.scope_id,
                name,
                None,
                key,
                MONTH,
                int(i["monthly"]),
                str(i["currency"]),
                None,
                None,
                None,
                ACTIVE,
                todo_asked=True,
            )
            item = session.add_item(call.scope_id, KIND, name, SOURCE, call.actor, call.at)
            old = old.changed(item_id=item)
            session.add_subscription(old, call.at)
            created = True
        new = old
        if i.get("kind") in KINDS:
            new = new.changed(kind=str(i["kind"]))
        if "fixed_until" in i:
            when = _day(i["fixed_until"])
            new = new.changed(fixed_until=when, fixed_from=source if when else None)
            if source == PAPER and when is not None:
                new = new.changed(renews_on=when, renews_from=PAPER)
        if "notice" in i:
            new = new.changed(notice=" ".join(str(i["notice"] or "").split())[:40] or None)
        if "after_term" in i and i["after_term"] in ("monthly", "renews"):
            new = new.changed(after_term=str(i["after_term"]))
        if "device_paid_off" in i:
            when = _day(i["device_paid_off"])
            new = new.changed(device_paid_off=when, device_from=source if when else None)
        links: list[int] = []
        if (
            isinstance(document, int)
            and session.find_link(document, new.item_id, CONTRACT_OF) is None
        ):
            links.append(
                session.add_link(document, new.item_id, CONTRACT_OF, 1000, CONFIRMED, call.at)
            )
        subjects: list[int] = []
        names: list[Any] = list(i.get("for") or [])
        for name in [str(n) for n in names]:
            subject, made = self._subject(session, call, name, new.kind)
            if subject is None:
                continue
            if made:
                subjects.append(subject)
            for item in (new.item_id, document):
                if isinstance(item, int) and session.find_link(item, subject, ABOUT) is None:
                    links.append(session.add_link(item, subject, ABOUT, 1000, CONFIRMED, call.at))
        if new == old and not links and not created and not self._facts_differ(session, new):
            raise ActionRefused("those are its terms already")
        facts = _empty_facts()
        self._put(session, new, call.at, facts)
        return {
            "item_id": new.item_id,
            "created": created,
            "before": None if created else _dump(old),
            "facts": facts,
            "links": links,
            "subjects": subjects,
        }

    @staticmethod
    def _subject(
        session: SqliteSession, call: Call, name: str, kind: str | None
    ) -> tuple[int | None, bool]:
        """The one subject in the area with this name, or a new one (SUB-015, as IDD-004)."""
        try:
            name = check_name(name)
        except SubjectRejected:
            return None, False
        want = name.casefold()
        hits = [
            s.item_id
            for s in session.subjects()
            if s.scope_id == call.scope_id
            and s.merged_into is None
            and (s.name.casefold() == want or any(a.casefold() == want for a in s.aliases))
        ]
        if len(hits) == 1:
            return hits[0], False
        if hits:
            return None, False
        kind_name = FOR_KINDS.get(kind or "", "thing")
        found = session.kind_by_name(kind_name)
        kind_id = found.id if found else session.add_kind(kind_name, call.at)
        source = "assistant" if call.actor == ASSISTANT else Source.USER.value
        item_id = session.add_item(call.scope_id, SUBJECT_KIND, name, source, call.actor, call.at)
        session.add_subject(item_id, kind_id, None)
        return item_id, True

    def _undo_terms(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        self._undo_facts(session, call.at, result.get("facts") or {})
        for link in result.get("links", []):
            session.remove_link(int(link))
        item_id = int(result["item_id"])
        if result.get("created"):
            sub = session.subscription(item_id)
            for fact in (sub.fact_item, sub.compare_fact, sub.device_fact) if sub else ():
                if fact is not None:
                    session.delete_item(fact, call.at.at)
            session.remove_subscription(item_id)
            session.delete_item(item_id, call.at.at)
        else:
            self._store(session, _load(result["before"]), call.at)
        for subject in result.get("subjects", []):
            session.delete_item(int(subject), call.at.at)

    def _undo_answer(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        self._undo_facts(session, call.at, result.get("facts") or {})
        self._store(session, _load(result["before"]), call.at)
        if result.get("link"):
            session.remove_link(int(result["link"]))

    # ── the date facts (SUB-004) ────────────────────────────────────────────
    def _wanted(
        self, session: SqliteSession, sub: Subscription
    ) -> dict[str, tuple[str, date] | None]:
        """The date facts a plan keeps, by slot: its deadline (SUB-004), Compare offers
        (SUB-013) and the phone paid off (SUB-014); none once it is not active."""
        today = self.instance.clock().date()

        def value(fact_item: int | None) -> date | None:
            fact = session.get_fact(fact_item) if fact_item is not None else None
            return _day(fact.value) if fact is not None else None

        if sub.state != ACTIVE:
            return {"fact_item": None, "compare_fact": None, "device_fact": None}
        compare = compare_on(
            sub.kind, sub.fixed_until, sub.after_term, today, value(sub.compare_fact)
        )
        paid = paid_off_on(sub.kind, sub.device_paid_off, today, value(sub.device_fact))
        return {
            "fact_item": deadline(sub.cadence, sub.state, sub.cancel_by, sub.renews_on),
            "compare_fact": (FIXED_UNTIL, compare) if compare else None,
            "device_fact": (DEVICE_PAID_OFF, paid) if paid else None,
        }

    def _facts_differ(self, session: SqliteSession, sub: Subscription) -> bool:
        for slot, wanted in self._wanted(session, sub).items():
            item = getattr(sub, slot)
            current = session.get_fact(item) if item is not None else None
            now = None if current is None else (current.fact_key, current.value)
            if now != (None if wanted is None else (wanted[0], wanted[1].isoformat())):
                return True
        return False

    def _put(
        self,
        session: SqliteSession,
        sub: Subscription,
        at: Attribution,
        facts: dict[str, list[int]],
    ) -> None:
        """Store a subscription and keep its date facts in step: a new value replaces the old one,
        so its deadline todo settles (TSK-005); a slot with no date keeps no fact."""
        for slot, wanted in self._wanted(session, sub).items():
            sub = sub.changed(**{slot: self._keep(session, sub, slot, wanted, at, facts)})
        self._store(session, sub, at)

    def _title(self, sub: Subscription) -> str:
        """The item's title: ``<name>, <kind>`` for an energy, phone or internet plan, so
        its deadline todos say what it is (SUB-013, TSK-004)."""
        if sub.kind not in UTILITY_KINDS:
            return sub.called
        return rs.reason(f"subs.titled.{sub.kind}", self.instance.language(), name=sub.called)

    def _store(self, session: SqliteSession, sub: Subscription, at: Attribution) -> None:
        session.put_subscription(sub, self._title(sub), at)

    def _keep(
        self,
        session: SqliteSession,
        sub: Subscription,
        slot: str,
        wanted: tuple[str, date] | None,
        at: Attribution,
        facts: dict[str, list[int]],
    ) -> int | None:
        item: int | None = getattr(sub, slot)
        current = session.get_fact(item) if item is not None else None
        same = wanted is not None and (wanted[0], wanted[1].isoformat())
        if current is not None and same == (current.fact_key, current.value):
            return current.item_id
        fact_item: int | None = None
        if wanted is not None:
            key, when = wanted
            language = self.instance.language()
            fact_item = session.add_item(
                sub.scope_id, FACT_KIND, self._title(sub), f"{KIND}:{sub.item_id}", at.actor, at
            )
            session.add_fact(
                fact_item,
                rs.reason(f"subs.fact.{key}", language, name=sub.called, date=when.isoformat()),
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
        return fact_item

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
            name = found.called if found else None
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
        named = {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "integer", "minimum": 1},
                "name": {"type": "string", "maxLength": NAME_LENGTH},
            },
            "required": ["subscription_id", "name"],
            "additionalProperties": False,
        }
        terms = {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "integer", "minimum": 1},
                "document_id": {"type": "integer", "minimum": 1},
                "name": {"type": "string", "minLength": 1, "maxLength": 200},
                "monthly": {"type": "integer", "minimum": 1},
                "currency": {"type": "string", "pattern": "^[A-Z]{3}$"},
                "kind": {"type": "string", "enum": list(KINDS)},
                "fixed_until": day,
                "notice": {"type": "string", "maxLength": 40},
                "after_term": {"type": "string", "enum": ["monthly", "renews"]},
                "device_paid_off": day,
                "for": {"type": "array", "maxItems": 5, "items": {"type": "string"}},
            },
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
            (
                RENAME,
                "Gives a subscription the name a user calls it by; an empty one takes it away.",
                named,
                self._run_rename,
            ),
        ]
        tools = [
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
        tools.append(
            Tool(
                TERMS,
                "Sets the terms of a subscription's contract: its kind, the end of its fixed term, "
                "the notice, what follows the term, a phone's paid-off date and who it is for; "
                "a filed contract with a monthly amount makes its plan.",
                terms,
                Kind.ACT,
                self._run_terms,
                module=MODULE,
                effect=Effect.INTERNAL,
                default_level=Level.ACT,
                inverse=self._undo_terms,
                describe=self._describe,
                after=self._after,
            )
        )
        return tools
