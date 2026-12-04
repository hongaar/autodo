"""restic adapter for the backup target port (spec platform/backup-restore, design decision 3).

restic gets the repository password only on its standard input; no argument or environment
variable of the restic process contains it (BAK-003.b, VLT-004.a). The password comes from the
vault's ``restic`` purpose key.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from autodo.adapters import processes
from autodo.core.redaction import redact
from autodo.ports.backup import BackupError, RepositoryMissing, RetentionPolicy, Snapshot

_STRIPPED = (
    "RESTIC_PASSWORD",
    "RESTIC_PASSWORD_FILE",
    "RESTIC_PASSWORD_COMMAND",
    "RESTIC_REPOSITORY",
    "RESTIC_REPOSITORY_FILE",
)
_FRACTION = re.compile(r"\.(\d{6})\d*")


class RepositoryExists(BackupError):
    pass


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(_FRACTION.sub(r".\1", value.replace("Z", "+00:00")))


class ResticTarget:
    def __init__(
        self,
        repository: Path,
        password: Callable[[], str],
        executable: str = "restic",
        env: Mapping[str, str] | None = None,
    ) -> None:
        self.repository = repository
        self.password = password
        self.executable = executable
        self._base_env = env

    def _env(self) -> dict[str, str]:
        env = dict(os.environ if self._base_env is None else self._base_env)
        for name in _STRIPPED:
            env.pop(name, None)
        return env

    def _run(self, *args: str, repeat_password: bool = False) -> subprocess.CompletedProcess[str]:
        argv = [self.executable, "--repo", str(self.repository), "--no-cache", *args]
        password = self.password() + "\n"
        try:
            proc = processes.run(
                argv, input=password * 2 if repeat_password else password, env=self._env()
            )
        except FileNotFoundError:
            raise BackupError("`restic` is not installed; see docs/runbooks/backup.md") from None
        if proc.returncode != 0:
            lines = [line for line in proc.stderr.strip().splitlines() if line.strip()]
            detail = "; ".join(lines[-3:]) if lines else f"exit code {proc.returncode}"
            raise BackupError(redact(f"restic {args[0]} failed: {detail}"))
        return proc

    # ── port ────────────────────────────────────────────────────────────────
    def exists(self) -> bool:
        return (self.repository / "config").is_file()

    def init(self) -> None:
        if self.exists():
            raise RepositoryExists(f"a restic repository already exists at {self.repository}")
        self.repository.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._run("init", repeat_password=True)

    def opens(self) -> bool:
        """True when the repository exists and this password opens it (BAK-001.d)."""
        if not self.exists():
            return False
        try:
            self._run("cat", "config")
        except BackupError:
            return False
        return True

    def _require(self) -> None:
        if not self.exists():
            raise RepositoryMissing(
                f"no restic repository at {self.repository}; set the backup target again on "
                "the settings page"
            )

    def backup(
        self,
        paths: list[Path],
        excludes: list[str],
        tags: list[str],
        time: datetime | None = None,
    ) -> str:
        self._require()
        args = ["backup", "--json"]
        for pattern in excludes:
            args += ["--exclude", pattern]
        for tag in tags:
            args += ["--tag", tag]
        if time is not None:
            args += ["--time", time.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S")]
        args += [str(p) for p in paths]
        proc = self._run(*args)
        for line in reversed(proc.stdout.splitlines()):
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(message, dict):
                data = cast(dict[str, Any], message)
                if data.get("message_type") == "summary":
                    return str(data["snapshot_id"])
        raise BackupError("restic backup did not report a snapshot id")

    def forget(self, policy: RetentionPolicy, tag: str) -> None:
        self._require()
        self._run(
            "forget",
            "--tag",
            tag,
            "--keep-daily",
            str(policy.daily),
            "--keep-weekly",
            str(policy.weekly),
            "--keep-monthly",
            str(policy.monthly),
            "--keep-yearly",
            str(policy.yearly),
            "--prune",
        )

    def check(self, read_data_subset: str | None = None, read_all: bool = False) -> None:
        self._require()
        args = ["check"]
        if read_all:
            args.append("--read-data")
        elif read_data_subset is not None:
            args.append(f"--read-data-subset={read_data_subset}")
        self._run(*args)

    def snapshots(self, tag: str | None = None) -> list[Snapshot]:
        self._require()
        args = ["snapshots", "--json"]
        if tag is not None:
            args += ["--tag", tag]
        output = self._run(*args).stdout
        # restic may print a notice such as "reading repository password from stdin" first
        lines = [line for line in output.splitlines() if line.lstrip().startswith("[")]
        raw = json.loads(lines[-1] if lines else "[]")
        items = cast(list[dict[str, Any]], raw if isinstance(raw, list) else [])
        result = [
            Snapshot(
                id=str(item["id"]),
                time=_parse_time(str(item["time"])),
                paths=tuple(str(p) for p in cast(list[object], item.get("paths") or [])),
                tags=tuple(str(t) for t in cast(list[object], item.get("tags") or [])),
            )
            for item in items
        ]
        return sorted(result, key=lambda s: s.time)

    def restore(self, snapshot_id: str, target: Path) -> None:
        self._require()
        self._run("restore", snapshot_id, "--target", str(target))

    def list_files(self, snapshot_id: str) -> list[str]:
        self._require()
        paths: list[str] = []
        for line in self._run("ls", "--json", snapshot_id).stdout.splitlines():
            try:
                node = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(node, dict):
                data = cast(dict[str, Any], node)
                if data.get("struct_type") == "node" and "path" in data:
                    paths.append(str(data["path"]))
        return paths
