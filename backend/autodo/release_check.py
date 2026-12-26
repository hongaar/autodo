"""The release check (platform/releases, REL-017 to REL-021): asking autodo.now which release is
newest, and telling users on Home when a newer one exists.

The setup wizard asks whether to keep it on (REL-017). While it is off or unanswered, or the build
is unreleased (``0.0.0``), nothing is sent (REL-018). The job ``release-check`` runs at start and
then daily (REL-019). The app never downloads or installs anything: the launcher or a task on the
host does, when a user asks for it here (REL-024 to REL-026, constitution P1, P14).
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
from autodo.core.updates import Way, did_not_start, is_wanted, way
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


@dataclass(frozen=True)
class Update:
    """A newer release, and how a user can get it from the page they are on (REL-025, REL-026)."""

    version: str
    changelog: str | None
    way: Way
    wanted: bool
    went_back: bool


class NothingToUpdate(Exception):
    """No update can be asked for now: nothing newer, or no task on the host looks for it."""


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
            if not on:  # REL-019: forget what was found
                for key in RESULT_KEYS:
                    session.set_setting(key, "", at)
        if not on:
            self.instance.update_note.drop()
        code = "release_check.on" if on else "release_check.off"
        self.instance.record(actor, "connection", code, {"setup": "yes" if during_setup else None})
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
        self.instance.update_note.drop()
        self.instance.record(actor, "setting", "release_check.channel", {"channel": channel})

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

    # ── updating (REL-022, REL-025, REL-026) ────────────────────────────────
    def newer(self) -> tuple[Version, str | None] | None:
        """The newer release and its changelog; not one that runs by now."""
        if not self.enabled():
            return None
        found = self.result()
        available, running = parse_or_none(found.available), self.running()
        if available is None or (running is not None and not running < available):
            return None
        return available, found.changelog

    def update(self, host: str) -> Update | None:
        """What to offer on a page opened at ``host``, or ``None`` when nothing is newer."""
        found = self.newer()
        if found is None:
            return None
        available, changelog = found
        note = self.instance.update_note.load()
        return Update(
            version=str(available),
            changelog=changelog,
            way=way(note, self.instance.options.update_link, host, self.instance.clock()),
            wanted=is_wanted(note, running_version()),
            went_back=did_not_start(note, available),
        )

    def want(self, by: str, host: str) -> None:
        """``Update tonight``: leave the note the host's task asks for (REL-026)."""
        found = self.update(host)
        if found is None or found.way != "tonight":
            raise NothingToUpdate
        self.instance.update_note.want(found.version)
        self.instance.record(f"user:{by}", "setting", "update.wanted", {"version": found.version})

    def dont(self, by: str) -> None:
        if self.instance.update_note.load().wanted is None:
            return
        self.instance.update_note.drop()
        self.instance.record(f"user:{by}", "setting", "update.not_wanted")

    # ── the notice on Today (REL-024) ───────────────────────────────────────
    def notice(self, user: str, host: str) -> Update | None:
        """The newer release to tell ``user`` about, unless it is wanted already, or they put it or
        a newer one away."""
        found = self.update(host)
        if found is None or found.wanted:
            return None
        available = parse_or_none(found.version)
        if available is None:
            return None
        with self._session() as session:
            dismissed = parse_or_none(session.get_setting(DISMISSED + user))
        if dismissed is not None and not dismissed < available:
            return None
        return found

    def dismiss(self, user: str) -> None:
        """``Not now``, until a newer one. A preference, not an audit event, like What's new."""
        found = self.newer()
        if found is not None:
            self._dismissed(user, str(found[0]))

    def undismiss(self, user: str) -> None:
        self._dismissed(user, "")

    def _dismissed(self, user: str, version: str) -> None:
        with self._session() as session:
            session.set_setting(
                DISMISSED + user, version, self.instance.attribution(f"user:{user}")
            )


__all__ = [
    "JOB",
    "LABEL",
    "NothingToUpdate",
    "ReleaseCheckRejected",
    "ReleaseCheckService",
    "Result",
    "Update",
]
