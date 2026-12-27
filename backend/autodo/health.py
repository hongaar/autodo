"""Gathers health observations and applies the rules (spec platform/system-health).

Runs only while the instance is unlocked: its results are shown only after a login. Every check
runs on its own, so one check crashing shows as that check failing instead of hiding the rest.
"""

from __future__ import annotations

import logging
import os
import secrets
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from autodo.core import generations, health
from autodo.core.health import CheckResult, HealthReport, SpaceReading, StorageObservation
from autodo.core.jobs import JobFailed
from autodo.core.redaction import redact
from autodo.core.vault import Header, VaultError

if TYPE_CHECKING:
    from autodo.instance import Instance

log = logging.getLogger(__name__)
Statvfs = Callable[[Path], os.statvfs_result]
PROBE = "health/probe-"


def free_space(path: Path, statvfs: Statvfs = os.statvfs) -> SpaceReading:
    info = statvfs(path)
    return SpaceReading(path, info.f_bavail * info.f_frsize, info.f_blocks * info.f_frsize)


def distinct_filesystems(paths: Sequence[Path]) -> list[Path]:
    """One path per filesystem among ``paths`` that exist (HLT-006)."""
    seen: set[int] = set()
    result: list[Path] = []
    for path in paths:
        existing = path
        while not existing.exists() and existing != existing.parent:
            existing = existing.parent
        try:
            device = existing.stat().st_dev
        except OSError:
            continue
        if device not in seen:
            seen.add(device)
            result.append(path)
    return result


class HealthService:
    def __init__(
        self,
        instance: Instance,
        statvfs: Statvfs = os.statvfs,
        filesystems: Callable[[Sequence[Path]], list[Path]] = distinct_filesystems,
    ) -> None:
        self.instance = instance
        self.statvfs = statvfs
        self.filesystems = filesystems

    def run(self) -> HealthReport:
        instance = self.instance
        checks: list[tuple[str, Callable[[], CheckResult]]] = [
            ("storage", self._storage),
            ("cloud-storage", self._cloud),
            ("jobs", lambda: health.jobs(instance.histories())),
            ("mail", self._mail),
            ("disk-space", self._disk_space),
            ("calendar-feed", self._calendar_feed),
            ("tailnet", self._tailnet),
        ]
        results: list[CheckResult] = []
        took: list[str] = []
        for name, check in checks:
            started = time.monotonic()
            try:
                results.append(check())
            except Exception as exc:
                results.append(health.crashed(name, redact(f"{type(exc).__name__}: {exc}")))
            took.append(f"{name} {time.monotonic() - started:.1f} s")
        log.info("health checks took: %s", ", ".join(took))
        return HealthReport(tuple(results), instance.clock())

    def _mail(self) -> CheckResult:
        """Each mail connection tied to this instance (HLT-010)."""
        instance = self.instance
        mail = instance.mail
        mailboxes = [
            health.Mailbox(c.name, c.state, c.last_success_at)
            for c in mail.connections()
            if mail.here(c)
        ]
        return health.mail(mailboxes, instance.clock())

    def _calendar_feed(self) -> CheckResult:
        """The public calendar feed on the internet (CAL-011)."""
        calendar = self.instance.calendar
        public = calendar.any_public()
        if public and not calendar.has_tailscale_key():
            return health.calendar_feed(True, None, "no_key")
        if public and calendar.paused():
            return health.calendar_feed(True, None, "paused")
        published = calendar.published()
        return health.calendar_feed(public, published.feed_host, published.feed_problem)

    def _tailnet(self) -> CheckResult:
        """The app on the household's tailnet (WEB-007)."""
        instance = self.instance
        on = instance.claimed() and instance.settings.tailnet
        if on and not instance.calendar.has_tailscale_key():
            return health.tailnet(True, None, "no_key")
        published = instance.calendar.published()
        return health.tailnet(on, published.tailnet_url, published.tailnet_problem)

    def _cloud(self) -> CheckResult:
        instance = self.instance
        connected = instance.cloud.connected()
        return health.cloud_storage(connected, instance.histories(), instance.clock())

    def _storage(self) -> CheckResult:
        """Put, read back and delete a probe object, and compare the vault header (HLT-008)."""
        instance = self.instance
        backend = instance.backend
        obs = StorageObservation(backend.driver, backend.describe(), instance.lease.standing())
        problem: str | None = None
        name = PROBE + secrets.token_hex(6)
        data = secrets.token_bytes(16)
        try:
            backend.put(name, data)
            if backend.get(name) != data:
                problem = "an object read back differently than it was written"
            backend.delete(name)
        except Exception as exc:
            problem = f"it cannot be written: {type(exc).__name__}: {exc}"
        if problem is None:
            try:
                header = instance.vault.header()
                if header.vault_id != instance.keys.vault_id:
                    problem = "its vault header belongs to another vault"
            except VaultError as exc:
                problem = str(exc)
        expired = False
        mirror: tuple[str, str] | None = None
        cloud = instance.cloud
        if problem is None and cloud.connected():
            mirror = (cloud.label() or "", cloud.settings().driver)  # type: ignore[union-attr]
            try:
                remote = cloud.backend()
                names = remote.list(generations.VAULT_HEADER)
                name = generations.VAULT_HEADER
                if name in names and not self._unlocks_this_vault(remote.get(name)):
                    problem = f"the {name} in {cloud.label()} differs from this vault's"
            except JobFailed as exc:
                problem = str(exc)
                expired = "sign in again" in problem
            except Exception as exc:
                problem = f"{cloud.label()} can't be listed: {type(exc).__name__}: {exc}"
        problem = problem and redact(problem)
        return health.storage(
            StorageObservation(
                obs.driver,
                obs.location,
                obs.lease,
                problem,
                expired,
                self._same_as_sync(problem),
                mirror,
            )
        )

    def _unlocks_this_vault(self, header: bytes) -> bool:
        try:
            return Header.from_bytes(header).unlocks_like(self.instance.vault.header())
        except VaultError:
            return False

    def _same_as_sync(self, problem: str | None) -> bool:
        """Whether ``problem`` is the error the latest ``sync`` run failed with (HLT-013)."""
        histories = self.instance.histories()
        if problem is None or not health.sync_failed(histories):
            return False
        latest = histories["sync"].latest
        return latest is not None and health.same_error(problem, latest.message)

    def _disk_space(self) -> CheckResult:
        instance = self.instance
        paths = [instance.paths.root]
        return health.disk_space([free_space(p, self.statvfs) for p in self.filesystems(paths)])
