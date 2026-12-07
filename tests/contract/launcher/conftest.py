"""A sandboxed host for the launcher contract tests (platform/launcher, design D11).

Each test gets its own ``HOME``, config dir and synthetic site (built by ``tools.site`` from
synthetic release records and the real launcher sources), and a ``PATH`` holding the system's
tools *minus* any container runtime, downloader or browser opener. Fake runtimes are added on
request. Nothing reaches a real runtime, the network, or a real instance.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.fixtures.synthetic.site import record, write_records
from tools.site import Inputs, render, write

ROOT = Path(__file__).resolve().parents[3]
LAUNCHER = ROOT / "launcher" / "autodo"
INSTALLER = ROOT / "launcher" / "install.sh"
FAKE = Path(__file__).with_name("fake_runtime.py")
HIDDEN = {
    "cosign",
    "docker",
    "podman",
    "curl",
    "wget",
    "xdg-open",
    "wslview",
    "explorer.exe",
    "dockerd",
}
SHELL = shutil.which("dash") or "/bin/sh"
IMAGE = "ghcr.io/hongaar/autodo"


@pytest.fixture(scope="session")
def system_tools(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Symlinks to every tool in /usr/bin and /bin except runtimes, downloaders and openers."""
    tools = tmp_path_factory.mktemp("tools")
    for directory in ("/usr/bin", "/bin"):
        for entry in sorted(Path(directory).iterdir()):
            target = tools / entry.name
            if entry.name in HIDDEN or target.exists() or target.is_symlink():
                continue
            target.symlink_to(entry)
    return tools


def digest(version: str) -> str:
    return str(record(version, "stable")["digest"])


def ref(version: str) -> str:
    return f"{IMAGE}@{digest(version)}"


class Host:
    def __init__(self, tmp: Path, tools: Path) -> None:
        self.tmp = tmp
        self.home = tmp / "home"
        self.home.mkdir()
        self.bin = tmp / "bin"
        self.bin.mkdir()
        self.tools = tools
        self.site = tmp / "site"
        self.world = tmp / "world.json"
        self.log = tmp / "calls.log"
        self.tty = tmp / "tty"
        self.records: list[dict[str, object]] = []
        self.launcher = LAUNCHER.read_bytes()

    # ── setup ──
    def runtime(self, *names: str) -> Host:
        for name in names:
            wrapper = self.bin / name
            wrapper.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{FAKE}" {name} "$@"\n')
            wrapper.chmod(0o755)
        return self

    def cosign(self) -> Host:
        """Put a fake cosign on PATH; it logs to the same call log, prefixed ``cosign``."""
        return self.runtime("cosign")

    def cosign_calls(self) -> list[list[str]]:
        return [c for c in self.named_calls() if c[0] == "cosign"]

    def named_calls(self) -> list[list[str]]:
        """Every logged call with the program name first, in order."""
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def releases(self, *records: tuple[str, str]) -> Host:
        self.records = [record(v, c) for v, c in records]
        self.publish()
        return self

    def publish(self, launcher: bytes | None = None, sums: str | None = None) -> None:
        """(Re)build the synthetic site with tools.site, from the records and launcher."""
        if launcher is not None:
            self.launcher = launcher
        src = self.tmp / "src"
        shutil.rmtree(src, ignore_errors=True)
        (src / "launcher").mkdir(parents=True)
        (src / "launcher" / "autodo").write_bytes(self.launcher)
        (src / "launcher" / "install.sh").write_bytes(INSTALLER.read_bytes())
        write_records(src / "records", *self.records)
        files = render(
            Inputs(
                sources=ROOT / "site",
                changelog=None,
                releases=src / "records",
                launcher=src / "launcher",
                favicon=ROOT / "nonexistent",
            )
        )
        write(self.site, files)
        if sums is not None:
            (self.site / "SHA256SUMS").write_text(sums)

    def set(self, **values: Any) -> None:
        world = self.state()
        world.update(values)
        self.world.write_text(json.dumps(world))

    def state(self) -> dict[str, Any]:
        return json.loads(self.world.read_text()) if self.world.exists() else {}

    # ── running ──
    def env(self, **extra: str) -> dict[str, str]:
        env = {
            "HOME": str(self.home),
            "PATH": f"{self.bin}:{self.tools}",
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "AUTODO_SITE": str(self.site),
            "AUTODO_TTY": str(self.tty),
            "AUTODO_HEALTH_TIMEOUT": "1",
            "FAKE_WORLD": str(self.world),
            "FAKE_LOG": str(self.log),
            "LANG": "C.UTF-8",
        }
        env.update(extra)
        return env

    def run(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return self._sh(str(LAUNCHER), *args, env=env)

    def install_script(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return self._sh(str(INSTALLER), *args, env=env)

    def _sh(self, script: str, *args: str, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [SHELL, script, *args],
            env=self.env(**env),
            cwd=self.tmp,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def calls(self) -> list[list[str]]:
        if not self.log.exists():
            return []
        return [json.loads(line)[1:] for line in self.log.read_text().splitlines()]

    def runtimes_called(self) -> set[str]:
        if not self.log.exists():
            return set()
        return {json.loads(line)[0] for line in self.log.read_text().splitlines()}

    def forget_calls(self) -> None:
        self.log.unlink(missing_ok=True)

    def settings(self, instance: str = "autodo") -> dict[str, str]:
        path = self.home / ".config" / "autodo" / f"{instance}.env"
        lines = path.read_text().splitlines()
        return dict(line.split("=", 1) for line in lines if not line.startswith("#"))

    def volume(self, name: str) -> list[str]:
        return list(self.state()["volumes"][name]["content"])


@pytest.fixture
def host(tmp_path: Path, system_tools: Path) -> Iterator[Host]:
    yield Host(tmp_path, system_tools)


@pytest.fixture
def installed(host: Host) -> Host:
    """Instance ``autodo`` at 1.0.0 on the fake docker, with stable 1.1.0 not yet published."""
    host.runtime("docker").releases(("1.0.0", "stable"))
    result = host.run("install")
    assert result.returncode == 0, result.stderr
    host.forget_calls()
    return host


def mutating(calls: list[list[str]]) -> list[list[str]]:
    """Calls that change something: everything but reads."""
    reads = {"info", "inspect", "logs", "exec"}
    return [
        c
        for c in calls
        if c[0] not in reads
        and c[:2] not in (["image", "inspect"], ["volume", "inspect"], ["volume", "ls"])
    ]
