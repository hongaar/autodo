"""Health check results and the rules that produce them (spec platform/system-health).

Every rule is a pure function from observations to a ``CheckResult``. Gathering the
observations (filesystems, the storage backend, job history) happens outside core.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path

from autodo.core.generations import SYNC_MAX_AGE, Warning
from autodo.ports.jobs import JOBS, JobHistory, JobRun, JobStatus
from autodo.ports.lease import Standing

GIB = 1024**3
SPACE_FAIL_BELOW = 2 * GIB
SPACE_WARN_BELOW = 10 * GIB
SPACE_WARN_FRACTION_PERCENT = 10
MAIL_BEHIND = timedelta(hours=2)
"""A mail connection without a successful sweep for this long is behind (HLT-010)."""

ENGLISH = {
    "cloud.none": "no cloud storage is connected, so the data exists only on this computer",
    "cloud.never": "nothing has been synced yet",
    "cloud.stale": "the last successful sync was at {at}, {hours} hours ago",
    "cloud.fine": "last sync {at}",
    "sync.failed": "the latest backup to cloud storage failed",
    "mail.fine": "{count} mail connection(s) up to date",
    "mail.state": "{name}: {state}",
    "mail.behind": "{name} is behind, no successful check since {at}",
    "jobs.fine": "no job's latest run failed",
    "jobs.failed": "{name} failed at {at}: {message}",
    "space.free": "{path}: {free} free ({percent}%)",
    "space.unmeasured": "no filesystem could be measured",
    "storage.where": "stored in {where} ({driver})",
    "storage.mirrored": "stored in {where} ({driver}), mirrored to {mirror} ({mirror_driver})",
    "storage.problem": "stored in {where} ({driver}): {problem}",
    "lease.single": "this instance holds the write lease (single instance)",
    "lease.holder": "this instance holds the write lease",
    "lease.claiming": (
        "this instance is claiming the write lease; it is read-only until it holds it"
    ),
    "lease.forked": (
        "two diverging branches were found; this instance is read-only until one is picked"
    ),
    "lease.reader": "this instance is read-only; nobody holds the write lease",
    "lease.reader_of": (
        "this instance is read-only while {user} makes changes on {machine}, last heartbeat {at}"
    ),
    "feed.off": "no calendar feed is on the internet",
    "feed.up": "the calendar feed for Proton or Google Calendar is on the internet at {host}",
    "feed.starting": "the calendar feed for Proton or Google Calendar is being put on the internet",
    "feed.paused": "the calendar feed for Proton or Google Calendar is paused in Connections",
    "feed.no_key": "the calendar feed for Proton or Google Calendar is on without a Tailscale key",
    "feed.key_refused": "Tailscale refused the key of the calendar feed",
    "feed.funnel_not_allowed": "Tailscale doesn't allow Funnel for the calendar feed's device",
    "feed.offline": "the calendar feed for Proton or Google Calendar can't reach Tailscale",
    "tailnet.off": "autodo is not open on your tailnet",
    "tailnet.up": "your devices on your tailnet open autodo at {url}",
    "tailnet.starting": "autodo is being opened on your tailnet",
    "tailnet.no_key": "autodo should be open on your tailnet, but there's no Tailscale key",
    "tailnet.key_refused": "Tailscale refused the key, so autodo isn't open on your tailnet",
    "tailnet.offline": "autodo can't reach Tailscale, so it isn't open on your tailnet",
    "crashed": "the check itself failed: {error}",
}
"""What each finding says, in English for the command line and the logs. The app writes its own
sentence from the code and the facts, in the page's language (LNG-002)."""

