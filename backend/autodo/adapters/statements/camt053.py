"""CAMT.053 statement files (sources/camt053, SCM-001, SCM-002).

Reads ISO 20022 ``camt.053.001.02`` and later: per statement the account, period, booked opening
and closing balances, and the booked entries. Only standard elements are read, so any bank's
export works; ABN AMRO's is the one the fixtures follow. The parser never loads a DTD, resolves an
entity or reaches the network, and a file that declares a DTD is refused outright.
"""

from __future__ import annotations

import re
from datetime import date

from lxml import etree
from lxml.etree import _Element as Element  # pyright: ignore[reportPrivateUsage]

from autodo.core.ledger.money import MoneyRejected, to_minor
from autodo.ports.statements import Balance, Entry, Statement, StatementError

NAME = "camt053"
VERSION = "camt053-1"
LABEL = "CAMT.053"
_NS = re.compile(r"^\{urn:iso:std:iso:20022:tech:xsd:camt\.053\.001\.(\d{2})\}Document$")
_DTD = re.compile(rb"<!\s*(DOCTYPE|ENTITY)", re.IGNORECASE)
_OPENING = ("OPBD", "PRCD")
_CLOSING = ("CLBD",)


def _parser() -> etree.XMLParser:
    return etree.XMLParser(
        resolve_entities=False,
        load_dtd=False,
        no_network=True,
        dtd_validation=False,
        huge_tree=False,
        remove_comments=True,
        remove_pis=True,
    )


def _day(raw: str | None) -> date | None:
    if raw is None:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        raise StatementError(f"“{raw}” is not a date") from None


class Camt053Source:
    """The CAMT.053 :class:`~autodo.ports.statements.StatementSource`."""

    name = NAME
    version = VERSION
    label = LABEL

    def recognises(self, data: bytes) -> bool:
        return data.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"<")

    def read(self, data: bytes) -> list[Statement]:
        if _DTD.search(data):
            raise StatementError("the file declares a DTD or entities, which is not allowed")
        try:
            root = etree.fromstring(data, _parser())
        except etree.XMLSyntaxError:
            raise StatementError("the file is not a CAMT.053 statement (it is not XML)") from None
        if root.getroottree().docinfo.doctype:
            raise StatementError("the file declares a DTD, which is not allowed")
        found = _NS.match(str(root.tag))
        if found is None or int(found.group(1)) < 2:
            raise StatementError("the file is not a CAMT.053 statement")
        r = _Reader(str(root.tag)[1:].split("}")[0])
        statements = r.all(root, "BkToCstmrStmt/Stmt")
        if not statements:
            raise StatementError("the file holds no statement")
        position = 0
        out: list[Statement] = []
        for number, stmt in enumerate(statements, 1):
            parsed, position = r.statement(stmt, number, position)
            out.append(parsed)
        return out


