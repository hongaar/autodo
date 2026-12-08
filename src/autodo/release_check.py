"""The release check (platform/releases, REL-017 to REL-021): asking autodo.now which release is
newest, and telling users on Home when a newer one exists.

The setup wizard asks whether to keep it on (REL-017). While it is off or unanswered, or the build
is unreleased (``0.0.0``), nothing is sent (REL-018). The job ``release-check`` runs at start and
then daily (REL-019). The app never downloads or installs anything: upgrading is the launcher's
job (constitution P1, P14).
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from autodo import running_version
from autodo.core.jobs import JobFailed, JobSkipped
from autodo.core.release import (
    CHANNELS,
    UNRELEASED,
    InvalidVersionError,
    Version,
    newer_release,
    parse_or_none,
)
from autodo.ports.releases import FeedFailed, ReleaseFeed

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

JOB = "release-check"
LABEL = "Release check"
STATE = "release_check.state"
CHANNEL = "release_check.channel"
CHECKED_AT = "release_check.checked_at"
OUTCOME = "release_check.outcome"
REASON = "release_check.reason"
AVAILABLE = "release_check.available"
CHANGELOG = "release_check.changelog"
DISMISSED = "release_check.dismissed."
RESULT_KEYS = (CHECKED_AT, OUTCOME, REASON, AVAILABLE, CHANGELOG)
ON, OFF = "on", "off"
OFF_REASON = "the release check is off"
UNRELEASED_REASON = "a development build is not checked"


class ReleaseCheckRejected(ValueError):
    """A setting that cannot be stored. The message is user-facing."""


@dataclass(frozen=True)
class Result:
    """What the last check found (REL-019)."""

    checked_at: datetime | None
    ok: bool
    reason: str
    available: str | None
    changelog: str | None


class ReleaseCheckService:
    def __init__(self, instance: Instance, feed: ReleaseFeed) -> None:
        self.instance = instance
        self.feed = feed
        self.checked_since_start = False

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    @property
    def host(self) -> str:
        return self.feed.host

    # ── the setting (REL-017) ───────────────────────────────────────────────
    def answered(self) -> bool:
        with self._session() as session:
            return session.get_setting(STATE) in (ON, OFF)

    def enabled(self) -> bool:
        with self._session() as session:
            return session.get_setting(STATE) == ON

    def set_enabled(self, by: str, on: bool, *, during_setup: bool = False) -> None:
        actor = f"user:{by}"
        with self._session() as session:
            at = self.instance.attribution(actor)
            session.set_setting(STATE, ON if on else OFF, at)
            if not on:  # REL-020.c: forget what was found
                for key in RESULT_KEYS:
                    session.set_setting(key, "", at)
        state = "on" if on else "off"
        where = " during setup" if during_setup else ""
        self.instance.record(actor, "connection", f"{by} switched the release check {state}{where}")
        if not on:
            self.checked_since_start = False

    # ── the channel (REL-021) ───────────────────────────────────────────────
    @staticmethod
    def running() -> Version | None:
        return parse_or_none(running_version())

    def default_channel(self) -> str:
        running = self.running()
        return running.channel if running is not None else CHANNELS[0]

    def channel(self) -> str:
        with self._session() as session:
            chosen = session.get_setting(CHANNEL)
        return chosen if chosen in CHANNELS else self.default_channel()

    def set_channel(self, by: str, channel: str) -> None:
        if channel not in CHANNELS:
            raise ReleaseCheckRejected("choose stable or next")
        if channel == self.channel():
            return
        actor = f"user:{by}"
        with self._session() as session:
            at = self.instance.attribution(actor)
            session.set_setting(CHANNEL, channel, at)
            for key in (AVAILABLE, CHANGELOG):  # REL-021: not on the new channel
                session.set_setting(key, "", at)
        self.instance.record(actor, "setting", f"{by} set the release check channel to {channel}")

    # ── checking (REL-018, REL-019) ─────────────────────────────────────────
    def check(self) -> str:
        """The job's work: one request to autodo.now, or a skip while off or unreleased."""
        if not self.enabled():
            raise JobSkipped(OFF_REASON)
        running = self.running()
        if running is None or str(running) == UNRELEASED:
            raise JobSkipped(UNRELEASED_REASON)
        self.checked_since_start = True
        channel = self.channel()
        try:
            listed = self.feed.latest().get(channel)
            if listed is None:
                raise FeedFailed(f"autodo.now lists no release on the {channel} channel")
            try:
                newer = newer_release(running, listed.version, channel)
            except InvalidVersionError:
                raise FeedFailed(
                    f"autodo.now lists “{listed.version}”, not a release version for {channel}"
                ) from None
        except FeedFailed as exc:
            self._keep(ok=False, reason=str(exc))
            raise JobFailed(str(exc)) from None
        if newer is None:
            self._keep(ok=True, reason="", available="", changelog="")
            return f"autodo {running} is up to date on {channel}"
        self._keep(ok=True, reason="", available=str(newer), changelog=listed.changelog)
        return f"autodo {newer} is available on {channel}"

    def _keep(self, *, ok: bool, reason: str, **found: str) -> None:
        values = {
            CHECKED_AT: self.instance.clock().isoformat(),
            OUTCOME: "ok" if ok else "failed",
            REASON: reason,
        }
        if "available" in found:  # a failed check keeps the earlier result (REL-019.c)
            values[AVAILABLE] = found["available"]
            values[CHANGELOG] = found["changelog"]
        with self._session() as session:
            at = self.instance.attribution(f"job:{JOB}")
            for key, value in values.items():
                session.set_setting(key, value, at)

    def result(self) -> Result:
        with self._session() as session:
            raw = {key: session.get_setting(key) or "" for key in RESULT_KEYS}
        checked = datetime.fromisoformat(raw[CHECKED_AT]) if raw[CHECKED_AT] else None
        return Result(
            checked,
            raw[OUTCOME] != "failed",
            raw[REASON],
            raw[AVAILABLE] or None,
            raw[CHANGELOG] or None,
        )

    # ── the notice on Home (REL-020) ────────────────────────────────────────
    def notice(self, user: str) -> Result | None:
        """The newer release to tell ``user`` about, unless they dismissed it or a newer one."""
        if not self.enabled():
            return None
        found = self.result()
        available = parse_or_none(found.available)
        if available is None:
            return None
        running = self.running()
        if running is not None and not running < available:
            return None
        with self._session() as session:
            dismissed = parse_or_none(session.get_setting(DISMISSED + user))
        if dismissed is not None and not dismissed < available:
            return None
        return found

    def dismiss(self, user: str) -> None:
        """A preference, not an audit event, like What's new (REL-008.b)."""
        found = self.result()
        if found.available is None:
            return
        with self._session() as session:
            session.set_setting(
                DISMISSED + user, found.available, self.instance.attribution(f"user:{user}")
            )


__all__ = ["JOB", "LABEL", "ReleaseCheckRejected", "ReleaseCheckService", "Result"]
