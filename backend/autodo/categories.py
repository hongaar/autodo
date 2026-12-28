"""Categories of payments and monthly limits on an instance (finance/categorisation,
finance/budgeting).

After each statement import every new payment gets a category: by fixed rules first (CAT-002), then
by the chosen AI model in one batch (CAT-003, workload ``ledger.categorise``). Every change goes
through an internal acting tool, so it is in the action log and can be undone (ACT-005). Going over
a limit shows only on Money (BUD-003): nothing here makes a todo, a card or a notice.
"""

from __future__ import annotations

from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from autodo.core import reasons as rs
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.categories import (
    BATCH,
    CHOSEN,
    INCOME,
    MODEL_ORIGIN,
    MODULE,
    OWN,
    USER_ORIGIN,
    CategoryRejected,
    Left,
    Line,
    Payment,
    Spent,
    check_name,
    left_of,
    name_key,
    place,
    rule_keys,
    spending,
    to_own,
)
from autodo.core.ledger.moves import EARNED, Side, own_moves
from autodo.core.llm.gateway import Answered, GatewayError
from autodo.core.llm.workloads import Workload, confidence_schema
from autodo.core.scopes.modules import Module
from autodo.core.subscriptions import group_key
from autodo.ports.assistant import ASSISTANT
from autodo.ports.categories import Category, Limit, Placed
from autodo.ports.statements import EVERYDAY
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.ledger import Account, Transaction
    from autodo.ports.store import Attribution

DESCRIPTION = "Categories: what each payment was for, and monthly limits."
PLACE = "category.place"
SET = "category.set"
ADD = "category.add"
LIMIT = "budget.set_limit"
USER_TOOLS = (SET, ADD, LIMIT)
NOT_SORTED = "Not sorted yet"

CATEGORISE = Workload(
    name="ledger.categorise",
    description="Puts each payment that no rule placed in a spending category.",
    instructions=(
        "Each payment is listed with its id, the name of who was paid and what the bank says. "
        "Answer, for every payment, the one category from the list it belongs to, by what was "
        "bought or paid for. Only when no category on the list fits at all, answer a short new "
        "category name of at most 40 characters, in the language of the list. Give a short "
        "reason for each."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "categories": {"type": "array", "items": {"type": "string"}},
            "payments": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "who": {"type": "string"},
                        "description": {"type": "string"},
                    },
                    "required": ["id", "who", "description"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["categories", "payments"],
        "additionalProperties": False,
    },
    output_schema=confidence_schema(
        {
            "placed": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "category": {"type": "string"},
                        "reason": {"type": "string"},
                    },
                    "required": ["id", "category"],
                },
            }
        },
        ["placed"],
    ),
    context_tokens=6000,
    eval_fields=("placed",),
)
WORKLOADS = (CATEGORISE,)


@dataclass(frozen=True, slots=True)
class SpentLine:
    """A category's spending this month in the areas in view, with its limit if one is set."""

    category: Category | None
    """``None``: not sorted yet."""
    minor: int
    usual: int | None
    left: Left | None
    limit_scope: int | None
    """The area its limit is for."""
    areas: tuple[int, ...]
    """The areas it was spent in."""


@dataclass(frozen=True, slots=True)
class Spending:
    """What went out this month in the areas in view (BUD-001)."""

    currency: str
    lines: tuple[SpentLine, ...]
    other: tuple[tuple[str, int], ...]
    """Spending in other currencies, never added up: currency and amount."""

    @property
    def minor(self) -> int:
        return sum(line.minor for line in self.lines)


def side(tx: Transaction) -> Side:
    """A payment as the rules for moves see it."""
    return Side(
        tx.item_id,
        tx.account_id,
        tx.booked,
        tx.amount_minor,
        tx.currency,
        tx.type,
        tuple(rule_keys(tx.payee, tx.payee_iban)),
    )


