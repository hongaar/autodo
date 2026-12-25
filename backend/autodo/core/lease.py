"""The write lease on a shared cloud folder: pure rules, no I/O (platform/shared-data, ADR 0007).

Change `cloud-sharing-lease`, design D1, D2, D4 and D8. Each instance keeps one encrypted lease
file in its own folder, ``instances/<id>/lease.json.enc``, and writes no other instance's files
(P15).

- **Claims** (SHR-002): an instance stores ``claiming``, waits :data:`SETTLE`, and wins unless
  another instance holds the lease with a live heartbeat or has an earlier live claim.
- **Liveness** (SHR-006): a heartbeat older than :data:`TTL` is stale.
- **Descent** (SHR-007): every manifest names, per instance, the newest generation it contains (a
  version vector). A generation descends from another when its vector is at least as high
  everywhere.
- **Forks** (SHR-008): newest generations of which none descends from all others.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum
from typing import cast

SETTLE = timedelta(seconds=30)
HEARTBEAT = timedelta(minutes=1)
ALONE_EVERY = timedelta(minutes=5)
"""How often a holder looks at the folder and beats while no other instance is live (SHR-016.a):
half of :data:`TTL`, so one that comes back always finds a live holder."""
TTL = timedelta(minutes=10)
HANDOVER_LAPSE = timedelta(hours=1)
"""An unanswered handover request lapses after this long (SHR-005.b)."""
LEASE_FILE = "lease.json.enc"
SET_ASIDE = "set-aside/"

Vector = Mapping[str, int]


class State(StrEnum):
    CLAIMING = "claiming"
    HELD = "held"
    READING = "reading"
    """Not holding: a reader, or a holder that released (SHR-003.b)."""


@dataclass(frozen=True)
class LeaseRecord:
    """One instance's lease file, as every instance sharing the folder reads it (design D1)."""

    instance_id: str
    state: State
    heartbeat: datetime
    user: str
    """Who is logged in or acted last on that instance, shown in the banner (SHR-004)."""
    machine: str
    claimed_at: datetime | None = None
    handover_requested_at: datetime | None = None
    handover_by: str | None = None

    def to_json(self) -> str:
        return json.dumps(
            {
                "instance_id": self.instance_id,
                "state": self.state.value,
                "heartbeat": self.heartbeat.isoformat(),
                "user": self.user,
                "machine": self.machine,
                "claimed_at": None if self.claimed_at is None else self.claimed_at.isoformat(),
                "handover_requested_at": (
                    None
                    if self.handover_requested_at is None
                    else self.handover_requested_at.isoformat()
                ),
                "handover_by": self.handover_by,
            },
            sort_keys=True,
        )

    @classmethod
    def from_json(cls, text: str) -> LeaseRecord:
        data = cast(dict[str, object], json.loads(text))

        def when(key: str) -> datetime | None:
            value = data.get(key)
            return None if value is None else datetime.fromisoformat(str(value))

        heartbeat = when("heartbeat")
        if heartbeat is None:
            raise ValueError("a lease record needs a heartbeat")
        by = data.get("handover_by")
        return cls(
            instance_id=str(data["instance_id"]),
            state=State(str(data["state"])),
            heartbeat=heartbeat,
            user=str(data.get("user", "")),
            machine=str(data.get("machine", "")),
            claimed_at=when("claimed_at"),
            handover_requested_at=when("handover_requested_at"),
            handover_by=None if by is None else str(by),
        )

    def beat(self, now: datetime) -> LeaseRecord:
        return replace(self, heartbeat=now)

    def handover_pending(self, now: datetime) -> bool:
        """A request that has not lapsed (SHR-005.b)."""
        at = self.handover_requested_at
        return at is not None and now - at < HANDOVER_LAPSE


def lease_file(instance_id: str) -> str:
    return f"instances/{instance_id}/{LEASE_FILE}"


