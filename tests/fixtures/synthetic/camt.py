"""Synthetic CAMT.053 statement files in ABN AMRO's layout (ledger, sources/camt053).

Every account number is either a public documentation IBAN or generated at runtime with the
fictional bank code ``FAKE`` (constitution P2). Amounts are written as decimal text; the builder
works out the closing balance with integer arithmetic unless a test gives one.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from itertools import count
from xml.sax.saxutils import escape

# Public example IBANs from bank and standards documentation (allowed by the guardrail lint).
EXAMPLE_BV = "NL91ABNA0417164300"
EXAMPLE_HOUSEHOLD = "NL02ABNA0123456789"

NS = "urn:iso:std:iso:20022:tech:xsd:camt.053.001.{version}"
_serial = count(1)


def fake_iban(n: int | None = None) -> str:
    """A valid Dutch IBAN with the fictional bank code ``FAKE``, made at runtime."""
    number = f"{n if n is not None else next(_serial):010d}"
    bban = "FAKE" + number
    digits = "".join(str(int(ch, 36)) for ch in bban + "NL00")
    check = 98 - int(digits) % 97
    return f"NL{check:02d}{bban}"


@dataclass(frozen=True)
class Entry:
    """One entry: ``amount`` is signed decimal text, negative for a debit."""

    amount: str
    booked: str = "2027-01-05"
    counterparty: str | None = "Example Plumbing"
    counterparty_iban: str | None = None
    description: str = "Invoice 2027-001"
    ref: str | None = None
    status: str = "BOOK"
    value: str | None = None


@dataclass
class Statement:
    iban: str = EXAMPLE_BV
    currency: str = "EUR"
    id: str = "2027-01"
    start: str = "2027-01-01"
    end: str = "2027-01-31"
    opening: str = "1000.00"
    entries: list[Entry] = field(default_factory=list[Entry])
    closing: str | None = None
    """The closing balance; ``None`` adds up the booked entries."""
    other: str | None = None
    """The account's identification when it has no IBAN (SCM-003)."""

    def closing_text(self) -> str:
        if self.closing is not None:
            return self.closing
        total = Decimal(self.opening) + sum(
            (Decimal(e.amount) for e in self.entries if e.status == "BOOK"), Decimal(0)
        )
        places = len(self.opening.split(".")[1]) if "." in self.opening else 0
        return f"{total:.{places}f}"


def _amount(text: str) -> tuple[str, str]:
    value = Decimal(text)
    return (str(abs(value)) if "." in text else str(abs(int(value)))), (
        "DBIT" if value < 0 else "CRDT"
    )


def _balance(code: str, text: str, currency: str, day: str) -> str:
    amount, side = _amount(text)
    return (
        f"<Bal><Tp><CdOrPrtry><Cd>{code}</Cd></CdOrPrtry></Tp>"
        f'<Amt Ccy="{currency}">{amount}</Amt><CdtDbtInd>{side}</CdtDbtInd>'
        f"<Dt><Dt>{day}</Dt></Dt></Bal>"
    )


def _entry(e: Entry, currency: str, version: str) -> str:
    amount, side = _amount(e.amount)
    status = f"<Sts><Cd>{e.status}</Cd></Sts>" if version >= "08" else f"<Sts>{e.status}</Sts>"
    party = "Cdtr" if side == "DBIT" else "Dbtr"
    parties = ""
    if e.counterparty is not None or e.counterparty_iban is not None:
        name = f"<Nm>{escape(e.counterparty)}</Nm>" if e.counterparty is not None else ""
        who = (
            f"<{party}><Pty>{name}</Pty></{party}>"
            if version >= "08"
            else f"<{party}>{name}</{party}>"
        )
        account = (
            f"<{party}Acct><Id><IBAN>{e.counterparty_iban}</IBAN></Id></{party}Acct>"
            if e.counterparty_iban
            else ""
        )
        parties = f"<RltdPties>{who}{account}</RltdPties>"
    ref = f"<AcctSvcrRef>{escape(e.ref)}</AcctSvcrRef>" if e.ref else ""
    return (
        f'<Ntry><Amt Ccy="{currency}">{amount}</Amt><CdtDbtInd>{side}</CdtDbtInd>{status}'
        f"<BookgDt><Dt>{e.booked}</Dt></BookgDt><ValDt><Dt>{e.value or e.booked}</Dt></ValDt>"
        f"{ref}<BkTxCd><Domn><Cd>PMNT</Cd></Domn></BkTxCd>"
        f"<NtryDtls><TxDtls>{parties}"
        f"<RmtInf><Ustrd>{escape(e.description)}</Ustrd></RmtInf></TxDtls></NtryDtls>"
        f"<AddtlNtryInf>SEPA {escape(e.description)}</AddtlNtryInf></Ntry>"
    )


def _statement(s: Statement, version: str) -> str:
    entries = "".join(_entry(e, s.currency, version) for e in s.entries)
    number = f"<IBAN>{s.iban}</IBAN>" if s.other is None else f"<Othr><Id>{s.other}</Id></Othr>"
    return (
        f"<Stmt><Id>{escape(s.id)}</Id><ElctrncSeqNb>1</ElctrncSeqNb>"
        f"<CreDtTm>{s.end}T23:00:00</CreDtTm>"
        f"<FrToDt><FrDtTm>{s.start}T00:00:00</FrDtTm><ToDtTm>{s.end}T23:59:59</ToDtTm></FrToDt>"
        f"<Acct><Id>{number}</Id><Ccy>{s.currency}</Ccy>"
        f"<Svcr><FinInstnId><BIC>ABNANL2A</BIC></FinInstnId></Svcr></Acct>"
        f"{_balance('OPBD', s.opening, s.currency, s.start)}"
        f"{_balance('CLBD', s.closing_text(), s.currency, s.end)}"
        f"{entries}</Stmt>"
    )


def camt053(*statements: Statement, version: str = "02", prolog: str = "") -> bytes:
    """A CAMT.053 file holding ``statements``."""
    body = "".join(_statement(s, version) for s in statements)
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>{prolog}'
        f'<Document xmlns="{NS.format(version=version)}"><BkToCstmrStmt>'
        f"<GrpHdr><MsgId>SYNTH-{version}</MsgId><CreDtTm>2027-02-01T08:00:00</CreDtTm></GrpHdr>"
        f"{body}</BkToCstmrStmt></Document>"
    ).encode()


def january(iban: str = EXAMPLE_BV, refs: bool = True) -> Statement:
    """Five January entries, the first two in the second half of the month."""
    rows = [
        ("-123.45", "2027-01-20", "Example Plumbing", "Invoice 2027-001"),
        ("50.00", "2027-01-25", "Example Customer", "Payment 17"),
        ("-12.00", "2027-01-03", "Example Grocer", "Groceries"),
        ("-4.50", "2027-01-04", "Example Cafe", "Coffee"),
        ("2500.00", "2027-01-10", "Example Employer", "Salary January"),
    ]
    return Statement(
        iban=iban,
        id="2027-01",
        entries=[
            Entry(a, d, c, description=t, ref=f"REF-{d}-{i}" if refs else None)
            for i, (a, d, c, t) in enumerate(rows)
        ],
    )