class _Reader:
    def __init__(self, ns: str) -> None:
        self.ns = {"c": ns}

    def _path(self, path: str) -> str:
        return "/".join(f"c:{p}" if p and p[0].isalpha() else p for p in path.split("/"))

    def all(self, node: Element, path: str) -> list[Element]:
        return list(node.findall(self._path(path), self.ns))

    def one(self, node: Element, path: str) -> Element | None:
        return node.find(self._path(path), self.ns)

    def text(self, node: Element, path: str) -> str | None:
        found = self.one(node, path)
        if found is None or found.text is None:
            return None
        return found.text.strip() or None

    def day(self, node: Element, path: str) -> date | None:
        return _day(self.text(node, f"{path}/Dt") or self.text(node, f"{path}/DtTm"))

    def money(self, node: Element, what: str, currency: str | None) -> tuple[int, str]:
        amt = self.one(node, "Amt")
        side = self.text(node, "CdtDbtInd")
        if amt is None or not (amt.text or "").strip():
            raise StatementError(f"{what} has no amount")
        ccy = str(amt.get("Ccy") or currency or "").strip().upper()
        if not ccy:
            raise StatementError(f"{what} has no currency")
        if side not in ("CRDT", "DBIT"):
            raise StatementError(f"{what} is neither a credit nor a debit")
        try:
            minor = to_minor(str(amt.text), ccy)
        except MoneyRejected as exc:
            raise StatementError(f"{what}: {exc}") from None
        if minor < 0:
            raise StatementError(f"{what} has a negative amount")
        return (-minor if side == "DBIT" else minor), ccy

    def balance(self, stmt: Element, codes: tuple[str, ...], what: str, ccy: str) -> Balance:
        for code in codes:
            for bal in self.all(stmt, "Bal"):
                if self.text(bal, "Tp/CdOrPrtry/Cd") == code:
                    minor, currency = self.money(bal, what, ccy)
                    on = self.day(bal, "Dt")
                    if on is None:
                        raise StatementError(f"{what} has no date")
                    return Balance(minor, currency, on)
        raise StatementError(f"{what} is missing")

    def statement(self, stmt: Element, number: int, position: int) -> tuple[Statement, int]:
        sid = self.text(stmt, "Id") or str(number)
        label = f"statement {sid}"
        iban = (self.text(stmt, "Acct/Id/IBAN") or "").replace(" ", "").upper()
        reference = "" if iban else self.text(stmt, "Acct/Id/Othr/Id") or ""
        if not (iban or reference):
            raise StatementError(f"{label} has no account number")
        ccy = (self.text(stmt, "Acct/Ccy") or "").upper()
        opening = self.balance(stmt, _OPENING, f"the opening balance of {label}", ccy)
        ccy = ccy or opening.currency
        closing = self.balance(stmt, _CLOSING, f"the closing balance of {label}", ccy)
        entries: list[Entry] = []
        for ntry in self.all(stmt, "Ntry"):
            position += 1
            status = self.text(ntry, "Sts/Cd") or self.text(ntry, "Sts")
            if status != "BOOK":
                continue
            entries.append(self.entry(ntry, position, ccy))
        start = _day(self.text(stmt, "FrToDt/FrDtTm"))
        end = _day(self.text(stmt, "FrToDt/ToDtTm"))
        found = Statement(
            iban,
            ccy,
            sid,
            start,
            end,
            opening,
            closing,
            tuple(entries),
            reference=reference,
            number=reference,
            name=self.text(stmt, "Acct/Nm") or "",
        )
        return found, position

    def entry(self, ntry: Element, position: int, ccy: str) -> Entry:
        what = f"entry {position}"
        minor, currency = self.money(ntry, what, ccy)
        if currency != ccy:
            raise StatementError(f"{what} is in {currency}, not in the account's {ccy}")
        booked = self.day(ntry, "BookgDt")
        if booked is None:
            raise StatementError(f"{what} has no booking date")
        party = "Cdtr" if minor < 0 else "Dbtr"
        tx = self.one(ntry, "NtryDtls/TxDtls")
        name = iban = None
        texts: list[str] = []
        if tx is not None:
            who = self.one(tx, f"RltdPties/{party}")
            if who is not None:
                name = self.text(who, "Nm") or self.text(who, "Pty/Nm")
            iban = self.text(tx, f"RltdPties/{party}Acct/Id/IBAN")
            texts = [t for t in (u.text for u in self.all(tx, "RmtInf/Ustrd")) if t and t.strip()]
            if not texts:
                ref = self.text(tx, "RmtInf/Strd/CdtrRefInf/Ref")
                texts = [ref] if ref else []
            if not texts:
                extra = self.text(tx, "AddtlTxInf")
                texts = [extra] if extra else []
        if not texts:
            extra = self.text(ntry, "AddtlNtryInf")
            texts = [extra] if extra else []
        description = " ".join(" ".join(t.split()) for t in texts)
        return Entry(
            position,
            booked,
            self.day(ntry, "ValDt"),
            minor,
            currency,
            name,
            iban.replace(" ", "").upper() if iban else None,
            description,
            self.text(ntry, "AcctSvcrRef"),
        )
