"""Net worth on an instance: holdings added by hand, their valuations, pensions, and the overview
that adds the ledger's bank balances (finance/net-worth).

Every holding and valuation is added through a tool, ``net_worth.add_holding`` or
``net_worth.record_valuation``, as an action of the user who added it, so it is in the action log
and can be undone (NW-007, constitution P16). A valuation is never edited: a correction is a new
one (NW-002, P4). Totals are per currency (NW-004, P10). Only while the exchange rates connection is
on, the page adds a total converted into the reporting currency, naming every rate it used (NW-009).
Nothing here moves money or calls a model (P3).
"""

from __future__ import annotations

from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.archive.fields import DOCUMENT_KIND
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Tool
from autodo.core.fx import NoRate
from autodo.core.ledger.money import MoneyRejected, exponent, to_minor, to_text
from autodo.core.net_worth import (
    ASSET,
    HOLDING_KIND,
    KINDS,
    LIABILITY,
    MAX_NAME,
    PENSION,
    Totals,
    is_stale,
    payouts,
    signed,
    totals,
    value_on,
)
from autodo.core.objects import ObjectStore
from autodo.core.scopes.modules import Module
from autodo.hand_accounts import HandAccounts
from autodo.ports.fx_rates import Rate
from autodo.ports.net_worth import Balance, Holding, Valuation

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

MODULE = "net_worth"
DESCRIPTION = "Net worth: what you own and owe, and your pensions, with the ledger's bank balances."
ADD_HOLDING = "net_worth.add_holding"
RECORD_VALUATION = "net_worth.record_valuation"
SOURCE = "net_worth"
DAY = r"^\d{4}-\d{2}-\d{2}$"


class NetWorthRejected(ValueError):
    """A holding or valuation that cannot be added. The message is user-facing."""


# Each refusal names its field in a whole sentence, so each has its own Dutch text (#157).
BAD_DAY = {
    "date": "the date: a date like 2027-01-31, please",
    "payout_from": "the payout's start date: a date like 2027-01-31, please",
}
BAD_AMOUNT = {"value": "the value: {problem}", "payout": "the yearly payout: {problem}"}
NEGATIVE = {
    "value": "the value: {amount} is negative; enter the amount without a sign",
    "payout": "the yearly payout: {amount} is negative; enter the amount without a sign",
}
VALUATIONS_LEFT = {
    "one": "{name} still has 1 valuation; undo the valuation first",
    "other": "{name} still has {left} valuations; undo the valuations first",
}


def _day(raw: object, field: str) -> date:
    try:
        return date.fromisoformat(str(raw))
    except ValueError:
        raise NetWorthRejected(BAD_DAY[field]) from None


def _amount(raw: object, currency: str, field: str) -> int:
    """Non-negative decimal text in ``currency`` to minor units (NW-002.c)."""
    text = str(raw).strip()
    try:
        minor = to_minor(text, currency)
    except MoneyRejected as exc:
        raise NetWorthRejected(BAD_AMOUNT[field].format(problem=exc)) from None
    if minor < 0 or text.startswith("-"):
        raise NetWorthRejected(NEGATIVE[field].format(amount=text))
    return minor


@dataclass(frozen=True, slots=True)
class Line:
    """One line of the net worth page, with where its number comes from (NW-008)."""

    kind: str
    """``account``, ``asset``, ``liability`` or ``pension``."""
    id: int
    """The account id, or the holding's item id."""
    scope_id: int
    scope: str
    name: str
    currency: str
    minor: int | None
    """The balance, the value, the amount owed, or a pension's capital; ``None``: none on the
    page's date."""
    on: date | None
    stale: bool
    statement_row: int | None = None
    filename: str | None = None
    number: str | None = None
    """A bank account's IBAN, or the number its bank shows."""
    payout_minor: int | None = None
    payout_from: date | None = None


@dataclass(frozen=True, slots=True)
class Converted:
    """The totals converted into the reporting currency, and the rates used (NW-009)."""

    currency: str
    assets: int
    liabilities: int
    rates: tuple[Rate, ...]

    @property
    def net(self) -> int:
        return self.assets - self.liabilities


@dataclass(frozen=True, slots=True)
class Overview:
    """The net worth page for some scopes on a date (NW-003 to NW-006)."""

    day: date
    scope_id: int | None
    included: tuple[str, ...]
    """The names of the scopes the page includes (NW-010)."""
    accounts: tuple[Line, ...]
    assets: tuple[Line, ...]
    liabilities: tuple[Line, ...]
    pensions: tuple[Line, ...]
    totals: tuple[Totals, ...]
    payouts: tuple[tuple[str, int], ...]
    """The expected yearly pension payouts per currency (NW-006)."""
    converted: Converted | None = None
    """The converted total while the exchange rates connection is on (NW-009)."""
    unconverted: tuple[str, ...] = ()
    """Why there is no converted total: the currencies without a usable rate (NW-009.b)."""


