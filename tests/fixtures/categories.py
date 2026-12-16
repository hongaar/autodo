"""An instance with a fake AI model and synthetic statements, for the categories and budgeting tests
(finance/categorisation, finance/budgeting). Every value is synthetic; IBANs use the bank code
``FAKE`` and are made at runtime."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import count
from pathlib import Path
from typing import Any

from autodo.instance import Instance
from autodo.ports.categories import Category
from autodo.ports.llm import ModelRequest
from tests.fixtures.llm import Rig, make_rig
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban

_serial = count(1)


def answering(by_who: Mapping[str, str]) -> Callable[[ModelRequest], dict[str, Any]]:
    """A fake ``ledger.categorise`` answer: the category named for each payment's ``who``."""

    def answer(request: ModelRequest) -> dict[str, Any]:
        data = json.loads(request.input_json)
        return {
            "confidence": 0.9,
            "placed": [
                {"id": p["id"], "category": by_who.get(p["who"], "Other"), "reason": "synthetic"}
                for p in data["payments"]
            ],
        }

    return answer


@dataclass
class Cats:
    rig: Rig
    account: str = field(default_factory=fake_iban)

    @property
    def instance(self) -> Instance:
        return self.rig.instance

    @property
    def household(self) -> int:
        return self.instance.scopes.default_area().id

    def today(self, day: str) -> None:
        self.rig.claimed.clock.now = datetime.fromisoformat(f"{day}T09:00:00").replace(tzinfo=UTC)

    def model(self, by_who: Mapping[str, str], model_class: str = "local") -> Any:
        name = f"{model_class}-cat"
        found = self.rig.model(name, answering(by_who))
        self.rig.add(name, model_class)
        return found

    def statement(
        self, *entries: Entry, account: str | None = None, scope: int | None = None
    ) -> list[int]:
        """Import one statement of ``entries`` (amounts signed); the new transaction ids."""
        n = next(_serial)
        days = sorted(e.booked for e in entries)
        stated = Statement(
            iban=account or self.account,
            id=f"CAT-{n}",
            start=days[0],
            end=days[-1],
            opening="5000.00",
            entries=list(entries),
        )
        done = self.instance.ledger.upload(
            "alex", scope or self.household, f"c-{n}.xml", camt053(stated)
        )
        result = self.instance.assistant.action(done.action_id).result if done.action_id else None
        return [int(i) for i in (result or {}).get("added") or []]

    def category_of(self, item_id: int) -> tuple[str, str] | None:
        """The category's name and the source, or ``None`` when not sorted yet."""
        found = self.instance.categories.placed([item_id]).get(item_id)
        return None if found is None else (found[0].name, found[1].source)

    def named(self, name: str) -> Category:
        (found,) = [c for c in self.instance.categories.categories() if c.name == name]
        return found


def entry(amount: str, booked: str, who: str, iban: str | None = None, text: str = "") -> Entry:
    return Entry(amount, booked, who, counterparty_iban=iban, description=text or f"Paid {who}")


@contextmanager
def categorised(tmp_path: Path) -> Iterator[Cats]:
    rig = make_rig(tmp_path / "state")
    try:
        yield Cats(rig)
    finally:
        rig.instance.close()