def instance_of(name: str) -> str | None:
    """The instance id of a lease file name, if ``name`` is one."""
    parts = name.split("/")
    if len(parts) == 3 and parts[0] == "instances" and parts[2] == LEASE_FILE:
        return parts[1]
    return None


def live(record: LeaseRecord, now: datetime) -> bool:
    return now - record.heartbeat <= TTL


def step_due(others: Iterable[LeaseRecord], stepped: datetime | None, now: datetime) -> bool:
    """Whether a holder's next step is due: at every turn of the loop while another instance is
    live or its latest step failed (``stepped`` is ``None``), else every :data:`ALONE_EVERY`."""
    if stepped is None or any(live(r, now) for r in others):
        return True
    return not timedelta(0) <= now - stepped < ALONE_EVERY


def _claim_key(record: LeaseRecord) -> tuple[datetime, str]:
    assert record.claimed_at is not None  # noqa: S101 - only claims are compared
    return record.claimed_at, record.instance_id


def holder(records: Iterable[LeaseRecord], now: datetime) -> LeaseRecord | None:
    """The instance that holds the lease: the live holder if there is one, else the holder seen
    most recently (stale, SHR-006). ``None`` when nobody holds it."""
    held = [r for r in records if r.state is State.HELD]
    if not held:
        return None
    alive = [r for r in held if live(r, now)]
    pool = alive or held
    return max(pool, key=lambda r: (r.claimed_at or r.heartbeat, r.instance_id))


def wins(mine: LeaseRecord, others: Iterable[LeaseRecord], now: datetime) -> bool:
    """Whether ``mine``, a settled claim, takes the lease (SHR-002, ADR 0007 step 3)."""
    for other in others:
        if other.instance_id == mine.instance_id or not live(other, now):
            continue
        if other.state is State.HELD:
            return False
        if (
            other.state is State.CLAIMING
            and other.claimed_at is not None
            and _claim_key(other) < _claim_key(mine)
        ):
            return False
    return True


def settled(mine: LeaseRecord, now: datetime) -> bool:
    return mine.claimed_at is not None and now - mine.claimed_at >= SETTLE


def taken_over(mine: LeaseRecord, others: Iterable[LeaseRecord]) -> LeaseRecord | None:
    """Another holder that claimed after ``mine``: this instance lost the lease while it could not
    see the folder (a stale takeover, SHR-006, SHR-008.a)."""
    if mine.state is not State.HELD or mine.claimed_at is None:
        return None
    later = [
        r
        for r in others
        if r.instance_id != mine.instance_id
        and r.state is State.HELD
        and r.claimed_at is not None
        and r.claimed_at > mine.claimed_at
    ]
    return max(later, key=lambda r: r.claimed_at or r.heartbeat) if later else None


# ── descent (SHR-007, design D2) ─────────────────────────────────────────────
def descends(newer: Vector, older: Vector) -> bool:
    """Whether a generation with vector ``newer`` contains everything of ``older``."""
    return all(newer.get(instance, 0) >= seq for instance, seq in older.items())


def merged(*vectors: Vector) -> dict[str, int]:
    """The smallest vector that descends from all of ``vectors`` (a fork resolution, D8)."""
    result: dict[str, int] = {}
    for vector in vectors:
        for instance, seq in vector.items():
            result[instance] = max(result.get(instance, 0), seq)
    return result


def heads[K](vectors: Mapping[K, Vector]) -> list[K]:
    """The keys whose vector no other vector descends from: the branch tips. One head means a
    single history; several mean a fork (SHR-008)."""
    keys = list(vectors)
    result: list[K] = []
    for key in keys:
        mine = vectors[key]
        if any(
            other != key and descends(vectors[other], mine) and dict(vectors[other]) != dict(mine)
            for other in keys
        ):
            continue
        if any(dict(vectors[other]) == dict(mine) for other in result):
            continue
        result.append(key)
    return result