FIXES = {
    "cloud.connect": "connect cloud storage under Connections in the Back office",
    "sync.start": "make a backup now under Connections in the Back office",
    "sign_in": "sign in again under Connections in the Back office",
    "jobs.fix": "fix the cause shown in This installation; the job runs again on its own",
    "space.free": "free space on that filesystem",
    "space.runs_out": "the database and sync fail when it runs out",
    "mail.see": "see the mail connection under Connections in the Back office",
    "storage.check": "check the volume, or the cloud storage connection",
    "feed.key": "paste a new Tailscale key under Connections in the Back office",
    "feed.docs": "see https://autodo.now/docs/calendar-feed",
    "tailnet.docs": "see https://autodo.now/docs/nas#tailnet",
    "bug": "report this as a bug",
}
"""What to do about a finding, by code, in English; the app has its own words for each."""

Fact = str | int | datetime


@dataclass(frozen=True, slots=True)
class Said:
    """One finding of a check: a code and the facts its sentence needs."""

    code: str
    facts: Mapping[str, Fact] = field(default_factory=dict[str, Fact])

    def english(self) -> str:
        shown = {
            k: _when(v) if isinstance(v, datetime) else _gib(v) if k == "free" else v
            for k, v in self.facts.items()
        }
        return ENGLISH[self.code].format(**shown)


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
    says: tuple[Said, ...]
    fixes: tuple[str, ...] = ()
    """Codes of ``FIXES``."""

    @property
    def summary(self) -> str:
        return "; ".join(s.english() for s in self.says)

    @property
    def hint(self) -> str:
        return "; ".join(FIXES[f] for f in self.fixes)

    def said(self, code: str) -> bool:
        return any(s.code == code for s in self.says)


@dataclass(frozen=True, slots=True)
class HealthReport:
    results: tuple[CheckResult, ...]
    ran_at: datetime

    def count(self, status: Status) -> int:
        return sum(r.status is status for r in self.results)

    @property
    def failed(self) -> bool:
        return self.count(Status.FAIL) > 0

    @property
    def status(self) -> Status:
        return max((r.status for r in self.results), key=lambda s: s.rank, default=Status.OK)


