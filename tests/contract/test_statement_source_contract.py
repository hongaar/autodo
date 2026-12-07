"""The statement-source port, and the CAMT.053 source that implements it (sources/camt053).

The contract part runs against every source (CAMT.053 and MT940, sources/mt940). SCM-001.a/b,
SCM-002.a/b. Every file is synthetic and built at runtime (tests/fixtures/synthetic).
"""

from __future__ import annotations

import socket
from collections.abc import Callable
from datetime import date
from typing import Any

import pytest

from autodo.adapters.statements.camt053 import Camt053Source
from autodo.adapters.statements.mt940 import Mt940Source
from autodo.ports.statements import StatementError, StatementSource
from tests.fixtures.synthetic.camt import EXAMPLE_BV, Entry, Statement, camt053, fake_iban, january
from tests.fixtures.synthetic.mt940 import mt940
from tests.fixtures.synthetic.pdf import pdf

Build = Callable[[Statement], bytes]
SOURCES: list[tuple[StatementSource, Build]] = [
    (Camt053Source(), lambda s: camt053(s)),
    (Mt940Source(), lambda s: mt940(s)),
]
IDS = [s.name for s, _ in SOURCES]


# ── the contract every statement source passes ─────────────────────────────
@pytest.mark.parametrize(("source", "build"), SOURCES, ids=IDS)
def test_declares_name_version_and_label(source: StatementSource, build: Build) -> None:
    assert source.name and source.version and source.label


@pytest.mark.parametrize(("source", "build"), SOURCES, ids=IDS)
def test_amounts_are_signed_ints(source: StatementSource, build: Build) -> None:
    (stmt,) = source.read(build(january()))
    assert all(type(e.amount_minor) is int for e in stmt.entries)
    assert [e.amount_minor for e in stmt.entries] == [-12345, 5000, -1200, -450, 250000]
    assert type(stmt.opening.amount_minor) is int and type(stmt.closing.amount_minor) is int


@pytest.mark.parametrize(("source", "build"), SOURCES, ids=IDS)
def test_refusals_are_statement_errors(source: StatementSource, build: Build) -> None:
    for junk in (b"", b"not a statement", b"\x00\x01\x02"):
        with pytest.raises(StatementError):
            source.read(junk)


@pytest.mark.parametrize(("source", "build"), SOURCES, ids=IDS)
def test_recognises_its_own_format_only(source: StatementSource, build: Build) -> None:
    assert source.recognises(build(january()))
    for other, other_build in SOURCES:
        if other is not source:
            assert not source.recognises(other_build(january()))
    assert not source.recognises(pdf("Not a statement"))


@pytest.mark.parametrize(("source", "build"), SOURCES, ids=IDS)
def test_no_network(source: StatementSource, build: Build, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_: Any, **__: Any) -> None:
        raise AssertionError("a statement source opened a connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    source.read(build(january()))


# ── reading CAMT.053 (SCM-001) ──────────────────────────────────────────────
@pytest.mark.spec("SCM-001.a")
@pytest.mark.parametrize("version", ["02", "08"])
def test_a_synthetic_abn_amro_statement(version: str) -> None:
    plumber = fake_iban()
    data = camt053(
        Statement(
            entries=[
                Entry(
                    "-123.45",
                    "2027-01-20",
                    "Example Plumbing",
                    plumber,
                    "Invoice 2027-001",
                    "REF-1",
                ),
                Entry("50.00", "2027-01-25", "Example Customer", description="Payment 17"),
            ]
        ),
        version=version,
    )
    (stmt,) = Camt053Source().read(data)
    assert (stmt.iban, stmt.currency, stmt.statement_id) == (EXAMPLE_BV, "EUR", "2027-01")
    assert (stmt.start, stmt.end) == (date(2027, 1, 1), date(2027, 1, 31))
    assert (stmt.opening.amount_minor, stmt.closing.amount_minor) == (100000, 92655)
    debit, credit = stmt.entries
    assert (debit.booked, debit.amount_minor, debit.currency) == (date(2027, 1, 20), -12345, "EUR")
    assert (debit.counterparty, debit.counterparty_iban) == ("Example Plumbing", plumber)
    assert (debit.description, debit.ref, debit.position) == ("Invoice 2027-001", "REF-1", 1)
    assert (credit.amount_minor, credit.counterparty, credit.description) == (
        5000,
        "Example Customer",
        "Payment 17",
    )


@pytest.mark.spec("SCM-001.b")
def test_pending_entries_are_left_out() -> None:
    data = camt053(
        Statement(
            entries=[
                Entry("-10.00", description="one"),
                Entry("-20.00", description="pending", status="PDNG"),
                Entry("-30.00", description="three"),
            ]
        )
    )
    (stmt,) = Camt053Source().read(data)
    assert [(e.description, e.position) for e in stmt.entries] == [("one", 1), ("three", 3)]


def test_several_statements_and_overdrawn_balances() -> None:
    other = fake_iban()
    data = camt053(january(), Statement(iban=other, id="B-1", opening="-5.00", entries=[]))
    first, second = Camt053Source().read(data)
    assert (first.iban, second.iban) == (EXAMPLE_BV, other)
    assert second.opening.amount_minor == -500 and second.entries == ()


# ── refusing malformed and unsafe files (SCM-002) ───────────────────────────
@pytest.mark.spec("SCM-002.a")
def test_a_file_that_is_not_a_camt053_statement() -> None:
    source = Camt053Source()
    with pytest.raises(StatementError, match="not XML"):
        source.read(pdf("Not a statement"))
    other = (
        b'<?xml version="1.0"?><Document xmlns="urn:iso:std:iso:20022:tech:xsd:pain.001.001.09"/>'
    )
    with pytest.raises(StatementError, match=r"not a CAMT\.053 statement"):
        source.read(other)
    no_amount = camt053(january()).replace(b'<Amt Ccy="EUR">123.45</Amt>', b"", 1)
    with pytest.raises(StatementError, match="entry 1 has no amount"):
        source.read(no_amount)
    no_balance = camt053(january()).replace(b"<Cd>CLBD</Cd>", b"<Cd>XXXX</Cd>")
    with pytest.raises(StatementError, match="closing balance of statement 2027-01 is missing"):
        source.read(no_balance)


@pytest.mark.spec("SCM-002.b")
def test_unsafe_xml_is_refused(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    secret = tmp_path / "secret.txt"
    secret.write_text("do not read")
    opened: list[str] = []
    real_open = open

    def watch(path: Any, *args: Any, **kwargs: Any) -> Any:
        opened.append(str(path))
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", watch)
    external = f'<!DOCTYPE Document [<!ENTITY x SYSTEM "file://{secret}">]>'
    laughs = (
        '<!DOCTYPE Document [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">'
        '<!ENTITY c "&b;&b;&b;&b;&b;&b;&b;&b;&b;&b;">]>'
    )
    for prolog, ref in ((external, "&x;"), (laughs, "&c;")):
        data = camt053(january(), prolog=prolog).replace(b"Invoice 2027-001", ref.encode(), 1)
        with pytest.raises(StatementError, match="DTD"):
            Camt053Source().read(data)
    assert str(secret) not in opened
