"""An instance with three areas for the net worth tests (finance/net-worth): ``Household`` with its
child ``Kids``, and ``Example BV``. Every value is synthetic."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from autodo.instance import Instance
from autodo.net_worth import Overview
from autodo.ports.fx_rates import RateSource
from tests.fixtures.instance import Claimed, claim
from tests.fixtures.synthetic.camt import EXAMPLE_HOUSEHOLD, Entry, Statement, camt053


@dataclass
class Worth:
    claimed: Claimed
    household: int
    kids: int
    bv: int

    @property
    def instance(self) -> Instance:
        return self.claimed.instance

    def holding(self, name: str, kind: str = "asset", currency: str = "EUR", scope: int = 0) -> int:
        return self.instance.net_worth.add_holding(
            "alex", scope or self.household, name, kind, currency
        )

    def value(
        self, holding: int, on: str, amount: str, currency: str = "EUR", note: str = ""
    ) -> int:
        return self.instance.net_worth.record("alex", holding, on, currency, amount, note=note)

    def pension(self, holding: int, on: str, payout: str, start: str, capital: str = "") -> int:
        return self.instance.net_worth.record(
            "alex", holding, on, "EUR", capital, payout=payout, payout_from=start
        )

    def statement(
        self,
        end: str,
        opening: str,
        *amounts: str,
        iban: str = EXAMPLE_HOUSEHOLD,
        scope: int = 0,
        name: str = "statement.xml",
    ) -> int | None:
        """Import one statement closing on ``end`` as ``alex``; the import's action id."""
        stated = Statement(
            iban=iban,
            id=f"S-{end}",
            start=f"{end[:8]}01",
            end=end,
            opening=opening,
            entries=[
                Entry(a, end, "Example Grocer", description=f"Payment {i}", ref=f"R-{end}-{i}")
                for i, a in enumerate(amounts)
            ],
        )
        done = self.instance.ledger.upload("alex", scope or self.household, name, camt053(stated))
        return done.action_id

    def page(self, on: str, scope: int | None = None) -> Overview:
        return self.instance.net_worth.overview(
            self.household if scope is None else scope, date.fromisoformat(on)
        )


@contextmanager
def worth(tmp_path: Path, fx_source: RateSource | None = None) -> Iterator[Worth]:
    claimed = claim(tmp_path / "state", fx_source=fx_source)
    scopes = claimed.instance.scopes
    household = scopes.add_scope("alex", "Household", None).id
    kids = scopes.add_scope("alex", "Kids", household).id
    bv = scopes.add_scope("alex", "Example BV", None).id
    try:
        yield Worth(claimed, household, kids, bv)
    finally:
        claimed.instance.close()
