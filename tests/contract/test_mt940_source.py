"""The MT940 statement source (sources/mt940).

SMT-001.a/b/d, SMT-002.a/b (SMT-001.c is an import, in tests/integration/test_ledger.py). Every
file is synthetic and built at runtime (tests/fixtures/synthetic).
"""

from __future__ import annotations

from datetime import date

import pytest

from autodo.adapters.statements.mt940 import Mt940Source
from autodo.ports.statements import StatementError
from tests.fixtures.synthetic.camt import EXAMPLE_BV, Entry, Statement, fake_iban, january
from tests.fixtures.synthetic.mt940 import mt940


# ── reading MT940 (SMT-001) ─────────────────────────────────────────────────
@pytest.mark.spec("SMT-001.a")
def test_an_ing_style_statement_with_structured_details() -> None:
    plumber = fake_iban()
    data = mt940(
        Statement(
            entries=[
                Entry("-123.45", "2027-01-20", "Example Plumbing", plumber, "Invoice 2027-001"),
                Entry("50.00", "2027-01-25", "Example Customer", description="Payment 17"),
            ]
        )
    )
    (stmt,) = Mt940Source().read(data)
    assert (stmt.iban, stmt.currency, stmt.statement_id) == (EXAMPLE_BV, "EUR", "2027-01")
    assert (stmt.start, stmt.end) == (date(2027, 1, 1), date(2027, 1, 31))
    assert (stmt.opening.amount_minor, stmt.closing.amount_minor) == (100000, 92655)
    debit, credit = stmt.entries
    assert (debit.booked, debit.amount_minor, debit.currency) == (date(2027, 1, 20), -12345, "EUR")
    assert (debit.counterparty, debit.counterparty_iban) == ("Example Plumbing", plumber)
    assert (debit.description, debit.ref, debit.position) == ("Invoice 2027-001", None, 1)
    assert (credit.amount_minor, credit.counterparty, credit.description) == (
        5000,
        "Example Customer",
        "Payment 17",
    )


def test_long_structured_details_wrap_over_lines() -> None:
    long = "Invoice 2027-001 for the repair of the kitchen sink and the bathroom tap"
    data = mt940(
        Statement(entries=[Entry("-1.00", counterparty="Example Plumbing", description=long)])
    )
    assert b"\r\n:86:" in data and data.count(b"\r\n") > 8
    (entry,) = Mt940Source().read(data)[0].entries
    assert (entry.counterparty, entry.description) == ("Example Plumbing", long)


def test_value_date_and_booking_date_across_a_year_end() -> None:
    data = mt940(Statement(entries=[Entry("-1.00", "2027-01-02", value="2026-12-31")]))
    (entry,) = Mt940Source().read(data)[0].entries
    assert (entry.booked, entry.value) == (date(2027, 1, 2), date(2026, 12, 31))


def test_reversals_and_cntp_details() -> None:
    other = fake_iban()
    text = (
        ":20:X\r\n:25:NL91ABNA0417164300 EUR\r\n:28C:7\r\n:60F:C270101EUR10,00\r\n"
        ":61:2701050105RC2,50N123NONREF//B1\r\n"
        f":86:/CNTP/{other}/FAKENL2A/Example Shop/Utrecht/REMI/STRD/CUR/REF-2027-001/\r\n"
        ":62F:C270131EUR7,50\r\n-\r\n"
    )
    (stmt,) = Mt940Source().read(text.encode())
    (entry,) = stmt.entries
    assert (stmt.iban, stmt.statement_id, entry.amount_minor) == (EXAMPLE_BV, "7", -250)
    assert (entry.counterparty, entry.counterparty_iban) == ("Example Shop", other)
    assert entry.description == "REF-2027-001"


@pytest.mark.spec("SMT-001.b")
def test_free_text_details_and_no_booking_date() -> None:
    data = mt940(
        Statement(
            entries=[
                Entry(
                    "-4.50",
                    "2027-01-04",
                    "Example Cafe",
                    description="Coffee and a croissant at the station",
                )
            ]
        ),
        structured=False,
        entry_date=False,
    )
    assert data.count(b"\r\n") > 7  # the details run over several lines
    (entry,) = Mt940Source().read(data)[0].entries
    assert entry.description == "Example Cafe Coffee and a croissant at the station"
    assert (entry.booked, entry.value) == (date(2027, 1, 4), date(2027, 1, 4))
    assert (entry.counterparty, entry.counterparty_iban) == (None, None)


@pytest.mark.spec("SMT-001.d")
def test_a_latin_1_file() -> None:
    data = mt940(
        Statement(entries=[Entry("-3.20", counterparty="Café Example")]), encoding="latin-1"
    )
    assert "é".encode("latin-1") in data
    (entry,) = Mt940Source().read(data)[0].entries
    assert entry.counterparty == "Café Example"


# ── refusing malformed files (SMT-002) ──────────────────────────────────────
@pytest.mark.spec("SMT-002.a")
def test_files_that_are_not_complete_mt940_statements() -> None:
    source = Mt940Source()
    whole = mt940(january())
    no_closing = b"".join(line for line in whole.splitlines(True) if b":62F:" not in line)
    with pytest.raises(StatementError, match="closing balance of statement 2027-01 is missing"):
        source.read(no_closing)
    no_amount = whole.replace(b"D123,45", b"D", 1)
    with pytest.raises(StatementError, match="entry 1 has no amount"):
        source.read(no_amount)
    with pytest.raises(StatementError, match="not an MT940 statement"):
        source.read(b"just some text\r\n")


@pytest.mark.spec("SMT-002.b")
def test_an_account_that_is_not_an_iban() -> None:
    data = mt940(january()).replace(f":25:{EXAMPLE_BV}EUR".encode(), b":25:417164300")
    with pytest.raises(
        StatementError, match=r"account of statement 2027-01 \(417164300\) is not an IBAN"
    ):
        Mt940Source().read(data)