def _when(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def _finished(run: JobRun) -> datetime:
    return run.finished_at or run.started_at


# ── cloud storage and jobs (HLT-004) ────────────────────────────────────────
def cloud_storage(
    connected: bool, histories: Mapping[str, JobHistory], now: datetime
) -> CheckResult:
    """Same thresholds as the dashboard warnings (STO-012, HLT-004)."""
    name = "cloud-storage"
    synced = histories.get("sync", JobHistory(None, None)).last_success
    found: tuple[Said, str] | None = None
    if not connected:
        found = Said("cloud.none"), "cloud.connect"
    elif synced is None:
        found = Said("cloud.never"), "sync.start"
    elif now - _finished(synced) > SYNC_MAX_AGE:
        hours = int((now - _finished(synced)).total_seconds() // 3600)
        found = Said("cloud.stale", {"at": _finished(synced), "hours": hours}), "sync.start"
    if found is None:
        assert synced is not None  # noqa: S101 - see above
        return CheckResult(name, Status.OK, (Said("cloud.fine", {"at": _finished(synced)}),))
    said, fix = found
    if connected and sync_failed(histories):
        # The failed sync is the cause; its message and fix are shown with the job (HLT-013).
        return CheckResult(name, Status.FAIL, (said, Said("sync.failed")))
    return CheckResult(name, Status.FAIL, (said,), (fix,))


FEED_DOCS = "https://autodo.now/docs/calendar-feed"
"""The article that says how to set up the Tailscale key and Funnel (CAL-012)."""


def calendar_feed(public: bool, host: str | None, problem: str | None) -> CheckResult:
    """The public calendar feed: warn while it is on but not on the internet (CAL-011), unless it is
    paused from Connections (CAL-013)."""
    name = "calendar-feed"
    if not public:
        return CheckResult(name, Status.OK, (Said("feed.off"),))
    if host is not None:
        return CheckResult(name, Status.OK, (Said("feed.up", {"host": host}),))
    if problem in ("starting", "paused"):
        return CheckResult(name, Status.OK, (Said(f"feed.{problem}"),))
    code = problem if problem in ("no_key", "key_refused", "funnel_not_allowed") else "offline"
    fixes = ("feed.key", "feed.docs") if code in ("no_key", "key_refused") else ("feed.docs",)
    return CheckResult(name, Status.WARN, (Said(f"feed.{code}"),), fixes)


TAILNET_DOCS = "https://autodo.now/docs/nas#tailnet"
"""The article that says how to open autodo on the tailnet (WEB-007)."""


def tailnet(on: bool, url: str | None, problem: str | None) -> CheckResult:
    """The app on the household's tailnet: warn while it should be but isn't (WEB-007)."""
    name = "tailnet"
    if not on:
        return CheckResult(name, Status.OK, (Said("tailnet.off"),))
    if url is not None:
        return CheckResult(name, Status.OK, (Said("tailnet.up", {"url": url}),))
    if problem == "starting":
        return CheckResult(name, Status.OK, (Said("tailnet.starting"),))
    code = problem if problem in ("no_key", "key_refused") else "offline"
    fixes = ("feed.key", "tailnet.docs") if code in ("no_key", "key_refused") else ("tailnet.docs",)
    return CheckResult(name, Status.WARN, (Said(f"tailnet.{code}"),), fixes)


def sync_failed(histories: Mapping[str, JobHistory]) -> bool:
    """Whether the latest ``sync`` run failed."""
    latest = histories.get("sync", JobHistory(None, None)).latest
    return latest is not None and latest.status is JobStatus.FAILED


@dataclass(frozen=True, slots=True)
class Mailbox:
    """A mail connection tied to this instance, as the ``mail`` check sees it (HLT-010)."""

    name: str
    state: str | None
    """``reachable``, ``not reachable``, ``login failed`` or ``certificate changed``."""
    last_success_at: datetime | None


def mail(mailboxes: Sequence[Mailbox], now: datetime) -> CheckResult:
    """Warn naming each mail connection that fails or is behind; the rest is not named (HLT-010)."""
    problems: list[Said] = []
    for m in mailboxes:
        if m.state is not None and m.state != "reachable":
            problems.append(Said("mail.state", {"name": m.name, "state": m.state}))
        elif m.last_success_at is not None and now - m.last_success_at > MAIL_BEHIND:
            problems.append(Said("mail.behind", {"name": m.name, "at": m.last_success_at}))
    if not problems:
        return CheckResult("mail", Status.OK, (Said("mail.fine", {"count": len(mailboxes)}),))
    return CheckResult("mail", Status.WARN, tuple(problems), ("mail.see",))


def jobs(histories: Mapping[str, JobHistory]) -> CheckResult:
    """A warning naming each job autodo runs whose latest run failed, with that run's time and
    message (JOB-004, HLT-004)."""
    name = "jobs"
    failed = [
        h.latest
        for job, h in sorted(histories.items())
        if job in JOBS and h.latest is not None and h.latest.status is JobStatus.FAILED
    ]
    if not failed:
        return CheckResult(name, Status.OK, (Said("jobs.fine"),))
    return CheckResult(
        name,
        Status.WARN,
        tuple(
            Said(
                "jobs.failed",
                {
                    "name": run.job,
                    "at": _finished(run),
                    "message": run.message.strip().rstrip(".") or "-",
                },
            )
            for run in failed
        ),
        ("jobs.fix",),
    )


# ── disk-space (HLT-006) ────────────────────────────────────────────────────
def _gib(value: object) -> str:
    return f"{int(value) / GIB:.1f} GiB" if isinstance(value, int) else str(value)


def _space_status(reading: SpaceReading) -> Status:
    if reading.free < SPACE_FAIL_BELOW:
        return Status.FAIL
    if (
        reading.free < SPACE_WARN_BELOW
        or reading.free * 100 < reading.total * SPACE_WARN_FRACTION_PERCENT
    ):
        return Status.WARN
    return Status.OK


def _describe(reading: SpaceReading) -> Said:
    percent = 0 if reading.total == 0 else reading.free * 100 // reading.total
    return Said("space.free", {"path": str(reading.path), "free": reading.free, "percent": percent})


def disk_space(readings: Sequence[SpaceReading]) -> CheckResult:
    name = "disk-space"
    if not readings:
        return CheckResult(name, Status.WARN, (Said("space.unmeasured"),))
    graded = sorted(
        ((_space_status(r), r) for r in readings), key=lambda p: (-p[0].rank, p[1].free)
    )
    worst = graded[0][0]
    if worst is Status.OK:
        return CheckResult(name, Status.OK, tuple(_describe(r) for _, r in graded))
    low = [r for s, r in graded if s is not Status.OK]
    return CheckResult(
        name, worst, tuple(_describe(r) for r in low), ("space.free", "space.runs_out")
    )


# ── storage (HLT-008) ───────────────────────────────────────────────────────
@dataclass(frozen=True, slots=True)
class StorageObservation:
    driver: str
    location: str
    lease: Standing
    problem: str | None = None
    """Why the backend is unusable, or ``None`` when the probe and vault header were fine."""
    expired: bool = False
    """The cloud driver's sign-in has expired (HLT-008.b)."""
    same_as_sync: bool = False
    """The problem is the one the latest ``sync`` run failed with (HLT-013)."""
    mirror: tuple[str, str] | None = None
    """The cloud storage it is mirrored to: its name and its driver."""


def lease_said(standing: Standing) -> Said:
    facts: dict[str, Fact] = {}
    if standing.code == "reader_of":
        facts = {"user": standing.user or "someone", "machine": standing.machine or ""}
        if standing.heartbeat is not None:
            facts["at"] = standing.heartbeat
    return Said(f"lease.{standing.code}", facts)


def storage(obs: StorageObservation) -> CheckResult:
    name = "storage"
    facts: dict[str, Fact] = {"where": obs.location, "driver": obs.driver}
    if obs.problem is not None and not obs.same_as_sync:
        fix = "sign_in" if obs.expired else "storage.check"
        problem = Said("storage.problem", {**facts, "problem": obs.problem})
        return CheckResult(name, Status.FAIL, (problem,), (fix,))
    if obs.mirror is not None:
        where = Said(
            "storage.mirrored", {**facts, "mirror": obs.mirror[0], "mirror_driver": obs.mirror[1]}
        )
    else:
        where = Said("storage.where", facts)
    if obs.problem is not None:
        return CheckResult(name, Status.FAIL, (where, Said("sync.failed")))
    return CheckResult(name, Status.OK, (where, lease_said(obs.lease)))


def crashed(name: str, error: str) -> CheckResult:
    """A check that raised unexpectedly. The error text must already be redacted."""
    return CheckResult(name, Status.FAIL, (Said("crashed", {"error": error}),), ("bug",))


def same_error(one: str, other: str) -> bool:
    """Whether two error texts report the same problem: one holds the other."""
    a, b = one.strip().rstrip("."), other.strip().rstrip(".")
    return bool(a and b) and (a in b or b in a)


def unlisted(results: Sequence[CheckResult], warnings: Sequence[Warning]) -> list[CheckResult]:
    """The failing checks that none of Home's warnings already shows (HLT-013)."""
    failed_jobs = {job for w in warnings if w.kind == "job" for job in (w.job, *w.also)}
    cloud = "sync" in failed_jobs or any(w.kind in ("cloud", "sync") for w in warnings)

    def covered(result: CheckResult) -> bool:
        if result.name == "cloud-storage":
            return cloud
        if result.name == "storage":
            if result.said("sync.failed"):
                return "sync" in failed_jobs
            return any(w.kind == "job" and same_error(result.summary, w.message) for w in warnings)
        return False

    return [r for r in results if r.status is Status.FAIL and not covered(r)]
