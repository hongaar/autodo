"""VAT returns from filed invoices and the ledger (accounting/vat-reporting).

VAT-001.a/b, VAT-002.a, VAT-003.a, VAT-004.a/b, VAT-007.a/b, VAT-008.a/b, VAT-011.a, VAT-012.a,
VAT-016.a, VAT-017.a, VAT-018.a. Every value is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.vat import Length
from autodo.vat import SET_LINES, ActionRefused
from tests.fixtures.synthetic.camt import EXAMPLE_BV
from tests.fixtures.vat import Vat, as_lines, line, vat_instance

Q1 = "2027-Q1"


@pytest.fixture
def v(tmp_path: Path) -> Iterator[Vat]:
    with vat_instance(tmp_path) as found:
        yield found


def _set(v: Vat, document: int, direction: str, *lines: dict[str, object]) -> None:
    v.instance.assistant.request(
        SET_LINES,
        v.instance.archive.document(document).scope_id,
        {"document_id": document, "direction": direction, "lines": list(lines)},
        actor="user:alex",
    )


def _dutch(v: Vat) -> None:
    """The documents of VAT-008.a."""
    v.document("sales", [line("21%", "domestic", "1000.00", "210.00")], "2027-01-15")
    v.document("sales", [line("9%", "domestic", "200.00", "18.00")], "2027-02-10")
    v.document("purchase", [line("21%", "domestic", "100.00", "21.00")], "2027-03-01")
    v.document("sales", [line("21%", "domestic", "500.00", "105.00")], "2027-04-02")


def _figures(v: Vat, *codes: str) -> dict[str, tuple[int | None, int | None]]:
    result = v.instance.vat.prepare(v.bv, Q1).result
    return {c: (result[c].net_whole, result[c].vat_whole) for c in codes}


# ── filing scopes and periods (VAT-001, VAT-002) ────────────────────────────
@pytest.mark.spec("VAT-001.a")
def test_a_scope_that_enables_vat_files_returns_for_its_subtree(v: Vat) -> None:
    v.child("Projects", v.bv)
    (filer,) = v.instance.vat.filers()
    assert filer.scope.name == "Example BV"
    assert [s.name for s in filer.covered] == ["Example BV", "Projects"]
    assert filer.length is Length.QUARTER
    with pytest.raises(ActionRefused):
        v.instance.vat.prepare(v.household, Q1)


@pytest.mark.spec("VAT-001.b")
def test_a_descendant_with_its_own_list_files_its_own_return(v: Vat) -> None:
    holding = v.child("Example Holding", v.bv)
    v.enable(holding)
    filers = {f.scope.name: f for f in v.instance.vat.filers()}
    assert set(filers) == {"Example BV", "Example Holding"}
    assert [s.name for s in filers["Example BV"].covered] == ["Example BV"]
    v.document("sales", [line("21%", "domestic", "100.00", "21.00")], scope=holding)
    assert v.instance.vat.prepare(v.bv, Q1).result["1a"].net == 0
    assert v.instance.vat.prepare(holding, Q1).result["1a"].net == 10000


@pytest.mark.spec("VAT-002.a")
def test_changing_the_period(v: Vat) -> None:
    v.instance.vat.set_length("alex", v.bv, "month")
    filer = v.instance.vat.filer(v.bv)
    assert filer.length is Length.MONTH
    assert v.instance.vat.prepare(v.bv, "2027-02").period.key == "2027-02"
    with pytest.raises(ActionRefused):
        v.instance.vat.prepare(v.bv, Q1)
    assert any("alex set the VAT period of Example BV to month" in e for e in v.events())


# ── lines and the tool (VAT-003, VAT-004, VAT-007) ──────────────────────────
@pytest.mark.spec("VAT-003.a")
def test_lines_in_minor_units(v: Vat) -> None:
    invoice = v.document(None, None, amount="121.00")
    _set(v, invoice, "purchase", line("21%", "domestic", "100.00", "21.00"))
    state = v.state(invoice)
    assert state is not None and state.direction == "purchase"
    assert [(x.net, x.vat, x.rate_bp) for x in state.lines] == [(10000, 2100, 2100)]


@pytest.mark.spec("VAT-004.a")
def test_storing_and_undoing(v: Vat) -> None:
    invoice = v.document(None, None, amount="121.00")
    _set(v, invoice, "purchase", line("21%", "domestic", "100.00", "21.00"))
    (action,) = v.set_lines_actions()
    v.instance.assistant.undo("alex", action.id)
    state = v.state(invoice)
    assert state is None or state.lines == ()


@pytest.mark.spec("VAT-004.b")
def test_only_invoices_and_receipts_in_a_filing_scope(v: Vat) -> None:
    letter = v.document(None, None, amount="121.00", doc_type="letter")
    elsewhere = v.document(None, None, amount="121.00", scope=v.household)
    for document in (letter, elsewhere):
        with pytest.raises(ActionRefused) as refused:
            _set(v, document, "purchase", line("21%", "domestic", "100.00", "21.00"))
        assert str(refused.value)
        state = v.state(document)
        assert state is None or state.lines == ()


@pytest.mark.spec("VAT-007.a")
def test_vat_that_does_not_match_the_rate_is_refused(v: Vat) -> None:
    first = v.document(None, None, amount="120.00")
    second = v.document(None, None, amount="121.01")
    with pytest.raises(ActionRefused, match="rate"):
        _set(v, first, "purchase", line("21%", "domestic", "100.00", "20.00"))
    _set(v, second, "purchase", line("21%", "domestic", "100.00", "21.01"))
    state = v.state(second)
    assert state is not None and state.lines[0].vat == 2101


@pytest.mark.spec("VAT-007.b")
def test_reverse_charged_vat_and_other_currencies_are_refused(v: Vat) -> None:
    euros = v.document(None, None, amount="121.00")
    dollars = v.document(None, None, amount="121.00", currency="USD")
    with pytest.raises(ActionRefused, match="EU"):
        _set(v, euros, "purchase", line("21%", "EU", "100.00", "21.00"))
    with pytest.raises(ActionRefused, match="USD"):
        _set(v, dollars, "purchase", line("21%", "domestic", "100.00", "21.00"))


# ── the return (VAT-008, VAT-016 to VAT-018) ────────────────────────────────
@pytest.mark.spec("VAT-008.a")
def test_sales_and_purchases_in_the_netherlands(v: Vat) -> None:
    _dutch(v)
    assert _figures(v, "1a", "1b", "5a", "5b", "5c") == {
        "1a": (1000, 210),
        "1b": (200, 18),
        "5a": (None, 228),
        "5b": (None, 21),
        "5c": (None, 207),
    }
    counted = v.instance.vat.prepare(v.bv, Q1).result["1a"].contributions
    assert [c.document.doc_date.isoformat() for c in counted if c.document] == ["2027-01-15"]


@pytest.mark.spec("VAT-008.b")
def test_reverse_charge_eu_and_outside_the_eu(v: Vat) -> None:
    for direction, rate, kind, net in (
        ("purchase", "21%", "reverse charge", "1000.00"),
        ("purchase", "21%", "EU", "500.00"),
        ("purchase", "21%", "outside EU", "300.00"),
        ("sales", "21%", "reverse charge", "250.00"),
        ("sales", "0%", "EU", "800.00"),
        ("sales", "0%", "outside EU", "400.00"),
    ):
        v.document(direction, [line(rate, kind, net)], "2027-02-01")
    assert _figures(v, "2a", "4b", "4a", "1e", "3b", "3a", "5a", "5b", "5c") == {
        "2a": (1000, 210),
        "4b": (500, 105),
        "4a": (300, 63),
        "1e": (250, None),
        "3b": (800, None),
        "3a": (400, None),
        "5a": (None, 378),
        "5b": (None, 378),
        "5c": (None, 0),
    }


@pytest.mark.spec("VAT-016.a")
def test_a_sale_at_another_rate(v: Vat) -> None:
    v.document("sales", [line("6%", "domestic", "100.00", "6.00")], "2027-01-20")
    assert _figures(v, "1c") == {"1c": (100, 6)}
    (part,) = v.instance.vat.prepare(v.bv, Q1).result["1c"].contributions
    assert part.rate_bp == 600


@pytest.mark.spec("VAT-017.a")
def test_entering_private_use(v: Vat) -> None:
    v.instance.vat.enter("alex", v.bv, Q1, "1d", 30000, 6300)
    result = v.instance.vat.prepare(v.bv, Q1).result
    assert (result["1d"].net_whole, result["1d"].vat_whole, result["5a"].vat_whole) == (300, 63, 63)
    (part,) = result["1d"].contributions
    assert part.note is not None and "alex" in part.note
    assert any("alex entered private use (1d)" in e for e in v.events())


@pytest.mark.spec("VAT-018.a")
def test_a_reduction_is_capped_at_5c(v: Vat) -> None:
    _dutch(v)
    v.instance.vat.enter("alex", v.bv, Q1, "5d", 0, 15000)
    assert _figures(v, "5d", "5g") == {"5d": (None, 150), "5g": (None, 57)}
    v.instance.vat.enter("alex", v.bv, Q1, "5d", 0, 50000)
    assert _figures(v, "5d", "5g") == {"5d": (None, 207), "5g": (None, 0)}
    note = v.instance.vat.prepare(v.bv, Q1).result["5d"].note
    assert note is not None and "capped at 5c" in note
    assert any("small business scheme" in e for e in v.events())


# ── what needs attention (VAT-011, VAT-012) ─────────────────────────────────
@pytest.mark.spec("VAT-011.a")
def test_documents_that_need_attention_make_the_return_incomplete(v: Vat) -> None:
    review = v.document(None, None, "2027-02-01", amount="121.00")
    dollars = v.document(
        "sales", [line("21%", "domestic", "100.00", "21.00")], "2027-02-02", currency="USD"
    )
    undated = v.document("sales", [line("21%", "domestic", "100.00", "21.00")], "")
    prepared = v.instance.vat.prepare(v.bv, Q1)
    reasons = {a.document.item_id: a.reason for a in prepared.attention}
    assert set(reasons) == {review, dollars, undated}
    assert "needs review" in reasons[review]
    assert "USD" in reasons[dollars]
    assert "no date" in reasons[undated]
    assert prepared.result["1a"].net == 0
    assert prepared.incomplete


@pytest.mark.spec("VAT-012.a")
def test_payments_without_a_document(v: Vat) -> None:
    v.document(
        "purchase",
        [line("21%", "domestic", "100.00", "21.00")],
        "2027-01-20",
        counterparty="Example Plumbing",
    )
    grocer, paid = v.rec.statement(
        ("-60.50", "2027-02-01", "Example Grocer"),
        ("-121.00", "2027-02-03", "Example Plumbing"),
        scope=v.bv,
        iban=EXAMPLE_BV,
    )
    assert [link.state for link in v.rec.links(paid)] == ["confirmed"]
    prepared = v.instance.vat.prepare(v.bv, Q1)
    assert [t.item_id for t in prepared.unlinked] == [grocer]
    assert prepared.unlinked[0].amount_minor == -6050
    assert not prepared.incomplete


def test_lines_as_stored_match_the_extraction(v: Vat) -> None:
    raw = [line("21%", "domestic", "100.00", "21.00"), line("9%", "domestic", "50.00", "4.50")]
    invoice = v.document("sales", raw)
    state = v.state(invoice)
    assert state is not None and state.lines == as_lines(raw) and state.review is None