@dataclass(frozen=True, slots=True)
class HoldingView:
    holding: Holding
    valuations: tuple[Valuation, ...]
    documents: Mapping[int, str]
    """The titles of the documents the valuations name (NW-008.a)."""


class NetWorthService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.by_hand = HandAccounts(instance)

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    # ── the module and its tools (NW-001, NW-007) ───────────────────────────
    def module(self) -> Module:
        return Module(
            MODULE,
            DESCRIPTION,
            tools=(self._add_tool(), self._record_tool(), *self.by_hand.tools()),
        )

    def _add_tool(self) -> Tool:
        return Tool(
            ADD_HOLDING,
            "Adds an asset, a liability or a pension to the net worth of an area.",
            {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "minLength": 1, "maxLength": MAX_NAME},
                    "kind": {"enum": list(KINDS)},
                    "currency": {"type": "string", "pattern": "^[A-Z]{3}$"},
                },
                "required": ["name", "kind", "currency"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._add,
            module=MODULE,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._unadd,
            describe=lambda call: {"name": str(call.inputs.get("name", ""))},
        )

    def _record_tool(self) -> Tool:
        return Tool(
            RECORD_VALUATION,
            "Records a holding's value on a date; a pension's yearly payout and its start date.",
            {
                "type": "object",
                "properties": {
                    "holding_id": {"type": "integer"},
                    "on": {"type": "string", "pattern": DAY},
                    "currency": {"type": "string", "pattern": "^[A-Z]{3}$"},
                    "amount": {"type": "string", "maxLength": 32},
                    "payout": {"type": "string", "maxLength": 32},
                    "payout_from": {"type": "string", "pattern": DAY},
                    "note": {"type": "string", "maxLength": 500},
                    "document_id": {"type": "integer"},
                },
                "required": ["holding_id", "on", "currency"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._record,
            module=MODULE,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._unrecord,
            describe=lambda call: {"date": str(call.inputs.get("on", ""))},
        )

    @staticmethod
    def _check_holding(name: str, kind: str, currency: str) -> tuple[str, str, str]:
        name = " ".join(name.split())
        if not name or len(name) > MAX_NAME:
            raise NetWorthRejected(f"a holding needs a name of 1 to {MAX_NAME} characters")
        if kind not in KINDS:
            raise NetWorthRejected(
                f"“{kind}” is not a kind of holding: asset, liability or pension"
            )
        code = currency.strip().upper()
        try:
            exponent(code)
        except MoneyRejected as exc:
            raise NetWorthRejected(str(exc)) from None
        return name, kind, code

    def _add(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        name, kind, currency = self._check_holding(
            str(call.inputs["name"]), str(call.inputs["kind"]), str(call.inputs["currency"])
        )
        item_id = session.add_item(call.scope_id, HOLDING_KIND, name, SOURCE, call.actor, call.at)
        session.add_holding(item_id, kind, currency)
        return {"item_id": item_id, "name": name, "kind": kind, "currency": currency}

    @staticmethod
    def _unadd(call: Call, result: Mapping[str, Any]) -> None:
        """Remove the holding, unless valuations that are not undone remain (NW-007.b)."""
        session: SqliteSession = call.session
        item_id = int(result["item_id"])
        left = session.live_valuations(item_id)
        if left:
            name = str(result.get("name") or "")
            form = VALUATIONS_LEFT["one" if left == 1 else "other"]
            raise NetWorthRejected(form.format(name=name, left=left))
        session.delete_item(item_id, call.at.at)

    def _valuation_fields(
        self, session: SqliteSession, holding: Holding, inputs: Mapping[str, Any]
    ) -> tuple[date, int | None, int | None, date | None, str, int | None]:
        """The checked fields of a valuation, or a refusal with its reason (NW-002.c, NW-006)."""
        currency = str(inputs["currency"]).strip().upper()
        if currency != holding.currency:
            raise NetWorthRejected(
                f"{holding.name} is in {holding.currency}, so its value can't be in {currency}"
            )
        on = _day(inputs["on"], "date")
        raw_amount = str(inputs.get("amount") or "").strip()
        raw_payout = str(inputs.get("payout") or "").strip()
        raw_from = str(inputs.get("payout_from") or "").strip()
        amount = _amount(raw_amount, currency, "value") if raw_amount else None
        payout: int | None = None
        payout_from: date | None = None
        if holding.kind == PENSION:
            if not raw_payout or not raw_from:
                raise NetWorthRejected(
                    "a pension needs its expected yearly payout and the date the payout starts"
                )
            payout = _amount(raw_payout, currency, "payout")
            payout_from = _day(raw_from, "payout_from")
        else:
            if amount is None:
                raise NetWorthRejected("a value needs an amount")
            if raw_payout or raw_from:
                raise NetWorthRejected("only a pension has a yearly payout")
        raw_document: object = inputs.get("document_id")
        document = raw_document if isinstance(raw_document, int) else None
        if document is not None:
            item = session.get_item(document)
            if item is None or item.kind != DOCUMENT_KIND or item.deleted_at is not None:
                raise NetWorthRejected("there is no such document")
        note = " ".join(str(inputs.get("note") or "").split())
        return on, amount, payout, payout_from, note, document

    def _record(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        holding = session.holding(int(call.inputs["holding_id"]))
        if holding is None:
            raise NetWorthRejected("there is no such holding")
        on, amount, payout, payout_from, note, document = self._valuation_fields(
            session, holding, call.inputs
        )
        by = call.actor.removeprefix("user:")
        made = session.add_valuation(
            holding.id, on, amount, payout, payout_from, note, document, by, call.at.at
        )
        return {"item_id": holding.id, "valuation_id": made}

    @staticmethod
    def _unrecord(call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        session.delete_valuation(int(result["valuation_id"]), call.at.at)

    # ── a user's own actions (NW-001, NW-002) ───────────────────────────────
    def add_holding(self, by: str, scope_id: int, name: str, kind: str, currency: str) -> int:
        """Add a holding as ``by``'s action; its item id."""
        name, kind, currency = self._check_holding(name, kind, currency)
        self.instance.scopes.scope(scope_id)
        done = self.instance.assistant.request(
            ADD_HOLDING,
            scope_id,
            {"name": name, "kind": kind, "currency": currency},
            actor=f"user:{by}",
        )
        assert done.result is not None  # noqa: S101 - a user's action is applied or raises
        return int(done.result["item_id"])

    def record(
        self,
        by: str,
        holding_id: int,
        on: str,
        currency: str,
        amount: str = "",
        payout: str = "",
        payout_from: str = "",
        note: str = "",
        document_id: int | None = None,
    ) -> int:
        """Record a valuation as ``by``'s action; its id. Checked first, so a refused valuation
        records nothing (NW-002.c)."""
        holding = self.holding(holding_id)
        if holding is None:
            raise NetWorthRejected("there is no such holding")
        inputs: dict[str, Any] = {
            "holding_id": holding.id,
            "on": on.strip(),
            "currency": currency.strip().upper(),
        }
        for key, value in (("amount", amount), ("payout", payout), ("payout_from", payout_from)):
            if value.strip():
                inputs[key] = value.strip()
        if note.strip():
            inputs["note"] = note.strip()[:500]
        if document_id is not None:
            inputs["document_id"] = document_id
        with self._session() as session:
            self._valuation_fields(session, holding, inputs)
        done = self.instance.assistant.request(
            RECORD_VALUATION, holding.scope_id, inputs, actor=f"user:{by}"
        )
        assert done.result is not None  # noqa: S101 - a user's action is applied or raises
        return int(done.result["valuation_id"])

    # ── reading (NW-002 to NW-008) ──────────────────────────────────────────
    def today(self) -> date:
        return self.instance.clock().date()

    def holding(self, holding_id: int) -> Holding | None:
        with self._session() as session:
            return session.holding(holding_id)

    def holding_view(self, holding_id: int) -> HoldingView | None:
        with self._session() as session:
            found = session.holding(holding_id)
            if found is None:
                return None
            valuations = session.valuations([found.id])
            documents: dict[int, str] = {}
            for v in valuations:
                if v.document_id is not None and v.document_id not in documents:
                    item = session.get_item(v.document_id)
                    if item is not None and item.deleted_at is None:
                        documents[v.document_id] = item.title
        return HoldingView(found, tuple(valuations), documents)

    def documents(self, scope_id: int) -> list[tuple[int, str]]:
        """The documents of an area a valuation can name as its source (NW-008)."""
        with self._session() as session:
            found = session.items(DOCUMENT_KIND)
        return [(i.id, i.title) for i in found if i.scope_id == scope_id]

    def statement_file(self, row: int) -> tuple[str, bytes] | None:
        """A statement's file exactly as it was imported (NW-008.a, LED-011)."""
        with self._session() as session:
            found = session.bank_statement_file(row)
        if found is None:
            return None
        filename, sha = found
        return filename, ObjectStore(self.instance.backend, self.instance.keys).get(sha)

    def overview(self, scope_id: int | None, day: date) -> Overview:
        """The page for one area, or all areas (NW-010), on ``day``."""
        all_scopes = self.instance.scopes.scopes()
        ids = None if scope_id is None else [self.instance.scopes.scope(scope_id).id]
        names = {s.id: s.name for s in all_scopes}
        included = tuple(s.name for s in all_scopes if ids is None or s.id in ids)
        with self._session() as session:
            balances = session.bank_balances_on(ids, day)
            holdings = session.holdings(ids)
            valuations = session.valuations([h.id for h in holdings]) if holdings else []
        accounts = tuple(self._account_line(b, names, day) for b in balances)
        worths = self.by_hand.worths(holdings, day)
        by_holding: dict[int, list[Valuation]] = {}
        for v in valuations:
            by_holding.setdefault(v.holding_id, []).append(v)
        lines = [self._holding_line(h, by_holding.get(h.id, []), names, day) for h in holdings]
        lines = [
            replace(line, minor=worths[line.id].minor) if line.id in worths else line
            for line in lines
        ]
        counted = [(a.currency, a.minor) for a in accounts if a.minor is not None]
        counted += [
            (line.currency, signed(line.kind, line.minor))
            for line in lines
            if line.kind != PENSION and line.minor is not None
        ]
        pensions = tuple(line for line in lines if line.kind == PENSION)
        found = totals(counted)
        converted, unconverted = self._convert(found, day)
        return Overview(
            day,
            scope_id,
            included,
            accounts,
            tuple(line for line in lines if line.kind == ASSET),
            tuple(line for line in lines if line.kind == LIABILITY),
            pensions,
            tuple(found),
            tuple(
                payouts(
                    [(p.currency, p.payout_minor) for p in pensions if p.payout_minor is not None]
                )
            ),
            converted,
            unconverted,
        )

    def _convert(
        self, found: Sequence[Totals], day: date
    ) -> tuple[Converted | None, tuple[str, ...]]:
        """Each currency's assets and liabilities converted on ``day`` and summed, or the
        reasons there is no converted total (NW-009). Nothing while exchange rates are off."""
        fx = self.instance.fx_rates
        if not found or not fx.enabled():
            return None, ()
        target = fx.reporting_currency()
        assets = owed = 0
        used: dict[str, Rate] = {}
        missing: dict[str, None] = {}
        for t in found:
            try:
                own = fx.convert(t.assets, t.currency, target, day)
                owe = fx.convert(t.liabilities, t.currency, target, day)
            except NoRate as exc:
                missing[str(exc)] = None
                continue
            assets += own.minor
            owed += owe.minor
            for r in (*own.rates, *owe.rates):
                used[r.currency] = r
        if missing:
            return None, tuple(missing)
        return Converted(target, assets, owed, tuple(used[c] for c in sorted(used))), ()

    @staticmethod
    def _account_line(b: Balance, names: Mapping[int, str], day: date) -> Line:
        return Line(
            "account",
            b.account_id,
            b.scope_id,
            names.get(b.scope_id, "?"),
            b.name or b.number,
            b.currency,
            b.balance_minor,
            b.on,
            b.on is not None and is_stale(b.on, day),
            statement_row=b.statement_row,
            filename=b.filename,
            number=b.number or None,
        )

    @staticmethod
    def _holding_line(
        h: Holding, valuations: Sequence[Valuation], names: Mapping[int, str], day: date
    ) -> Line:
        found = value_on(valuations, day)
        return Line(
            h.kind,
            h.id,
            h.scope_id,
            names.get(h.scope_id, "?"),
            h.name,
            h.currency,
            None if found is None else found.amount_minor,
            None if found is None else found.on,
            found is not None and is_stale(found.on, day),
            payout_minor=None if found is None else found.payout_minor,
            payout_from=None if found is None else found.payout_from,
        )


def money(minor: int | None, currency: str) -> str:
    """Minor units as decimal text, for the pages; empty for ``None``."""
    return "" if minor is None else to_text(minor, currency)


__all__ = [
    "ADD_HOLDING",
    "RECORD_VALUATION",
    "Converted",
    "HoldingView",
    "Line",
    "NetWorthRejected",
    "NetWorthService",
    "Overview",
    "money",
]
