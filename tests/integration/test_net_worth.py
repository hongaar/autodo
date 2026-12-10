"""Holdings, valuations, pensions and the net worth overview (finance/net-worth).

NW-001.a, NW-002.a/b/c, NW-003.a/b, NW-004.a, NW-010.a, NW-006.a, NW-007.a/b, NW-008.b. Every value
is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from autodo.core.net_worth import HOLDING_KIND, Totals
from autodo.net_worth import ADD_HOLDING, RECORD_VALUATION, NetWorthRejected
from autodo.ports.assistant import State
from autodo.scopes import ActionRefused
from tests.fixtures.net_worth import Worth, worth


@pytest.fixture
def w(tmp_path: Path) -> Iterator[Worth]:
    with worth(tmp_path) as found:
        yield found


def _actions(w: Worth, tool: str) -> list[int]:
    with w.instance.store.session() as session:
        found = session.actions(states=[State.APPLIED], limit=200)
    return [a.id for a in found if a.tool == tool]


def _value(w: Worth, name: str, on: str) -> int | None:
    page = w.page(on)
    (line,) = [x for x in (*page.assets, *page.liabilities, *page.pensions) if x.name == name]
    return line.minor


# ── holdings (NW-001) ───────────────────────────────────────────────────────
@pytest.mark.spec("NW-001.a")
def test_adding_a_holding(w: Worth) -> None:
    held = w.holding("Example Savings")
    with w.instance.store.session() as session:
        item = session.get_item(held)
    assert item is not None
    assert (item.kind, item.scope_id, item.title) == (HOLDING_KIND, w.household, "Example Savings")
    assert "net_worth" in {m.name for m in w.instance.scopes.modules.all()}
    (line,) = w.page("2027-03-01").assets
    assert (line.name, line.minor, line.currency) == ("Example Savings", None, "EUR")
    (action,) = _actions(w, ADD_HOLDING)
    assert w.instance.assistant.action(action).actor == "user:alex"


@pytest.mark.spec("NW-001.a")
def test_a_holding_needs_a_name_a_kind_and_a_currency(w: Worth) -> None:
    for name, kind, currency in (
        ("", "asset", "EUR"),
        ("x" * 121, "asset", "EUR"),
        ("Example Boat", "vehicle", "EUR"),
        ("Example Boat", "asset", "EUX"),
    ):
        with pytest.raises(NetWorthRejected):
            w.holding(name, kind, currency)
    assert w.instance.net_worth.overview(None, date(2027, 1, 1)).assets == ()


# ── valuations (NW-002) ─────────────────────────────────────────────────────
@pytest.mark.spec("NW-002.a")
def test_the_value_on_a_date(w: Worth) -> None:
    fund = w.holding("Example Fund")
    w.value(fund, "2027-01-31", "1000.00")
    w.value(fund, "2027-03-31", "1100.00")
    (first,) = w.page("2027-02-15").assets
    (second,) = w.page("2027-04-01").assets
    assert (first.minor, first.on) == (100000, date(2027, 1, 31))
    assert (second.minor, second.on) == (110000, date(2027, 3, 31))
    (before,) = w.page("2027-01-30").assets
    assert before.minor is None


@pytest.mark.spec("NW-002.b")
def test_a_correction_is_a_new_valuation(w: Worth) -> None:
    fund = w.holding("Example Fund")
    w.value(fund, "2027-03-31", "1100.00")
    w.value(fund, "2027-03-31", "1010.00", note="Corrected")
    assert _value(w, "Example Fund", "2027-04-01") == 101000
    view = w.instance.net_worth.holding_view(fund)
    assert view is not None
    assert [(v.amount_minor, v.recorded_by) for v in view.valuations] == [
        (101000, "alex"),
        (110000, "alex"),
    ]
    assert all(v.recorded_at is not None for v in view.valuations)


@pytest.mark.spec("NW-002.c")
def test_valuations_that_are_refused(w: Worth) -> None:
    fund = w.holding("Example Fund")
    for amount, currency in (("-5.00", "EUR"), ("1.234", "EUR"), ("100.00", "USD")):
        with pytest.raises(NetWorthRejected) as refused:
            w.value(fund, "2027-01-31", amount, currency)
        assert str(refused.value)
    view = w.instance.net_worth.holding_view(fund)
    assert view is not None
    assert view.valuations == ()
    assert _actions(w, RECORD_VALUATION) == []


# ── bank balances (NW-003) ──────────────────────────────────────────────────
@pytest.mark.spec("NW-003.a")
def test_the_balance_on_a_date(w: Worth) -> None:
    w.statement("2027-01-31", "1000.00")
    w.statement("2027-02-28", "1000.00", "-123.45", "50.00")
    (first,) = w.page("2027-02-15").accounts
    (second,) = w.page("2027-03-01").accounts
    assert (first.minor, first.on) == (100000, date(2027, 1, 31))
    assert (second.minor, second.on) == (92655, date(2027, 2, 28))


@pytest.mark.spec("NW-003.a")
def test_statements_of_an_undone_import_do_not_count(w: Worth) -> None:
    w.statement("2027-01-31", "1000.00")
    february = w.statement("2027-02-28", "1000.00", "-123.45", "50.00")
    assert february is not None
    w.instance.assistant.undo("alex", february)
    (line,) = w.page("2027-03-01").accounts
    assert (line.minor, line.on) == (100000, date(2027, 1, 31))


@pytest.mark.spec("NW-003.b")
def test_an_account_without_a_balance_yet(w: Worth) -> None:
    w.statement("2027-02-28", "1000.00")
    w.value(w.holding("Example Savings"), "2027-01-01", "10.00")
    page = w.page("2027-02-15")
    (line,) = page.accounts
    assert (line.minor, line.on) == (None, None)
    assert page.totals == (Totals("EUR", 1000, 0),)


@pytest.mark.spec("NW-003.a")
def test_a_negative_balance_counts_as_a_liability(w: Worth) -> None:
    w.statement("2027-01-31", "-250.00")
    assert w.page("2027-02-01").totals == (Totals("EUR", 0, 25000),)


# ── totals per currency (NW-004) ────────────────────────────────────────────
@pytest.mark.spec("NW-004.a")
def test_totals_in_two_currencies(w: Worth) -> None:
    w.statement("2027-02-28", "1000.00", "-123.45", "50.00")
    w.value(w.holding("Example Savings"), "2027-02-01", "5000.00")
    w.value(w.holding("Example Mortgage", "liability"), "2027-02-01", "200000.00")
    w.value(w.holding("Example Brokerage", currency="USD"), "2027-02-01", "1000.00", "USD")
    w.holding("Example Car")
    page = w.page("2027-03-01")
    eur, usd = page.totals
    assert (eur.currency, eur.assets, eur.liabilities, eur.net) == (
        "EUR",
        592655,
        20000000,
        -19407345,
    )
    assert (usd.currency, usd.assets, usd.liabilities, usd.net) == ("USD", 100000, 0, 100000)
    (car,) = [a for a in page.assets if a.name == "Example Car"]
    assert car.minor is None


# ── areas (NW-010) ──────────────────────────────────────────────────────────
@pytest.mark.spec("NW-010.a")
def test_one_area_or_all(w: Worth) -> None:
    w.holding("Example Savings")
    w.holding("Example Kids Savings", scope=w.kids)
    w.holding("Example BV Car", scope=w.bv)
    page = w.page("2027-03-01")
    assert {a.name for a in page.assets} == {"Example Savings"}
    assert {a.scope for a in page.assets} == {"Household"}
    assert page.included == ("Household",)
    everything = w.instance.net_worth.overview(None, date(2027, 3, 1))
    assert len(everything.assets) == 3
    assert set(everything.included) == {"Household", "Kids", "Example BV"}


@pytest.mark.spec("NW-010.a")
def test_an_unknown_scope_is_refused(w: Worth) -> None:
    with pytest.raises(ActionRefused):
        w.instance.net_worth.overview(9999, date(2027, 3, 1))


# ── pensions (NW-006) ───────────────────────────────────────────────────────
@pytest.mark.spec("NW-006.a")
def test_pensions_are_shown_apart(w: Worth) -> None:
    w.value(w.holding("Example Savings"), "2027-01-01", "5000.00")
    fund = w.holding("Example Pension Fund", "pension")
    state = w.holding("Example State Pension", "pension")
    w.pension(fund, "2027-01-01", "12000.00", "2055-07-01", capital="150000.00")
    w.pension(state, "2027-01-01", "9000.00", "2056-03-01")
    page = w.page("2027-03-01")
    by_name = {p.name: p for p in page.pensions}
    assert (
        by_name["Example Pension Fund"].payout_minor,
        by_name["Example Pension Fund"].payout_from,
    ) == (
        1200000,
        date(2055, 7, 1),
    )
    assert by_name["Example Pension Fund"].minor == 15000000
    assert (
        by_name["Example State Pension"].payout_minor,
        by_name["Example State Pension"].minor,
    ) == (
        900000,
        None,
    )
    assert page.payouts == (("EUR", 2100000),)
    assert page.totals == (Totals("EUR", 500000, 0),)


@pytest.mark.spec("NW-006.a")
def test_a_pension_needs_its_payout_and_start(w: Worth) -> None:
    fund = w.holding("Example Pension Fund", "pension")
    with pytest.raises(NetWorthRejected):
        w.value(fund, "2027-01-01", "150000.00")
    savings = w.holding("Example Savings")
    with pytest.raises(NetWorthRejected):
        w.pension(savings, "2027-01-01", "100.00", "2055-01-01", capital="10.00")


# ── the tools (NW-007) ──────────────────────────────────────────────────────
@pytest.mark.spec("NW-007.a")
def test_undoing_a_valuation(w: Worth) -> None:
    fund = w.holding("Example Fund")
    w.value(fund, "2027-01-31", "1000.00")
    w.value(fund, "2027-03-31", "1100.00")
    first, second = sorted(_actions(w, RECORD_VALUATION))
    assert first < second
    w.instance.assistant.undo("alex", second)
    assert _value(w, "Example Fund", "2027-04-01") == 100000
    assert w.instance.assistant.action(second).state is State.UNDONE


@pytest.mark.spec("NW-007.b")
def test_undoing_a_holding(w: Worth) -> None:
    car = w.holding("Example Car")
    w.value(car, "2027-01-31", "8000.00")
    (added,) = _actions(w, ADD_HOLDING)
    (valued,) = _actions(w, RECORD_VALUATION)
    with pytest.raises(ActionRefused) as refused:
        w.instance.assistant.undo("alex", added)
    assert "valuation" in str(refused.value)
    w.instance.assistant.undo("alex", valued)
    w.instance.assistant.undo("alex", added)
    assert w.page("2027-03-01").assets == ()
    assert w.instance.net_worth.holding(car) is None


@pytest.mark.spec("NW-007.a")
def test_the_tools_are_declared_internal_and_undoable(w: Worth) -> None:
    for name in (ADD_HOLDING, RECORD_VALUATION):
        tool = w.instance.assistant.tool(name)
        assert (tool.effect.value if tool.effect else None, tool.default_level) == (
            "internal",
            tool.default_level,
        )
        assert tool.default_level is not None
        assert tool.default_level.value == "act_with_undo"
        assert tool.inverse is not None


# ── stale values (NW-008) ───────────────────────────────────────────────────
@pytest.mark.spec("NW-008.b")
def test_stale_values_are_marked(w: Worth) -> None:
    w.value(w.holding("Example House"), "2026-01-15", "300000.00")
    w.value(w.holding("Example Fund"), "2027-03-31", "1000.00")
    w.statement("2026-03-31", "10.00")
    page = w.page("2027-04-01")
    stale = {a.name: a.stale for a in page.assets}
    assert stale == {"Example House": True, "Example Fund": False}
    (account,) = page.accounts
    assert account.stale


@pytest.mark.spec("NW-008.a")
def test_from_a_number_to_its_source(w: Worth) -> None:
    from tests.fixtures.synthetic.camt import EXAMPLE_HOUSEHOLD

    w.statement("2027-02-28", "1000.00", "-1.00", name="statement-2027-02.xml")
    fund = w.holding("Example Fund")
    paper = w.instance.scopes.add_item(
        "user:alex", w.household, "document", "Example Fund statement 2027", "user"
    )
    w.instance.net_worth.record("alex", fund, "2027-03-31", "EUR", "1000.00", document_id=paper)
    overview = w.page("2027-04-01")
    (account,) = overview.accounts
    assert account.filename == "statement-2027-02.xml" and account.statement_row is not None
    found = w.instance.net_worth.statement_file(account.statement_row)
    assert found is not None and found[0] == "statement-2027-02.xml"
    assert f"<IBAN>{EXAMPLE_HOUSEHOLD}</IBAN>".encode() in found[1]
    view = w.instance.net_worth.holding_view(fund)
    assert view is not None
    (valuation,) = view.valuations
    assert valuation.recorded_by == "alex" and valuation.recorded_at is not None
    assert view.documents == {paper: "Example Fund statement 2027"}