class CategoryService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def module(self) -> Module:
        return Module(MODULE, DESCRIPTION, tools=self._tools())

    # ── reading ────────────────────────────────────────────────────────────
    def categories(self) -> list[Category]:
        with self._session() as session:
            return session.categories()

    def category(self, category_id: int) -> Category:
        with self._session() as session:
            found = session.category(category_id)
        if found is None:
            raise ActionRefused("there is no such category")
        return found

    def is_new(self, category: Category) -> bool:
        """Marked new in the calendar month it was made, unless it is one of the fixed list."""
        today = self.instance.clock().date()
        made = category.made_on
        return category.origin != "fixed" and (made.year, made.month) == (today.year, today.month)

    def placed(self, item_ids: list[int]) -> dict[int, tuple[Category, Placed]]:
        with self._session() as session:
            cats = {c.id: c for c in session.categories()}
            return {i: (cats[p.category_id], p) for i, p in session.placed(item_ids).items()}

    def currency(self) -> str:
        return self.instance.fx_rates.reporting_currency()

    def spending(self, scope_ids: Sequence[int]) -> Spending:
        """This month per category, with what is usual and the limits (BUD-001, BUD-002)."""
        today = self.instance.clock().date()
        currency = self.currency()
        ids = list(scope_ids)
        with self._session() as session:
            cats = {c.id: c for c in session.categories()}
            accounts = session.bank_accounts(ids)
            txs = [tx for a in accounts for tx in session.bank_transactions(a.id)]
            placed = session.placed([tx.item_id for tx in txs])
            limits = session.limits(ids)
        apart = [str(c.id) for c in cats.values() if not c.spending]
        paid: list[Spent] = []
        areas: dict[str | None, set[int]] = {}
        per_area: dict[tuple[int, str | None], int] = {}
        other: dict[str, int] = {}
        month = (today.year, today.month)
        for tx in txs:
            if tx.amount_minor >= 0:
                continue
            p = placed.get(tx.item_id)
            key = None if p is None else str(p.category_id)
            if tx.currency != currency:
                counts = p is None or cats[p.category_id].spending
                if counts and (tx.booked.year, tx.booked.month) == month and tx.booked <= today:
                    other[tx.currency] = other.get(tx.currency, 0) - tx.amount_minor
                continue
            paid.append(Spent(tx.booked, -tx.amount_minor, key))
            if (tx.booked.year, tx.booked.month) == month and tx.booked <= today:
                areas.setdefault(key, set()).add(tx.scope_id)
                per_area[(tx.scope_id, key)] = per_area.get((tx.scope_id, key), 0) - tx.amount_minor
        lines: list[SpentLine] = []
        for line in spending(paid, today, apart):
            cat = None if line.category is None else cats[int(line.category)]
            lines.append(self._with_limit(line, cat, limits, per_area, areas, currency))
        return Spending(currency, tuple(lines), tuple(sorted(other.items())))

    @staticmethod
    def _with_limit(
        line: Line,
        cat: Category | None,
        limits: Sequence[Limit],
        per_area: Mapping[tuple[int, str | None], int],
        areas: Mapping[str | None, set[int]],
        currency: str,
    ) -> SpentLine:
        where = tuple(sorted(areas.get(line.category, set())))
        if cat is None:
            return SpentLine(None, line.minor, line.usual, None, None, where)
        mine = [lim for lim in limits if lim.category_id == cat.id and lim.currency == currency]
        lefts = sorted(
            ((left_of(lim.minor, per_area.get((lim.scope_id, line.category), 0)), lim.scope_id))
            for lim in mine
        )
        if not lefts:
            return SpentLine(cat, line.minor, line.usual, None, None, where)
        left, scope = lefts[0]
        return SpentLine(cat, line.minor, line.usual, left, scope, where)

    def limit(self, scope_id: int, category_id: int) -> Limit | None:
        with self._session() as session:
            found = [lim for lim in session.limits([scope_id]) if lim.category_id == category_id]
        return found[0] if found else None

    # ── moves between own accounts (CAT-006) ───────────────────────────────
    @staticmethod
    def _apart(placed: Mapping[int, Placed], cats: Mapping[int, Category]) -> set[int]:
        """Payments a user put somewhere else than Between your accounts: never taken for one."""
        return {
            i
            for i, p in placed.items()
            if p.source in CHOSEN and p.category_id in cats and cats[p.category_id].key != OWN
        }

    def moves(self, session: SqliteSession) -> set[int]:
        """Every payment that is a move without an IBAN to show it, as things are now."""
        accounts = session.bank_accounts()
        txs = [tx for a in accounts for tx in session.bank_transactions(a.id)]
        placed = session.placed([tx.item_id for tx in txs])
        cats = {c.id: c for c in session.categories()}
        return self._moves(session, accounts, txs, self._apart(placed, cats))

    @staticmethod
    def _moves(
        session: SqliteSession,
        accounts: Sequence[Account],
        txs: Sequence[Transaction],
        apart: set[int],
    ) -> set[int]:
        kinds = {a.id: a.kind for a in accounts}
        hand = session.holding_payee_keys()
        if not hand and all(k == EVERYDAY for k in kinds.values()):
            return set()
        return own_moves([side(tx) for tx in txs if tx.item_id not in apart], kinds, hand)

    def between_own(self, session: SqliteSession) -> set[int]:
        """Every payment between the user's own accounts, by IBAN too, placed yet or not
        (SUB-020)."""
        accounts = session.bank_accounts()
        txs = [tx for a in accounts for tx in session.bank_transactions(a.id)]
        placed = session.placed([tx.item_id for tx in txs])
        cats = {c.id: c for c in session.categories()}
        apart = self._apart(placed, cats)
        own = [a.iban for a in accounts if a.iban]
        said = {i for i, p in placed.items() if cats[p.category_id].key == OWN}
        by_iban = {tx.item_id for tx in txs if to_own(tx.payee_iban, own)}
        return (self._moves(session, accounts, txs, apart) | by_iban | said) - apart

    def settle(self, session: SqliteSession, was: set[int], at: Attribution) -> dict[str, Any]:
        """After a user changed an account, inside that same action: what became a move goes to
        Between your accounts, and what no longer is one goes to Income or waits for the next
        import. ``was`` is :meth:`moves` before the change. What :meth:`unsettle` needs."""
        now = self.moves(session)
        accounts = session.bank_accounts()
        own = [a.iban for a in accounts if a.iban]
        cats = {c.key: c for c in session.categories()}
        changed = sorted(now ^ was)
        placed = session.placed(changed)
        before: dict[str, Any] = {}
        for item_id in changed:
            p = placed.get(item_id)
            found = session.bank_transaction(item_id)
            if found is None or (p is not None and p.source in CHOSEN):
                continue
            tx = found[0]
            key = OWN if item_id in now or to_own(tx.payee_iban, own) else None
            if key is None and (tx.amount_minor > 0 or tx.type in EARNED):
                key = INCOME
            if p is not None and key == next(k for k, c in cats.items() if c.id == p.category_id):
                continue
            before[str(item_id)] = None if p is None else [p.category_id, p.source, p.reason]
            session.unplace(item_id)
            if key is not None:
                session.place(Placed(item_id, cats[key].id, key, None), at)
        return before

    @staticmethod
    def unsettle(session: SqliteSession, before: Mapping[str, Any], at: Attribution) -> None:
        """Put each payment back where it was, unless a user has placed it since."""
        placed = session.placed([int(i) for i in before])
        for raw, was in before.items():
            item_id = int(raw)
            now = placed.get(item_id)
            if now is not None and now.source in CHOSEN:
                continue
            session.unplace(item_id)
            if was is not None:
                session.place(Placed(item_id, int(was[0]), str(was[1]), was[2]), at)

    # ── placing after an import (CAT-002, CAT-003) ─────────────────────────
    def after_import(self, _added: list[int]) -> None:
        """Every payment without a category gets one: rules first, then the model."""
        self.place_all(rs.reason("money.statement", self.instance.language()))

    def check(self) -> str:
        """The daily look for payments in Between your accounts that weren't (CAT-005)."""
        moved = self.place_all(
            rs.reason("money.not_own", self.instance.language()), only_wrong=True
        )
        return f"{moved} payments placed again"

    @staticmethod
    def _not_own(
        txs: Sequence[Transaction], placed: Mapping[int, Placed], own: Sequence[str]
    ) -> set[int]:
        """Payments a rule put in Between your accounts only because the bank gave
        the IBAN of the account they are on (CAT-005). A transfer to an account that was removed
        since stays where it is."""
        return {
            tx.item_id
            for tx in txs
            if (p := placed.get(tx.item_id)) is not None
            and p.source == "own"
            and tx.payee_iban != tx.counterparty_iban
            and not to_own(tx.payee_iban, own)
        }

    def place_all(self, reason: str, only_wrong: bool = False) -> int:
        """Give every payment without a category one, and place again what a rule wrongly took for
        a payment between the user's own accounts, or what turns out to be one (CAT-006); with
        ``only_wrong``, just the wrongly taken (CAT-005)."""
        with self._session() as session:
            accounts = session.bank_accounts()
            own = [a.iban for a in accounts if a.iban]
            txs = [tx for a in accounts for tx in session.bank_transactions(a.id)]
            placed = session.placed([tx.item_id for tx in txs])
            rules = session.category_rules()
            cats = {c.id: c for c in session.categories()}
            moved = self._moves(session, accounts, txs, self._apart(placed, cats))
        wrong = self._not_own(txs, placed, own) - moved
        if not only_wrong:  # the other half of a move came in later (CAT-006.a)
            wrong |= {
                i
                for i in moved
                if (p := placed.get(i)) is not None
                and p.source not in CHOSEN
                and cats[p.category_id].key != OWN
            }
        done = placed.keys() - wrong
        todo = [tx for tx in txs if tx.item_id not in done]
        if only_wrong:
            todo = [tx for tx in todo if tx.item_id in wrong]
        if not todo:
            return 0
        kinds = {
            (s.account_id, s.key, s.currency): s.kind
            for s in self.instance.subscriptions.listed()
            if s.kind
        }
        rule_keys_to = {k: cats[v].key for k, v in rules.items() if v in cats}
        found: dict[int, dict[str, Any]] = {}
        rest: list[Transaction] = []
        for tx in todo:
            kind = kinds.get((tx.account_id, group_key(tx.payee, tx.payee_iban) or "", tx.currency))
            payment = Payment(
                tx.item_id,
                tx.amount_minor,
                tx.payee,
                tx.payee_iban,
                kind,
                tx.item_id in moved,
                tx.type in EARNED,
            )
            got = place(payment, own, rule_keys_to)
            if got is None:
                rest.append(tx)
            else:
                found[tx.item_id] = {"item_id": tx.item_id, "category": got[0], "source": got[1]}
        for i in range(0, len(rest), BATCH):
            found.update(self._ask(rest[i : i + BATCH], cats))
        by_scope: dict[int, list[dict[str, Any]]] = {}
        scope_of = {tx.item_id: tx.scope_id for tx in todo}
        for item_id, p in found.items():
            by_scope.setdefault(scope_of[item_id], []).append(p)
        again: dict[int, list[int]] = {}
        for item_id in sorted(wrong):
            again.setdefault(scope_of[item_id], []).append(item_id)
        for scope_id in sorted(by_scope.keys() | again.keys()):
            inputs: dict[str, Any] = {"placements": by_scope.get(scope_id, [])}
            if scope_id in again:
                inputs["again"] = again[scope_id]
            self.instance.assistant.request(PLACE, scope_id, inputs, reason)
        return len(found)

    def _ask(
        self, txs: Sequence[Transaction], cats: Mapping[int, Category]
    ) -> dict[int, dict[str, Any]]:
        """One ``ledger.categorise`` request; nothing when there is no model or no usable answer."""
        spend = [c for c in cats.values() if c.spending]
        names = {c.name.casefold(): c for c in spend}
        data = {
            "categories": [c.name for c in spend],
            "payments": [
                {"id": tx.item_id, "who": tx.payee or "", "description": tx.description}
                for tx in txs
            ],
        }
        try:
            outcome = self.instance.llm.gateway.call(CATEGORISE.name, data, ASSISTANT)
        except GatewayError:
            return {}
        if not isinstance(outcome, Answered):
            return {}
        wanted = {tx.item_id for tx in txs}
        found: dict[int, dict[str, Any]] = {}
        answers: list[Any] = list(outcome.output.get("placed") or [])
        for one in answers:
            if not isinstance(one, Mapping):
                continue
            raw: Mapping[str, Any] = one  # pyright: ignore[reportUnknownVariableType]
            item_id = raw.get("id")
            if not isinstance(item_id, int) or item_id not in wanted:
                continue
            try:
                name = check_name(str(raw.get("category") or ""))
            except CategoryRejected:
                continue
            cat = names.get(name.casefold())
            p: dict[str, Any] = {"item_id": item_id, "source": "model"}
            if cat is not None:
                p["category"] = cat.key
            else:
                p["new"] = name
            reason = str(raw.get("reason") or "").strip()
            if reason:
                p["reason"] = reason[:200]
            found[item_id] = p
        return found

    def _run_place(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        placed: list[int] = []
        made: list[int] = []
        again = [int(i) for i in call.inputs.get("again", [])]
        before: dict[str, Any] = {}
        for item_id, was in session.placed(again).items():
            found = session.bank_transaction(item_id)
            if (
                found is not None
                and found[0].scope_id == call.scope_id
                and was.source not in CHOSEN
            ):
                before[str(item_id)] = [was.category_id, was.source, was.reason]
                session.unplace(item_id)
        for p in call.inputs.get("placements", []):
            item_id = int(p["item_id"])
            found = session.bank_transaction(item_id)
            if found is None or found[0].scope_id != call.scope_id:
                continue
            if item_id in session.placed([item_id]):
                continue
            if p.get("new"):
                name = check_name(str(p["new"]))
                cat = session.category_by_key(name_key(name))
                if cat is None:
                    made.append(session.add_category(name_key(name), name, MODEL_ORIGIN, call.at))
                    cat = session.category(made[-1])
            else:
                cat = session.category_by_key(str(p.get("category")))
            if cat is None:
                continue
            reason = p.get("reason")
            session.place(Placed(item_id, cat.id, str(p["source"]), reason), call.at)
            placed.append(item_id)
        if not placed and not before:
            raise ActionRefused("there is no payment to place")
        return {"placed": placed, "made": made, "before": before}

    @staticmethod
    def _undo_place(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        for item_id in result.get("placed", []):
            session.unplace(int(item_id))
        before: Mapping[str, Any] = result.get("before") or {}
        for item_id, was in before.items():
            session.place(Placed(int(item_id), int(was[0]), str(was[1]), was[2]), call.at)
        for category_id in result.get("made", []):
            if not session.category_in_use(int(category_id)):
                session.remove_category(int(category_id))

    # ── a user's choices (CAT-001, CAT-004, BUD-002) ───────────────────────
    def _request(self, by: str, tool: str, scope_id: int, inputs: Mapping[str, Any]) -> int:
        done = self.instance.assistant.request(tool, scope_id, inputs, actor=f"user:{by}")
        if done.error or done.action_id is None:
            raise ActionRefused(done.error or "that did not work")
        return done.action_id

    def set(self, by: str, item_id: int, category_id: int | None, new: str = "") -> int:
        """Put a payment, and every payment to the same name, in a category; the action's id."""
        found = self.instance.ledger.transaction(item_id)
        if found is None:
            raise ActionRefused("there is no such payment")
        inputs: dict[str, Any] = {"item_id": item_id}
        if new.strip():
            inputs["new"] = new
        elif category_id is not None:
            inputs["category_id"] = category_id
        else:
            raise ActionRefused("pick a category")
        return self._request(by, SET, found[0].scope_id, inputs)

    def add(self, by: str, name: str) -> int:
        return self._request(by, ADD, self.instance.scopes.default_area().id, {"name": name})

    def set_limit(
        self, by: str, scope_id: int, category_id: int, minor: int | None, currency: str = ""
    ) -> int:
        inputs: dict[str, Any] = {"category_id": category_id}
        if minor is not None:
            inputs["minor"] = minor
            inputs["currency"] = currency or self.currency()
        return self._request(by, LIMIT, scope_id, inputs)

    def undo(self, by: str, action_id: int) -> None:
        assistant = self.instance.assistant
        if assistant.action(action_id).tool not in USER_TOOLS:
            raise ActionRefused("that is not a change of a category or a limit")
        assistant.undo(by, action_id)

    @staticmethod
    def _new_category(session: SqliteSession, call: Call, raw: str) -> tuple[Category, bool]:
        try:
            name = check_name(raw)
        except CategoryRejected as exc:
            raise ActionRefused(str(exc)) from None
        key = name_key(name)
        found = session.category_by_key(key)
        if found is None:
            same = [c for c in session.categories() if c.name.casefold() == name.casefold()]
            found = same[0] if same else None
        if found is not None:
            return found, False
        made = session.add_category(key, name, USER_ORIGIN, call.at)
        cat = session.category(made)
        assert cat is not None  # noqa: S101 - just added
        return cat, True

    def _run_set(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        found = session.bank_transaction(int(call.inputs["item_id"]))
        if found is None:
            raise ActionRefused("there is no such payment")
        tx = found[0]
        made = False
        if call.inputs.get("new"):
            cat, made = self._new_category(session, call, str(call.inputs["new"]))
        else:
            got = session.category(int(call.inputs["category_id"]))
            if got is None:
                raise ActionRefused("there is no such category")
            cat = got
        keys = rule_keys(tx.payee, tx.payee_iban)
        mine = set(keys)
        same: list[int] = []
        for account in session.bank_accounts():
            for other in session.bank_transactions(account.id):
                theirs = rule_keys(other.payee, other.payee_iban)
                if other.item_id == tx.item_id or (theirs and theirs[0] in mine):
                    same.append(other.item_id)
        before = session.placed(same)
        rules = session.category_rules()
        for item_id in same:
            session.place(Placed(item_id, cat.id, "user"), call.at)
        for key in keys:
            session.put_category_rule(key, cat.id, call.at)
        return {
            "item_id": tx.item_id,
            "category_id": cat.id,
            "made": cat.id if made else None,
            "moved": same,
            "before": {str(i): [p.category_id, p.source, p.reason] for i, p in before.items()},
            "rules": {k: rules.get(k) for k in keys},
        }

    @staticmethod
    def _undo_set(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        before: Mapping[str, Any] = result.get("before") or {}
        for item_id in result.get("moved", []):
            was = before.get(str(item_id))
            if was is None:
                session.unplace(int(item_id))
            else:
                session.place(Placed(int(item_id), int(was[0]), str(was[1]), was[2]), call.at)
        rules: Mapping[str, int | None] = result.get("rules") or {}
        for key, category_id in rules.items():
            session.put_category_rule(str(key), category_id, call.at)
        made = result.get("made")
        if made is not None and not session.category_in_use(int(made)):
            session.remove_category(int(made))

    def _run_add(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        try:
            name = check_name(str(call.inputs.get("name") or ""))
        except CategoryRejected as exc:
            raise ActionRefused(str(exc)) from None
        if any(c.name.casefold() == name.casefold() for c in session.categories()):
            raise ActionRefused("there is a category with that name already")
        made = session.add_category(name_key(name), name, USER_ORIGIN, call.at)
        return {"category_id": made, "name": name}

    @staticmethod
    def _undo_add(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        made = int(result["category_id"])
        if session.category_in_use(made):
            raise ActionRefused("payments are in that category now")
        session.remove_category(made)

    def _run_limit(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        category_id = int(call.inputs["category_id"])
        cat = session.category(category_id)
        if cat is None or not cat.spending:
            raise ActionRefused("there is no such category")
        found = [lim for lim in session.limits([call.scope_id]) if lim.category_id == category_id]
        old = found[0] if found else None
        minor = call.inputs.get("minor")
        new = (
            None
            if minor is None
            else Limit(call.scope_id, category_id, int(minor), str(call.inputs["currency"]))
        )
        if new == old:
            raise ActionRefused("that is its limit already")
        session.put_limit(call.scope_id, category_id, new, call.at)
        return {
            "category_id": category_id,
            "before": None if old is None else [old.minor, old.currency],
        }

    @staticmethod
    def _undo_limit(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        category_id = int(result["category_id"])
        was = result.get("before")
        old = None if was is None else Limit(call.scope_id, category_id, int(was[0]), str(was[1]))
        session.put_limit(call.scope_id, category_id, old, call.at)

    # ── the tools ──────────────────────────────────────────────────────────
    @staticmethod
    def _describe_place(call: Call) -> dict[str, str | None]:
        placed = {int(p["item_id"]) for p in call.inputs.get("placements", [])}
        return {"payments": str(len(placed | set(call.inputs.get("again", []))))}

    @staticmethod
    def _describe_set(call: Call) -> dict[str, str | None]:
        session: SqliteSession = call.session
        found = session.bank_transaction(int(call.inputs["item_id"]))
        who = found[0].payee if found else None
        if call.inputs.get("new"):
            return {"who": who, "category": str(call.inputs["new"])}
        cat = session.category(int(call.inputs.get("category_id") or 0))
        return {"who": who, "category": cat.name if cat else None}

    @staticmethod
    def _describe_add(call: Call) -> dict[str, str | None]:
        return {"category": str(call.inputs.get("name") or "")}

    @staticmethod
    def _describe_limit(call: Call) -> dict[str, str | None]:
        session: SqliteSession = call.session
        cat = session.category(int(call.inputs["category_id"]))
        minor = call.inputs.get("minor")
        return {
            "category": cat.name if cat else None,
            "minor": None if minor is None else str(minor),
        }

    def _tools(self) -> tuple[Tool, ...]:
        placement = {
            "type": "object",
            "properties": {
                "item_id": {"type": "integer", "minimum": 1},
                "category": {"type": "string", "maxLength": 60},
                "new": {"type": "string", "maxLength": 40},
                "source": {"enum": ["own", "rule", "plan", "income", "model"]},
                "reason": {"type": "string", "maxLength": 200},
            },
            "required": ["item_id", "source"],
            "additionalProperties": False,
        }

        def tool(
            name: str, text: str, schema: dict[str, Any], run: Any, inverse: Any, describe: Any
        ) -> Tool:
            return Tool(
                name,
                text,
                schema,
                Kind.ACT,
                run,
                module=MODULE,
                effect=Effect.INTERNAL,
                default_level=Level.ACT,
                inverse=inverse,
                describe=describe,
            )

        return (
            tool(
                PLACE,
                "Puts payments that have no category yet in one.",
                {
                    "type": "object",
                    "properties": {
                        "placements": {"type": "array", "items": placement},
                        "again": {"type": "array", "items": {"type": "integer", "minimum": 1}},
                    },
                    "required": ["placements"],
                    "additionalProperties": False,
                },
                self._run_place,
                self._undo_place,
                self._describe_place,
            ),
            tool(
                SET,
                "Puts a payment, and every payment to the same name, in another category.",
                {
                    "type": "object",
                    "properties": {
                        "item_id": {"type": "integer", "minimum": 1},
                        "category_id": {"type": "integer", "minimum": 1},
                        "new": {"type": "string", "minLength": 1, "maxLength": 40},
                    },
                    "required": ["item_id"],
                    "additionalProperties": False,
                },
                self._run_set,
                self._undo_set,
                self._describe_set,
            ),
            tool(
                ADD,
                "Adds a spending category.",
                {
                    "type": "object",
                    "properties": {"name": {"type": "string", "minLength": 1, "maxLength": 40}},
                    "required": ["name"],
                    "additionalProperties": False,
                },
                self._run_add,
                self._undo_add,
                self._describe_add,
            ),
            tool(
                LIMIT,
                "Sets or removes the monthly limit of a category in an area.",
                {
                    "type": "object",
                    "properties": {
                        "category_id": {"type": "integer", "minimum": 1},
                        "minor": {"type": "integer", "minimum": 1},
                        "currency": {"type": "string", "pattern": "^[A-Z]{3}$"},
                    },
                    "required": ["category_id"],
                    "additionalProperties": False,
                },
                self._run_limit,
                self._undo_limit,
                self._describe_limit,
            ),
        )
