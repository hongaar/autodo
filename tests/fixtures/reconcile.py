"""An instance with two areas, synthetic invoices filed directly and statements imported, for the
reconciliation tests (accounting/reconciliation). Every value is synthetic."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from decimal import Decimal
from itertools import count
from pathlib import Path
from typing import Any

from autodo.core.archive.fields import FILE
from autodo.core.objects import ObjectStore
from autodo.core.reconciliation import PAYS
from autodo.instance import Instance
from autodo.ports.assistant import Link, State
from autodo.reconciliation import MATCH
from tests.fixtures.instance import Claimed, claim
from tests.fixtures.synthetic.camt import EXAMPLE_HOUSEHOLD, Entry, Statement, camt053

_serial = count(1)


@dataclass
class Rec:
    claimed: Claimed
    household: int
    bv: int
    statements: dict[str, Decimal] = field(default_factory=dict[str, Decimal])

    @property
    def instance(self) -> Instance:
        return self.claimed.instance

    def invoice(
        self,
        counterparty: str,
        amount: str,
        day: str,
        scope: int | None = None,
        doc_type: str = "invoice",
        currency: str = "EUR",
        review: str | None = None,
    ) -> int:
        """File a document through ``archive.file`` as ``alex``; its item id."""
        scope_id = scope or self.household
        n = next(_serial)
        source = self.instance.scopes.add_item(
            "user:alex", scope_id, "note", f"Synthetic note {n}", "user"
        )
        data = f"%PDF-1.4 synthetic document {n}".encode()
        sha = ObjectStore(self.instance.backend, self.instance.keys).put(data)
        inputs: dict[str, Any] = {
            "source_item": source,
            "file_key": "file",
            "filename": f"document-{n}.pdf",
            "mime": "application/pdf",
            "object_sha": sha,
            "size": len(data),
            "fields": {
                "type": doc_type,
                "title": f"{doc_type.title()} {n} {counterparty}",
                "date": day,
                "counterparty": counterparty,
                "amount": amount,
                "currency": currency,
                "end_date": "",
            },
        }
        if review is not None:
            inputs["review"] = review
        done = self.instance.assistant.request(FILE, scope_id, inputs, actor="user:alex")
        assert done.result is not None, done.error
        return int(done.result["document_id"])

    def statement(
        self,
        *entries: tuple[str, str, str],
        scope: int | None = None,
        iban: str = EXAMPLE_HOUSEHOLD,
        currency: str = "EUR",
    ) -> list[int]:
        """Import ``(amount, booked, counterparty)`` entries as ``alex``; the new transactions'
        item ids, in order."""
        n = next(_serial)
        opening = self.statements.get(f"{iban}{currency}", Decimal("1000.00"))
        stated = Statement(
            iban=iban,
            currency=currency,
            id=f"S-{n}",
            start="2027-01-01",
            end="2027-12-31",
            opening=f"{opening:.2f}",
            entries=[
                Entry(a, b, c, description=f"Payment {n}-{i}", ref=f"R-{n}-{i}")
                for i, (a, b, c) in enumerate(entries)
            ],
        )
        closing = opening + sum((Decimal(a) for a, _, _ in entries), Decimal(0))
        self.statements[f"{iban}{currency}"] = closing
        done = self.instance.ledger.upload(
            "alex", scope or self.household, "s.xml", camt053(stated)
        )
        assert done.action_id is not None
        result = self.instance.assistant.action(done.action_id).result or {}
        return [int(i) for i in result.get("added") or []]

    def links(self, item_id: int) -> list[Link]:
        with self.instance.store.session() as session:
            return [link for link in session.links_of(item_id) if link.type == PAYS]

    def matches(self) -> list[int]:
        """The applied ``reconciliation.match`` actions."""
        with self.instance.store.session() as session:
            found = session.actions(states=[State.APPLIED], limit=200)
        return [a.id for a in found if a.tool == MATCH]


@contextmanager
def reconciled(tmp_path: Path) -> Iterator[Rec]:
    claimed = claim(tmp_path / "state")
    scopes = claimed.instance.scopes
    household = scopes.add_scope("alex", "Household", None).id
    bv = scopes.add_scope("alex", "Example BV", None).id
    try:
        yield Rec(claimed, household, bv)
    finally:
        claimed.instance.close()
