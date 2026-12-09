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

from autodo.core.generations import SYNC_MAX_AGE, Warning
from autodo.ports.jobs import RETIRED_JOBS, JobHistory, JobRun, JobStatus

GIB = 1024**3
SPACE_FAIL_BELOW = 2 * GIB
SPACE_WARN_BELOW = 10 * GIB
SPACE_WARN_FRACTION_PERCENT = 10
CLOUD_SETTINGS = "connect it under Settings, Cloud storage (/settings/cloud)"
RUN_FROM_HEALTH = "start it from the health page"
START_SYNC = "start the sync on the Cloud storage page (/settings/cloud)"
SIGN_IN_AGAIN = "sign in again on the Cloud storage page (/settings/cloud)"
SEE_SYNC = "the latest sync failed, see Sync to cloud storage under Background jobs"
SEE_JOBS = "see Background jobs for what happened"
FIX_JOBS = "fix the cause shown under Background jobs, then start the job again with Run now"
FREE_SPACE = "free space on that filesystem"
RUNS_OUT = "the database and sync fail when it runs out"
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
        found.append((Status.FAIL, "nothing has been synced yet", START_SYNC))
    elif now - _finished(synced) > SYNC_MAX_AGE:
        hours = int((now - _finished(synced)).total_seconds() // 3600)
        found.append(
            (
                Status.FAIL,
                f"the last successful sync was at {_when(_finished(synced))}, {hours} hours ago",
                START_SYNC,
            )
        )
    if not found:
        assert synced is not None  # noqa: S101 - see above
        return CheckResult(name, Status.OK, f"last sync {_when(_finished(synced))}")
    if connected and sync_failed(histories):
        # The failed sync is the cause; its message and fix are shown with the job (HLT-011).
        return CheckResult(name, Status.FAIL, "; ".join((found[0][1], SEE_SYNC)))
    return CheckResult(
        name,
        _worst([s for s, _, _ in found]),
        "; ".join(text for _, text, _ in found),
        "; ".join(dict.fromkeys(hint for _, _, hint in found)),
    )


def sync_failed(histories: Mapping[str, JobHistory]) -> bool:
    """Whether the latest ``sync`` run failed."""
    latest = histories.get("sync", JobHistory(None, None)).latest
    return latest is not None and latest.status is JobStatus.FAILED


def jobs(histories: Mapping[str, JobHistory]) -> CheckResult:
    """A warning naming each job whose latest run failed, except retired jobs (JOB-004). The time
    and message are shown once, with the job in the jobs list (HLT-011)."""
    name = "jobs"
    failed = [
        (job, h.latest)
        for job, h in sorted(histories.items())
        if job not in RETIRED_JOBS and h.latest is not None and h.latest.status is JobStatus.FAILED
    ]
    if not failed:
        return CheckResult(name, Status.OK, "no job's latest run failed")
    names = ", ".join(job for job, _ in failed)
    return CheckResult(
        name, Status.WARN, "; ".join((f"latest run failed: {names}", SEE_JOBS)), FIX_JOBS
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
        "; ".join((FREE_SPACE, RUNS_OUT)),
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
    same_as_sync: bool = False
    """The problem is the one the latest ``sync`` run failed with (HLT-011)."""


def storage(obs: StorageObservation) -> CheckResult:
    name = "storage"
    where = f"stored in {obs.location} ({obs.driver})"
    if obs.problem is not None and obs.same_as_sync:
        return CheckResult(name, Status.FAIL, f"{where}; {SEE_SYNC}")
    if obs.problem is not None:
        hint = SIGN_IN_AGAIN if obs.expired else "check the volume, or the cloud storage connection"
        return CheckResult(
            name, Status.FAIL, f"stored in {obs.location} ({obs.driver}): {obs.problem}", hint
        )
    return CheckResult(name, Status.OK, f"{where}; {obs.lease}")


def crashed(name: str, error: str) -> CheckResult:
    """A check that raised unexpectedly. The error text must already be redacted."""
    return CheckResult(
        name, Status.FAIL, f"the check itself failed: {error}", "report this as a bug"
    )


def same_error(one: str, other: str) -> bool:
    """Whether two error texts report the same problem: one holds the other."""
    a, b = one.strip().rstrip("."), other.strip().rstrip(".")
    return bool(a and b) and (a in b or b in a)


def unlisted(results: Sequence[CheckResult], warnings: Sequence[Warning]) -> list[CheckResult]:
    """The failing checks that none of Home's warnings already shows (HLT-007, HLT-011)."""
    failed_jobs = {job for w in warnings if w.kind == "job" for job in (w.job, *w.also)}
    cloud = "sync" in failed_jobs or any(w.kind in ("cloud", "sync") for w in warnings)

    def covered(result: CheckResult) -> bool:
        if result.name == "cloud-storage":
            return cloud
        if result.name == "storage":
            if SEE_SYNC in result.summary:
                return "sync" in failed_jobs
            return any(w.kind == "job" and same_error(result.summary, w.message) for w in warnings)
        return False

    return [r for r in results if r.status is Status.FAIL and not covered(r)]
