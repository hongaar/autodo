"""An instance whose ``Example BV`` files VAT returns, with synthetic invoices filed directly, for
the VAT tests (accounting/vat-reporting). Every value is synthetic."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import count
from pathlib import Path
from typing import Any

from autodo.core.archive.fields import FILE
from autodo.core.objects import ObjectStore
from autodo.core.vat import Kind, Line, VatState, money, parse_rate
from autodo.instance import Instance
from autodo.ports.assistant import State
from autodo.vat import SET_LINES
from tests.fixtures.areas import area
from tests.fixtures.reconcile import Rec, reconciled
from tests.fixtures.scopes import line as said

_serial = count(1)


def line(rate: str, kind: str, net: str, vat: str = "0.00") -> dict[str, Any]:
    """A VAT line as ``document.extract_fields`` keeps it: minor units and basis points."""

    def minor(text: str) -> int:
        negative = text.startswith("-")
        whole, _, part = text.lstrip("-").partition(".")
        value = int(whole) * 100 + int(part.ljust(2, "0"))
        return -value if negative else value

    return {"rate_bp": parse_rate(rate), "kind": kind, "net": minor(net), "vat": minor(vat)}


def as_lines(raw: list[dict[str, Any]]) -> tuple[Line, ...]:
    return tuple(Line(r["rate_bp"], Kind(r["kind"]), r["net"], r["vat"]) for r in raw)


@dataclass
class Vat:
    rec: Rec

    @property
    def instance(self) -> Instance:
        return self.rec.instance

    @property
    def bv(self) -> int:
        return self.rec.bv

    @property
    def household(self) -> int:
        return self.rec.household

    def enable(self, scope_id: int) -> None:
        self.instance.scopes.set_modules("alex", scope_id, ["vat"])

    def area(self, name: str) -> int:
        return area(self.instance, name).id

    def document(
        self,
        direction: str | None,
        lines: list[dict[str, Any]] | None,
        day: str = "2027-01-15",
        *,
        amount: str | None = None,
        scope: int | None = None,
        counterparty: str = "Example Customer",
        currency: str = "EUR",
        doc_type: str = "invoice",
    ) -> int:
        """File an invoice whose extraction gave ``direction`` and ``lines``; its item id.

        The amount defaults to the lines' total; ``None`` lines mean the answer had none.
        """
        if amount is None:
            total = sum(r["net"] + r["vat"] for r in lines or [])
            amount = money(total)
        vat = None if lines is None else {"direction": direction, "lines": lines}
        return self._file(counterparty, amount, day, scope or self.bv, doc_type, currency, vat)

    def _file(
        self,
        counterparty: str,
        amount: str,
        day: str,
        scope: int,
        doc_type: str,
        currency: str,
        vat: dict[str, Any] | None,
    ) -> int:
        """``archive.file`` as ``alex``, with the extraction's VAT when given (ARC-013)."""
        n = next(_serial)
        source = self.instance.scopes.add_item("user:alex", scope, "note", f"Synthetic {n}", "user")
        data = f"%PDF-1.4 synthetic VAT document {n}".encode()
        sha = ObjectStore(self.instance.backend, self.instance.keys).put(data)
        inputs: dict[str, Any] = {
            "source_item": source,
            "file_key": "file",
            "filename": f"vat-document-{n}.pdf",
            "mime": "application/pdf",
            "object_sha": sha,
            "size": len(data),
            "fields": {
                "type": doc_type,
                "title": f"{doc_type.title()} V{n} {counterparty}",
                "date": day,
                "counterparty": counterparty,
                "amount": amount,
                "currency": currency,
                "end_date": "",
            },
        }
        if vat is not None:
            inputs["vat"] = vat
        done = self.instance.assistant.request(FILE, scope, inputs, actor="user:alex")
        assert done.result is not None, done.error
        return int(done.result["document_id"])

    def state(self, document_id: int) -> VatState | None:
        with self.instance.store.session() as session:
            return session.vat_state(document_id)

    def set_lines_actions(self) -> list[Any]:
        with self.instance.store.session() as session:
            found = session.actions(states=[State.APPLIED], limit=200)
        return [a for a in found if a.tool == SET_LINES]

    def events(self) -> list[str]:
        with self.instance.store.session() as session:
            return [said(e) for e in session.list_events(0, 200)]


@contextmanager
def vat_instance(tmp_path: Path) -> Iterator[Vat]:
    with reconciled(tmp_path) as rec:
        found = Vat(rec)
        assert found.instance.assistant  # declares the modules (SCP-014)
        found.enable(rec.bv)
        yield found
