"""An instance with two areas and synthetic statements of payments that come back, for the
subscriptions tests (finance/subscriptions). Every value is synthetic; IBANs use the bank code
``FAKE`` and are made at runtime."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from itertools import count
from pathlib import Path
from typing import Any

from autodo.core.archive.fields import FILE
from autodo.core.objects import ObjectStore
from autodo.instance import Instance
from autodo.ports.subscriptions import Subscription
from autodo.ports.todos import Todo
from tests.fixtures.reconcile import Rec, reconciled
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban

_serial = count(1)


@dataclass
class Subs:
    rec: Rec
    account: str = field(default_factory=fake_iban)
    ibans: dict[str, str] = field(default_factory=dict[str, str])

    @property
    def instance(self) -> Instance:
        return self.rec.instance

    @property
    def household(self) -> int:
        return self.rec.household

    def today(self, day: str) -> None:
        self.rec.claimed.clock.now = datetime.fromisoformat(f"{day}T09:00:00").replace(tzinfo=UTC)

    def added(self, day: str, since: str) -> None:
        """Add the account on ``day``, with one payment on ``since`` as its history."""
        now = self.rec.claimed.clock.now
        self.today(day)
        self.statement("Example Bakery", ("4.20", since))
        self.rec.claimed.clock.now = now

    def iban(self, name: str) -> str:
        return self.ibans.setdefault(name, fake_iban())

    def statement(self, name: str, *paid: tuple[str, str], by_iban: bool = True) -> list[int]:
        """Import one statement of ``(amount, booked)`` payments to ``name``; the new items."""
        n = next(_serial)
        iban = self.iban(name) if by_iban else None
        days = sorted(d for _, d in paid)
        stated = Statement(
            iban=self.account,
            id=f"SUB-{n}",
            start=days[0] if days else "2026-01-01",
            end=days[-1] if days else "2026-01-31",
            opening="5000.00",
            entries=[
                Entry(f"-{a}", d, name, counterparty_iban=iban, description=f"Plan {n}-{i}")
                for i, (a, d) in enumerate(paid)
            ],
        )
        return self.upload(camt053(stated))

    def upload(self, data: bytes) -> list[int]:
        done = self.instance.ledger.upload("alex", self.household, f"s-{next(_serial)}.xml", data)
        result = self.instance.assistant.action(done.action_id).result if done.action_id else None
        return [int(i) for i in (result or {}).get("added") or []]

    def contract(
        self,
        counterparty: str,
        title: str,
        end: str,
        terms: dict[str, Any] | None = None,
        doc_type: str = "contract",
    ) -> int:
        """File a contract through ``archive.file`` as ``alex``, with the terms an extraction
        would give (SUB-011); its item id."""
        n = next(_serial)
        source = self.instance.scopes.add_item(
            "user:alex", self.household, "note", f"Synthetic note {n}", "user"
        )
        data = f"%PDF-1.4 synthetic contract {n}".encode()
        sha = ObjectStore(self.instance.backend, self.instance.keys).put(data)
        inputs: dict[str, Any] = {
            "source_item": source,
            "file_key": "file",
            "filename": f"contract-{n}.pdf",
            "mime": "application/pdf",
            "object_sha": sha,
            "size": len(data),
            "fields": {
                "type": doc_type,
                "title": title,
                "date": "2026-02-01",
                "counterparty": counterparty,
                "amount": "",
                "currency": "",
                "end_date": end,
            },
        }
        if terms is not None:
            inputs["terms"] = terms
        done = self.instance.assistant.request(FILE, self.household, inputs, actor="user:alex")
        assert done.result is not None, done.error
        return int(done.result["document_id"])

    def all(self) -> list[Subscription]:
        with self.instance.store.session() as session:
            return session.subscriptions()

    def named(self, name: str) -> Subscription:
        (found,) = [s for s in self.all() if s.name == name]
        return found

    def todos(self, title: str) -> list[Todo]:
        return [t for t in self.instance.todos.todos() if t.title == title and not t.closed]

    def facts(self, sub: Subscription) -> list[tuple[str, str]]:
        with self.instance.store.session() as session:
            return [
                (f.fact_key or "", f.value or "")
                for f in session.keyed_facts()
                if f.source == f"subscription:{sub.item_id}"
            ]


def monthly(*days: str, amount: str = "13.99") -> tuple[tuple[str, str], ...]:
    return tuple((amount, d) for d in days)


@contextmanager
def subscribed(tmp_path: Path) -> Iterator[Subs]:
    with reconciled(tmp_path) as rec:
        found = Subs(rec)
        found.today("2026-12-15")
        assert found.instance.assistant  # declares the modules
        found.instance.assistant.set_level("alex", rec.household, "todo.create", "act_with_undo")
        yield found


def day(text: str) -> date:
    return date.fromisoformat(text)
