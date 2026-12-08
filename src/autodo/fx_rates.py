"""Exchange rates on an instance (finance/fx-rates): the opt-in ECB connection, the reporting
currency, the daily fetch, and converting amounts.

While the connection is off, nothing is sent for exchange rates (FX-001, constitution P1). The
job ``fx-rates-fetch`` fetches every currency's rates and records each fetch with its answer as
received (FX-003, FX-004, P4). Conversions use the rule in :mod:`autodo.core.fx` (FX-006,
FX-007). Nothing here moves money or calls a model.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from datetime import date
from typing import TYPE_CHECKING

from autodo.core.fx import EUR, MAX_AGE, Conversion, convert, fetch_start, usable
from autodo.core.jobs import JobFailed, JobSkipped
from autodo.core.ledger.money import MoneyRejected, exponent
from autodo.ports.fx_rates import Fetch, FetchFailed, Rate, RateSource

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

JOB = "fx-rates-fetch"
ENABLED = "fx_rates.enabled"
REPORTING = "fx_rates.reporting_currency"
LABEL = "Exchange rates (ECB)"
OFF = "the exchange rates connection is off"


class FxRejected(ValueError):
    """A setting that cannot be stored. The message is user-facing."""


class FxRateService:
    def __init__(self, instance: Instance, source: RateSource) -> None:
        self.instance = instance
        self.source = source

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    # ── the connection (FX-001, FX-008) ─────────────────────────────────────
    @property
    def host(self) -> str:
        return self.source.host

    def enabled(self) -> bool:
        with self._session() as session:
            return session.get_setting(ENABLED) == "on"

    def set_enabled(self, by: str, on: bool) -> None:
        actor = f"user:{by}"
        with self._session() as session:
            session.set_setting(ENABLED, "on" if on else "off", self.instance.attribution(actor))
        state = "on" if on else "off"
        self.instance.record(
            actor, "connection", f"{by} switched the exchange rates connection {state}"
        )

    def reporting_currency(self) -> str:
        with self._session() as session:
            return session.get_setting(REPORTING) or EUR

    def currencies(self) -> list[str]:
        """The currencies a reporting currency may be: the euro and every one with a rate."""
        return sorted({EUR, *(r.currency for r in self.latest())})

    def set_reporting_currency(self, by: str, raw: str) -> str:
        code = raw.strip().upper()
        try:
            exponent(code)
        except MoneyRejected as exc:
            raise FxRejected(str(exc)) from None
        if code not in self.currencies():
            raise FxRejected(f"there is no exchange rate for {code} yet")
        actor = f"user:{by}"
        with self._session() as session:
            session.set_setting(REPORTING, code, self.instance.attribution(actor))
        self.instance.record(actor, "setting", f"{by} set the reporting currency to {code}")
        return code

    # ── fetching (FX-003, FX-004) ───────────────────────────────────────────
    def fetch(self) -> str:
        """The job's work: fetch new rates, or skip while the connection is off (FX-001.a)."""
        if not self.enabled():
            raise JobSkipped(OFF)
        with self._session() as session:
            since = fetch_start(session.latest_fx_day(self.source.name))
        started = self.instance.clock()
        try:
            fetched = self.source.fetch(since)
        except FetchFailed as exc:
            with self._session() as session:
                session.add_fx_fetch(
                    self.source.name,
                    self.source.version,
                    started,
                    self.instance.clock(),
                    str(exc),
                    b"",
                    since,
                )
            raise JobFailed(str(exc)) from None
        end = max((on for _, on, _ in fetched.rates), default=None)
        with self._session() as session:
            made = session.add_fx_fetch(
                self.source.name,
                self.source.version,
                started,
                self.instance.clock(),
                "",
                fetched.body,
                fetched.start,
                end,
                ok=True,
            )
            added = session.add_fx_rates(made, self.source.name, fetched.rates)
        noun = "rate" if added == 1 else "rates"
        return f"added {added} exchange {noun} from {fetched.start.isoformat()}"

    # ── reading (FX-003, FX-005) ────────────────────────────────────────────
    def latest(self) -> list[Rate]:
        with self._session() as session:
            return session.latest_fx_rates(self.source.name)

    def fetches(self) -> list[Fetch]:
        with self._session() as session:
            return session.fx_fetches()

    def fetch_body(self, fetch_id: int) -> bytes | None:
        with self._session() as session:
            return session.fx_fetch_body(fetch_id)

    # ── converting (FX-006, FX-007) ─────────────────────────────────────────
    def rate_on(self, currency: str, day: date) -> Rate | None:
        with self._session() as session:
            near = session.fx_rates_near(self.source.name, currency, day, MAX_AGE.days)
        return usable(near, day)

    def convert(self, minor: int, source: str, target: str, day: date) -> Conversion:
        """Raises :class:`autodo.core.fx.NoRate` for a currency without a usable rate."""
        return convert(minor, source, target, day, lambda c: self.rate_on(c, day))


__all__ = ["JOB", "LABEL", "FxRateService", "FxRejected"]
