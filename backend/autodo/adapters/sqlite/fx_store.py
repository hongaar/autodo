"""Exchange rates and their fetches in the instance database (finance/fx-rates).

A rate is kept as the exact decimal text its source published (FX-005, constitution P10). The
same rate fetched again is not stored twice (FX-003.b); a republished different value is a new row
(FX-005.b). Each fetch keeps its answer as received (P4).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import func, insert, select

from autodo.adapters.sqlite import tables as t
from autodo.ports.fx_rates import Fetch, Rate

if TYPE_CHECKING:
    from sqlalchemy import Connection


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _day(value: str | None) -> date | None:
    return None if value is None else date.fromisoformat(value)


def _rate(m: Any) -> Rate:
    return Rate(
        str(m["currency"]),
        date.fromisoformat(str(m["on_date"])),
        Decimal(str(m["rate"])),
        str(m["source"]),
        int(m["fetch_id"]),
    )


def _fetch(m: Any) -> Fetch:
    return Fetch(
        int(m["id"]),
        datetime.fromisoformat(str(m["started_at"])),
        datetime.fromisoformat(str(m["finished_at"])),
        bool(m["ok"]),
        str(m["reason"]),
        _day(m["start_date"]),
        _day(m["end_date"]),
        int(m["added"]),
        int(m["size"]),
    )


class FxStoreMixin:
    c: Connection

    def add_fx_fetch(
        self,
        source: str,
        version: str,
        started: datetime,
        finished: datetime,
        reason: str,
        body: bytes,
        start: date | None = None,
        end: date | None = None,
        ok: bool = False,
    ) -> int:
        done = self.c.execute(
            insert(t.fx_fetch).values(
                source=source,
                adapter_version=version,
                started_at=_ts(started),
                finished_at=_ts(finished),
                ok=int(ok),
                reason=reason,
                start_date=None if start is None else start.isoformat(),
                end_date=None if end is None else end.isoformat(),
                added=0,
                body=body,
            )
        )
        key = done.inserted_primary_key
        assert key is not None  # noqa: S101 - an insert has a key
        return int(key[0])

    def add_fx_rates(
        self, fetch_id: int, source: str, rates: Iterable[tuple[str, date, Decimal]]
    ) -> int:
        """Store the rates not stored yet; how many were new (FX-003.b)."""
        added = 0
        for currency, on, rate in rates:
            text = str(rate)
            known = self.c.execute(
                select(t.fx_rate.c.id).where(
                    t.fx_rate.c.source == source,
                    t.fx_rate.c.currency == currency,
                    t.fx_rate.c.on_date == on.isoformat(),
                    t.fx_rate.c.rate == text,
                )
            ).first()
            if known is not None:
                continue
            self.c.execute(
                insert(t.fx_rate).values(
                    source=source,
                    currency=currency,
                    on_date=on.isoformat(),
                    rate=text,
                    fetch_id=fetch_id,
                )
            )
            added += 1
        self.c.execute(t.fx_fetch.update().where(t.fx_fetch.c.id == fetch_id).values(added=added))
        return added

    def latest_fx_day(self, source: str) -> date | None:
        found = self.c.execute(
            select(func.max(t.fx_rate.c.on_date)).where(t.fx_rate.c.source == source)
        ).scalar_one_or_none()
        return _day(found)

    def fx_rates_near(self, source: str, currency: str, day: date, days: int) -> list[Rate]:
        """The rates of ``currency`` dated from ``days`` before ``day`` up to it (FX-007)."""
        rows = self.c.execute(
            select(t.fx_rate).where(
                t.fx_rate.c.source == source,
                t.fx_rate.c.currency == currency,
                t.fx_rate.c.on_date <= day.isoformat(),
                t.fx_rate.c.on_date >= (day - timedelta(days=days)).isoformat(),
            )
        ).mappings()
        return [_rate(m) for m in rows]

    def latest_fx_rates(self, source: str) -> list[Rate]:
        """Each currency's latest rate, the later fetch winning a tie, sorted by code."""
        latest = (
            select(t.fx_rate.c.currency, func.max(t.fx_rate.c.on_date).label("on_date"))
            .where(t.fx_rate.c.source == source)
            .group_by(t.fx_rate.c.currency)
            .subquery()
        )
        rows = self.c.execute(
            select(t.fx_rate)
            .join(
                latest,
                (t.fx_rate.c.currency == latest.c.currency)
                & (t.fx_rate.c.on_date == latest.c.on_date),
            )
            .where(t.fx_rate.c.source == source)
            .order_by(t.fx_rate.c.currency, t.fx_rate.c.fetch_id, t.fx_rate.c.id)
        ).mappings()
        found: dict[str, Rate] = {}
        for m in rows:
            found[str(m["currency"])] = _rate(m)  # ordered by fetch: the later one stays
        return list(found.values())

    def fx_fetches(self, limit: int = 50) -> list[Fetch]:
        f = t.fx_fetch
        rows = self.c.execute(
            select(
                f.c.id,
                f.c.started_at,
                f.c.finished_at,
                f.c.ok,
                f.c.reason,
                f.c.start_date,
                f.c.end_date,
                f.c.added,
                func.length(f.c.body).label("size"),
            )
            .order_by(f.c.id.desc())
            .limit(limit)
        ).mappings()
        return [_fetch(m) for m in rows]

    def fx_fetch_body(self, fetch_id: int) -> bytes | None:
        found = self.c.execute(
            select(t.fx_fetch.c.body).where(t.fx_fetch.c.id == fetch_id)
        ).scalar_one_or_none()
        return None if found is None else bytes(found)
