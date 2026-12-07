"""Health check results and the rules that produce them (spec platform/system-health).

Every rule is a pure function from observations to a ``CheckResult``. Gathering the
observations (filesystems, the storage backend, job history) happens outside core.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from autodo.core.generations import DRILL_MAX_AGE, SYNC_MAX_AGE
from autodo.ports.jobs import JobHistory, JobRun, JobStatus

GIB = 1024**3
SPACE_FAIL_BELOW = 2 * GIB
SPACE_WARN_BELOW = 10 * GIB
SPACE_WARN_FRACTION_PERCENT = 10
CLOUD_SETTINGS = "connect it under Settings, Cloud storage (/settings/cloud)"
RUN_FROM_HEALTH = "start it from the health page"
CLOUD_PAGE = "start it on the Cloud storage page (/settings/cloud)"
HOST_ENCRYPTION_ADVICE = (
    "Encrypting this computer's disk (BitLocker, FileVault or LUKS) is recommended. autodo "
    "encrypts its own data, but cannot check the host's disk from inside the container."
)


@dataclass(frozen=True, slots=True)
class SpaceReading:
    path: Path
    free: int
    """Bytes available to an unprivileged user."""
    total: int


class Status(StrEnum):
    OK = "ok"
    WARN = "warn"
    FAIL = "fail"

    @property
    def label(self) -> str:
        return self.value.upper()

    @property
    def rank(self) -> int:
        return {Status.OK: 0, Status.WARN: 1, Status.FAIL: 2}[self]


@dataclass(frozen=True, slots=True)
class CheckResult:
    name: str
    status: Status
    summary: str
    hint: str = ""


@dataclass(frozen=True, slots=True)
class HealthReport:
    results: tuple[CheckResult, ...]
    ran_at: datetime

    @property
    def ran_at_text(self) -> str:
        return self.ran_at.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")

    def count(self, status: Status) -> int:
        return sum(r.status is status for r in self.results)

    @property
    def failed(self) -> bool:
        return self.count(Status.FAIL) > 0

    @property
    def status(self) -> Status:
        return max((r.status for r in self.results), key=lambda s: s.rank, default=Status.OK)

    @property
    def counts_text(self) -> str:
        """e.g. ``4 ok, 1 warning, 1 failure``."""
        ok, warn, fail = (self.count(s) for s in (Status.OK, Status.WARN, Status.FAIL))
        return (
            f"{ok} ok, {warn} warning{'s' if warn != 1 else ''}, "
            f"{fail} failure{'s' if fail != 1 else ''}"
        )

    @property
    def indicator(self) -> str:
        """``OK`` or the warning and failure counts, for the dashboard header (HLT-007)."""
        warn, fail = self.count(Status.WARN), self.count(Status.FAIL)
        if not warn and not fail:
            return "OK"
        parts: list[str] = []
        if warn:
            parts.append(f"{warn} warning{'s' if warn != 1 else ''}")
        if fail:
            parts.append(f"{fail} failure{'s' if fail != 1 else ''}")
        return ", ".join(parts)


def _when(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def _finished(run: JobRun) -> datetime:
    return run.finished_at or run.started_at


def _worst(statuses: Sequence[Status]) -> Status:
    return max(statuses, key=lambda s: s.rank, default=Status.OK)


# ── cloud storage and jobs (HLT-004) ────────────────────────────────────────
def cloud_storage(
    connected: bool, histories: Mapping[str, JobHistory], now: datetime
) -> CheckResult:
    """Same thresholds as the dashboard warnings (STO-005.b, STO-012, HLT-004)."""
    name = "cloud-storage"
    found: list[tuple[Status, str, str]] = []
    synced = histories.get("sync", JobHistory(None, None)).last_success
    if not connected:
        found.append(
            (
                Status.FAIL,
                "no cloud storage is connected, so the data exists only on this computer",
                CLOUD_SETTINGS,
            )
        )
    elif synced is None:
        found.append((Status.FAIL, "nothing has been synced yet", f"start the sync; {CLOUD_PAGE}"))
    elif now - _finished(synced) > SYNC_MAX_AGE:
        hours = int((now - _finished(synced)).total_seconds() // 3600)
        found.append(
            (
                Status.FAIL,
                f"the last successful sync was at {_when(_finished(synced))}, {hours} hours ago",
                f"start the sync and check its latest run; {CLOUD_PAGE}",
            )
        )
    drill = histories.get("drill", JobHistory(None, None))
    if drill.latest is not None and drill.latest.status is JobStatus.FAILED:
        found.append(
            (
                Status.FAIL,
                f"the latest restore drill failed at {_when(_finished(drill.latest))}: "
                f"{drill.latest.message}",
                f"fix the cause, then start the drill; {CLOUD_PAGE}",
            )
        )
    elif connected and (
        drill.last_success is None or now - _finished(drill.last_success) > DRILL_MAX_AGE
    ):
        when = (
            "never"
            if drill.last_success is None
            else f"last on {_when(_finished(drill.last_success))}"
        )
        found.append(
            (
                Status.WARN,
                f"no restore drill succeeded in the last 35 days ({when})",
                f"start the drill; {CLOUD_PAGE}",
            )
        )
    if not found:
        assert synced is not None and drill.last_success is not None  # noqa: S101 - see above
        return CheckResult(
            name,
            Status.OK,
            f"last sync {_when(_finished(synced))}, "
            f"last drill {_when(_finished(drill.last_success))}",
        )
    return CheckResult(
        name,
        _worst([s for s, _, _ in found]),
        "; ".join(text for _, text, _ in found),
        "; ".join(dict.fromkeys(hint for _, _, hint in found)),
    )


def jobs(histories: Mapping[str, JobHistory]) -> CheckResult:
    """A warning per job whose latest run failed (JOB-004)."""
    name = "jobs"
    failed = [
        (job, h.latest)
        for job, h in sorted(histories.items())
        if h.latest is not None and h.latest.status is JobStatus.FAILED
    ]
    if not failed:
        return CheckResult(name, Status.OK, "no job's latest run failed")
    return CheckResult(
        name,
        Status.WARN,
        "; ".join(f"{job} failed at {_when(_finished(run))}: {run.message}" for job, run in failed),
        "fix the cause shown, then start "
        + ", ".join(job for job, _ in failed)
        + f" again; {RUN_FROM_HEALTH}",
    )


# ── disk-space (HLT-006) ────────────────────────────────────────────────────
def _gib(value: int) -> str:
    return f"{value / GIB:.1f} GiB"


def _space_status(reading: SpaceReading) -> Status:
    if reading.free < SPACE_FAIL_BELOW:
        return Status.FAIL
    if (
        reading.free < SPACE_WARN_BELOW
        or reading.free * 100 < reading.total * SPACE_WARN_FRACTION_PERCENT
    ):
        return Status.WARN
    return Status.OK


def _describe(reading: SpaceReading) -> str:
    percent = 0 if reading.total == 0 else reading.free * 100 // reading.total
    return f"{reading.path}: {_gib(reading.free)} free ({percent}%)"


def disk_space(readings: Sequence[SpaceReading]) -> CheckResult:
    name = "disk-space"
    if not readings:
        return CheckResult(name, Status.WARN, "no filesystem could be measured", "")
    graded = sorted(
        ((_space_status(r), r) for r in readings), key=lambda p: (-p[0].rank, p[1].free)
    )
    worst = graded[0][0]
    if worst is Status.OK:
        return CheckResult(name, Status.OK, "; ".join(_describe(r) for _, r in graded))
    low = [r for s, r in graded if s is not Status.OK]
    return CheckResult(
        name,
        worst,
        "; ".join(_describe(r) for r in low),
        "free space on that filesystem; the database and sync fail when it runs out",
    )


# ── storage (HLT-008) ───────────────────────────────────────────────────────
@dataclass(frozen=True, slots=True)
class StorageObservation:
    driver: str
    location: str
    lease: str
    problem: str | None = None
    """Why the backend is unusable, or ``None`` when the probe and vault header were fine."""
    expired: bool = False
    """The cloud driver's sign-in has expired (HLT-008.b)."""


def storage(obs: StorageObservation) -> CheckResult:
    name = "storage"
    where = f"{obs.driver} at {obs.location}"
    if obs.problem is not None:
        hint = (
            f"sign in again; {CLOUD_SETTINGS}"
            if obs.expired
            else "check the volume, or the cloud storage connection"
        )
        return CheckResult(name, Status.FAIL, f"{where}: {obs.problem}", hint)
    return CheckResult(name, Status.OK, f"{where}; {obs.lease}")


def crashed(name: str, error: str) -> CheckResult:
    """A check that raised unexpectedly. The error text must already be redacted."""
    return CheckResult(
        name, Status.FAIL, f"the check itself failed: {error}", "report this as a bug"
    )
