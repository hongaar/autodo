"""Savings and investment accounts a user keeps by hand (finance/net-worth, NW-011 to NW-013).

Such an account is a holding with a kind of account, what was put in, and the payees that pay into
it. Its value on a day is its latest valuation plus what those payees were paid since, so nothing
but what the user said is stored. Every change is one logged action with one Undo, and moves the
payments it is about into or out of Between your accounts within that action (CAT-006).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.categories import OWN, rule_keys
from autodo.core.ledger.money import MoneyRejected, exponent
from autodo.core.net_worth import ASSET, HOLDING_KIND, MAX_NAME, value_on
from autodo.ports.net_worth import Holding, Payee, Valuation
from autodo.ports.statements import INVESTMENTS, SAVINGS
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.ledger import Transaction

MODULE = "net_worth"
SOURCE = "net_worth"
ADD = "net_worth.add_account"
CHANGE = "net_worth.change_account"
REMOVE = "net_worth.remove_account"
VALUE = "net_worth.record_valuation"
USER_TOOLS = (ADD, CHANGE, REMOVE, VALUE)
KINDS = (SAVINGS, INVESTMENTS)
PAYEES_MAX = 20
NAMES = 8
"""Payees offered for an account, before the user narrows the list."""


@dataclass(frozen=True, slots=True)
class Worth:
    """What an account by hand is worth on a day, and where that comes from (NW-012)."""

    minor: int | None
    given: int | None
    given_on: date | None
    added: int
    """What was moved in since the user gave its value."""
    put_in: int | None


def moved_into(
    holding: Holding, transactions: Sequence[Transaction], after: date, until: date
) -> int:
    """What the account's payees were paid, less what they paid back, after one day and up to
    another, in its currency."""
    return -sum(
        t.amount_minor
        for t in transactions
        if after < t.booked <= until and t.currency == holding.currency and _goes_there(holding, t)
    )


def _goes_there(holding: Holding, t: Transaction) -> bool:
    keys = {p.key for p in holding.payees}
    return not keys.isdisjoint(rule_keys(t.payee, t.payee_iban))


def worth(
    holding: Holding,
    valuations: Sequence[Valuation],
    transactions: Sequence[Transaction],
    day: date,
) -> Worth:
    found = value_on(valuations, day)
    put_in = holding.put_minor
    if put_in is not None and holding.put_on is not None:
        put_in += moved_into(holding, transactions, holding.put_on, day)
    if found is None or found.amount_minor is None:
        return Worth(None, None, None, 0, put_in)
    added = moved_into(holding, transactions, found.on, day)
    return Worth(found.amount_minor + added, found.amount_minor, found.on, added, put_in)


def every_transaction(session: SqliteSession) -> list[Transaction]:
    return [t for a in session.bank_accounts() for t in session.bank_transactions(a.id)]


class HandAccounts:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    # ── reading ─────────────────────────────────────────────────────────────
    def worths(self, holdings: Sequence[Holding], day: date) -> dict[int, Worth]:
        mine = [h for h in holdings if h.account_kind is not None]
        if not mine:
            return {}
        with self.instance.store.session() as session:
            valuations = session.valuations([h.id for h in mine])
            txs = every_transaction(session) if any(h.payees for h in mine) else []
        return {
            h.id: worth(h, [v for v in valuations if v.holding_id == h.id], txs, day) for h in mine
        }

    def moves(self, account: str, scope_ids: Sequence[int]) -> list[Transaction]:
        """What was paid to and by the payees of ``holding:<n>``, as its own transactions."""
        with self.instance.store.session() as session:
            mine = [h for h in session.holdings(list(scope_ids)) if f"holding:{h.id}" == account]
            txs = every_transaction(session) if any(h.payees for h in mine) else []
        return [t for h in mine for t in txs if _goes_there(h, t)]

    def payees(self, narrow: str = "") -> list[Payee]:
        """Who payments went to, for ``Which payments go there?``: what is already between the
        user's accounts or not sorted yet first, then the most money (NW-011)."""
        words = narrow.casefold().strip()
        with self.instance.store.session() as session:
            txs = [t for t in every_transaction(session) if t.amount_minor < 0 and t.payee]
            placed = session.placed([t.item_id for t in txs])
            own = session.category_by_key(OWN)
            taken = session.holding_payee_keys()
        totals: dict[str, tuple[int, int, str]] = {}
        for t in txs:
            name = t.payee or ""
            keys = rule_keys(name, t.payee_iban)
            if not keys or taken.intersection(keys) or (words and words not in name.casefold()):
                continue
            p = placed.get(t.item_id)
            likely = p is None or (own is not None and p.category_id == own.id)
            rank, sum_, first = totals.get(keys[0], (0, 0, name))
            totals[keys[0]] = (rank + likely, sum_ - t.amount_minor, first)
        found = sorted(totals.items(), key=lambda kv: (-kv[1][0], -kv[1][1], kv[1][2]))
        return [Payee(key, name) for key, (_, _, name) in found[:NAMES]]

    # ── the tools (NW-011, NW-013) ──────────────────────────────────────────
    def tools(self) -> tuple[Tool, ...]:
        payees = {
            "type": "array",
            "maxItems": PAYEES_MAX,
            "items": {
                "type": "object",
                "properties": {
                    "key": {"type": "string", "minLength": 1, "maxLength": 200},
                    "name": {"type": "string", "minLength": 1, "maxLength": 200},
                },
                "required": ["key", "name"],
                "additionalProperties": False,
            },
        }
        name = {"type": "string", "minLength": 1, "maxLength": MAX_NAME}
        minor = {"type": "integer", "minimum": 0}
        added = {
            "name": name,
            "kind": {"enum": list(KINDS)},
            "currency": {"type": "string", "pattern": "^[A-Z]{3}$"},
            "value": minor,
            "on": {"type": "string", "format": "date"},
            "put": minor,
            "payees": payees,
        }
        changed = {
            "holding_id": {"type": "integer", "minimum": 1},
            "name": name,
            "kind": {"enum": list(KINDS)},
            "put": minor,
            "payees": payees,
        }

        def tool(
            code: str, text: str, properties: dict[str, Any], needs: list[str], run: Any, back: Any
        ) -> Tool:
            return Tool(
                code,
                text,
                {
                    "type": "object",
                    "properties": properties,
                    "required": needs,
                    "additionalProperties": False,
                },
                Kind.ACT,
                run,
                module=MODULE,
                effect=Effect.INTERNAL,
                default_level=Level.ACT_WITH_UNDO,
                inverse=back,
                describe=self._describe,
            )

        return (
            tool(
                ADD,
                "Adds a savings or investment account by hand, with its value on a day.",
                added,
                ["name", "kind", "currency", "value", "on"],
                self._add,
                self._unadd,
            ),
            tool(
                CHANGE,
                "Changes the name, kind, amount put in and payees of an account by hand.",
                changed,
                ["holding_id", "name", "kind", "payees"],
                self._change,
                self._unchange,
            ),
            tool(
                REMOVE,
                "Removes an account by hand; its values are kept for Undo.",
                {"holding_id": {"type": "integer", "minimum": 1}},
                ["holding_id"],
                self._remove,
                self._unremove,
            ),
        )

    @staticmethod
    def _describe(call: Call) -> dict[str, str | None]:
        if call.inputs.get("name"):
            return {"name": str(call.inputs["name"])}
        session: SqliteSession = call.session
        found = session.holding(int(call.inputs["holding_id"]))
        return {"name": found.name if found else None}

    @staticmethod
    def _payees(session: SqliteSession, raw: Sequence[Mapping[str, Any]], mine: int) -> list[Payee]:
        payees = [Payee(str(p["key"]), str(p["name"])) for p in raw]
        taken = session.holding_payee_keys(but=mine)
        if any(p.key in taken for p in payees):
            raise ActionRefused("those payments go to another account already")
        return payees

    @staticmethod
    def _name(raw: object) -> str:
        name = " ".join(str(raw).split())
        if not name:
            raise ActionRefused("an account needs a name")
        return name

    def _mine(self, session: SqliteSession, call: Call) -> Holding:
        found = session.holding(int(call.inputs["holding_id"]))
        if found is None or found.account_kind is None or found.scope_id != call.scope_id:
            raise ActionRefused("there is no such account")
        return found

    def _add(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        was = self.instance.categories.moves(session)
        name, currency = self._name(call.inputs["name"]), str(call.inputs["currency"])
        try:
            exponent(currency)
        except MoneyRejected as exc:
            raise ActionRefused(str(exc)) from None
        on = date.fromisoformat(str(call.inputs["on"]))
        if on > call.at.at.date():
            raise ActionRefused("that day is still to come")
        item = session.add_item(call.scope_id, HOLDING_KIND, name, SOURCE, call.actor, call.at)
        session.add_holding(item, ASSET, currency)
        put = call.inputs.get("put")
        payees = self._payees(session, call.inputs.get("payees") or [], item)
        session.set_hand_account(
            item, str(call.inputs["kind"]), put, None if put is None else on, payees
        )
        by = call.actor.removeprefix("user:")
        value = int(call.inputs["value"])
        session.add_valuation(item, on, value, None, None, "", None, by, call.at.at)
        before = self.instance.categories.settle(session, was, call.at)
        return {"item_id": item, "before": before}

    def _unadd(self, call: Call, result: Mapping[str, Any]) -> None:
        def restore(session: SqliteSession) -> None:
            session.delete_item(int(result["item_id"]), call.at.at)

        self._back(call, result, restore)

    def _change(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        old = self._mine(session, call)
        was = self.instance.categories.moves(session)
        put, put_on = old.put_minor, old.put_on
        said = call.inputs.get("put")
        today = call.at.at.date()
        now = put
        if put is not None and put_on is not None:
            now = put + moved_into(old, every_transaction(session), put_on, today)
        if said != now:  # what the user says is put in so far, today
            put, put_on = said, None if said is None else today
        payees = self._payees(session, call.inputs["payees"], old.id)
        session.rename_item(old.id, self._name(call.inputs["name"]))
        session.set_hand_account(old.id, str(call.inputs["kind"]), put, put_on, payees)
        return {
            "item_id": old.id,
            "was": {
                "name": old.name,
                "kind": old.account_kind,
                "put": old.put_minor,
                "put_on": None if old.put_on is None else old.put_on.isoformat(),
                "payees": [[p.key, p.name] for p in old.payees],
            },
            "before": self.instance.categories.settle(session, was, call.at),
        }

    def _unchange(self, call: Call, result: Mapping[str, Any]) -> None:
        old: Mapping[str, Any] = result["was"]
        item = int(result["item_id"])

        def restore(session: SqliteSession) -> None:
            session.rename_item(item, str(old["name"]))
            session.set_hand_account(
                item,
                str(old["kind"]),
                old["put"],
                None if old["put_on"] is None else date.fromisoformat(str(old["put_on"])),
                [Payee(str(k), str(n)) for k, n in old["payees"]],
            )

        self._back(call, result, restore)

    def _remove(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        found = self._mine(session, call)
        was = self.instance.categories.moves(session)
        session.delete_item(found.id, call.at.at)
        before = self.instance.categories.settle(session, was, call.at)
        return {"item_id": found.id, "before": before}

    def _unremove(self, call: Call, result: Mapping[str, Any]) -> None:
        def restore(session: SqliteSession) -> None:
            session.restore_item(int(result["item_id"]))

        self._back(call, result, restore)

    def _back(
        self, call: Call, result: Mapping[str, Any], restore: Callable[[SqliteSession], None]
    ) -> None:
        """Undo a change: the account as it was, and each payment where it was."""
        session: SqliteSession = call.session
        categories = self.instance.categories
        was = categories.moves(session)
        restore(session)
        categories.settle(session, was, call.at)
        categories.unsettle(session, result.get("before") or {}, call.at)

    # ── a user's own actions ────────────────────────────────────────────────
    def _request(self, by: str, tool: str, scope_id: int, inputs: Mapping[str, Any]) -> int:
        done = self.instance.assistant.request(tool, scope_id, inputs, actor=f"user:{by}")
        if done.error or done.action_id is None:
            raise ActionRefused(done.error or "that did not work")
        return done.action_id

    def get(self, holding_id: int) -> Holding:
        with self.instance.store.session() as session:
            found = session.holding(holding_id)
        if found is None or found.account_kind is None:
            raise ActionRefused("there is no such account")
        return found

    def add(
        self,
        by: str,
        scope_id: int,
        name: str,
        kind: str,
        currency: str,
        value: int,
        on: date,
        put: int | None = None,
        payees: Sequence[Payee] = (),
    ) -> int:
        """Add an account; the action's id, for Undo."""
        inputs: dict[str, Any] = {
            "name": self._name(name),
            "kind": kind,
            "currency": currency,
            "value": value,
            "on": on.isoformat(),
            "payees": [{"key": p.key, "name": p.name} for p in payees],
        }
        if put is not None:
            inputs["put"] = put
        self.instance.scopes.scope(scope_id)
        return self._request(by, ADD, scope_id, inputs)

    def change(
        self,
        by: str,
        holding_id: int,
        name: str,
        kind: str,
        put: int | None,
        payees: Sequence[Payee],
    ) -> int:
        found = self.get(holding_id)
        inputs: dict[str, Any] = {
            "holding_id": found.id,
            "name": self._name(name),
            "kind": kind,
            "payees": [{"key": p.key, "name": p.name} for p in payees],
        }
        if put is not None:
            inputs["put"] = put
        return self._request(by, CHANGE, found.scope_id, inputs)

    def remove(self, by: str, holding_id: int) -> int:
        found = self.get(holding_id)
        return self._request(by, REMOVE, found.scope_id, {"holding_id": found.id})

    def value(self, by: str, holding_id: int, on: date, amount: str) -> int:
        """What it was worth on a day (NW-012.b); earlier values are kept."""
        found = self.get(holding_id)
        if on > self.instance.net_worth.today():
            raise ActionRefused("that day is still to come")
        return self._request(
            by,
            VALUE,
            found.scope_id,
            {
                "holding_id": found.id,
                "on": on.isoformat(),
                "currency": found.currency,
                "amount": amount,
            },
        )

    def undo(self, by: str, action_id: int) -> None:
        if self.instance.assistant.action(action_id).tool not in USER_TOOLS:
            raise ActionRefused("that is not a change of an account by hand")
        self.instance.assistant.undo(by, action_id)
