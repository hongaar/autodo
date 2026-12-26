"""A sandboxed host for the launcher contract tests (platform/launcher, design D11).

Each test gets its own ``HOME``, config dir and synthetic site (built by ``tools.site`` from
synthetic release records and the real launcher sources), and a ``PATH`` holding the system's
tools *minus* any container runtime, downloader or browser opener. Fake runtimes are added on
request. Nothing reaches a real runtime, the network, or a real instance.
"""

from __future__ import annotations

import json
import os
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
PS_LAUNCHER = ROOT / "launcher" / "autodo.ps1"
PS_INSTALLER = ROOT / "launcher" / "install.ps1"
# On Windows (the CI job of design D3) only the twin runs, under Windows PowerShell 5.1.
WINDOWS = os.name == "nt"
PWSH = shutil.which("powershell.exe") if WINDOWS else shutil.which("pwsh")
FLAVOURS = ("ps",) if WINDOWS else ("sh", "ps")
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
    "wslc",
    "pwsh",
}
SHELL = shutil.which("dash") or "/bin/sh"
IMAGE = "ghcr.io/hongaar/autodo"


@pytest.fixture(scope="session")
def system_tools(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Symlinks to every tool in /usr/bin and /bin except runtimes, downloaders and openers."""
    tools = tmp_path_factory.mktemp("tools")
    if WINDOWS:
        return tools
    for directory in ("/usr/bin", "/bin"):
        for entry in sorted(Path(directory).iterdir()):
            target = tools / entry.name
            if entry.name in HIDDEN or target.exists() or target.is_symlink():
                continue
            target.symlink_to(entry)
    return tools


def _system_path() -> list[str]:
    """On Windows, the system PATH minus any folder with a real runtime or opener: a test must
    never reach a real ``wslc`` (P2), and the runner has one. Elsewhere ``system_tools``."""
    if not WINDOWS:
        return []
    real = ("wslc.exe", "docker.exe", "podman.exe", "cosign.exe")
    return [
        p
        for p in os.environ.get("PATH", "").split(os.pathsep)
        if p and not any((Path(p) / name).exists() for name in real)
    ]


def digest(version: str) -> str:
    return str(record(version, "stable")["digest"])


def ref(version: str) -> str:
    return f"{IMAGE}@{digest(version)}"


class Host:
    """A sandboxed host for one launcher flavour: ``sh`` (the POSIX launcher on docker or podman)
    or ``ps`` (the PowerShell twin on ``wslc``, LCH-016). For ``ps``, calls are reported in the
    docker vocabulary (``calls``) so one test states one scenario for both; ``raw_calls`` keeps
    what ``wslc`` actually received (LCH-017)."""

    def __init__(self, tmp: Path, tools: Path, flavour: str = "sh") -> None:
        self.flavour = flavour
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
        self.launcher = (PS_LAUNCHER if flavour == "ps" else LAUNCHER).read_bytes()
        self.localappdata = self.home / "AppData" / "Local"

    # ── flavour ──
    @property
    def ps(self) -> bool:
        return self.flavour == "ps"

    @property
    def launcher_name(self) -> str:
        return "autodo.ps1" if self.ps else "autodo"

    @property
    def bin_dir(self) -> Path:
        """Where the installer puts the launcher."""
        if self.ps:
            return self.localappdata / "autodo" / "bin"
        return self.home / ".local" / "bin"

    @property
    def launcher_path(self) -> Path:
        """The twin sits one folder below ``bin``, behind the ``autodo.cmd`` shim (LCH-015)."""
        if self.ps:
            return self.bin_dir / "launcher" / self.launcher_name
        return self.bin_dir / self.launcher_name

    def settings_path(self, instance: str = "autodo") -> Path:
        return self.home / ".config" / "autodo" / f"{instance}.env"

    @property
    def runtime_name(self) -> str:
        """The runtime the settings file records after ``runtime("docker")``."""
        return "wslc" if self.ps else "docker"

    # ── setup ──
    def runtime(self, *names: str) -> Host:
        """Fake runtimes on PATH. The twin only knows ``wslc``, so for ``ps`` docker and podman
        both mean a fake ``wslc``."""
        if self.ps:
            names = tuple(dict.fromkeys("wslc" if n in ("docker", "podman") else n for n in names))
        for name in names:
            if WINDOWS:
                wrapper = self.bin / f"{name}.cmd"
                wrapper.write_text(
                    f'@"{sys.executable}" "{FAKE}" {name} %*\r\n@exit /b %ERRORLEVEL%\r\n'
                )
                continue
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
        own, other = ("autodo.ps1", "autodo") if self.ps else ("autodo", "autodo.ps1")
        (src / "launcher" / own).write_bytes(self.launcher)
        (src / "launcher" / other).write_bytes((LAUNCHER if self.ps else PS_LAUNCHER).read_bytes())
        (src / "launcher" / "install.sh").write_bytes(INSTALLER.read_bytes())
        (src / "launcher" / "install.ps1").write_bytes(PS_INSTALLER.read_bytes())
        write_records(src / "records", *self.records)
        files = render(
            Inputs(
                sources=ROOT / "site",
                changelog=None,
                releases=src / "records",
                launcher=src / "launcher",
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
        env: dict[str, str] = {}
        if WINDOWS:  # Windows programs need SystemRoot, TEMP and friends
            env.update(os.environ)
            env.pop("PSModulePath", None)  # the runner's PowerShell 7 modules, not 5.1's own
        env |= {
            "HOME": str(self.home),
            "PATH": os.pathsep.join([str(self.bin), str(self.tools), *_system_path()]),
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "AUTODO_SITE": str(self.site),
            "AUTODO_TTY": str(self.tty),
            "AUTODO_HEALTH_TIMEOUT": "1",
            "FAKE_WORLD": str(self.world),
            "FAKE_LOG": str(self.log),
            "LANG": "C.UTF-8",
        }
        if self.ps:
            env.update(
                APPDATA=str(self.home / ".config"),
                LOCALAPPDATA=str(self.localappdata),
                AUTODO_LINK_KEY="NOWHERE:\\autodo",  # never this computer's own link (LCH-025)
                POWERSHELL_TELEMETRY_OPTOUT="1",
                POWERSHELL_UPDATECHECK="Off",
                DOTNET_CLI_TELEMETRY_OPTOUT="1",
            )
        env.update(extra)
        return env

    def run(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return self._sh(str(PS_LAUNCHER if self.ps else LAUNCHER), *args, env=env)

    def install_script(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return self._sh(str(PS_INSTALLER if self.ps else INSTALLER), *args, env=env)

    def _sh(self, script: str, *args: str, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
        if self.ps:
            assert PWSH, "PowerShell is needed for the twin's contract tests"
            command = [PWSH, "-NoProfile", "-NonInteractive", "-File", script, *args]
        else:
            command = [SHELL, script, *args]
        return subprocess.run(
            command,
            env=self.env(**env),
            cwd=self.tmp,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def raw_calls(self) -> list[list[str]]:
        """Runtime calls exactly as the runtime received them (cosign's left out)."""
        return [c[1:] for c in self.named_calls() if c[0] != "cosign"]

    def calls(self) -> list[list[str]]:
        """Runtime calls, with ``wslc`` calls in the docker vocabulary (LCH-016.a)."""
        if not self.ps:
            return [c[1:] for c in self.named_calls()]
        out: list[list[str]] = []
        for line in self.log.read_text().splitlines() if self.log.exists() else []:
            name, *call = json.loads(line)
            out.append(call if name == "cosign" else to_docker(call))
        return out

    def runtimes_called(self) -> set[str]:
        if not self.log.exists():
            return set()
        return {json.loads(line)[0] for line in self.log.read_text().splitlines()}

    def forget_calls(self) -> None:
        self.log.unlink(missing_ok=True)

    def settings(self, instance: str = "autodo") -> dict[str, str]:
        path = self.settings_path(instance)
        lines = path.read_text().splitlines()
        return dict(line.split("=", 1) for line in lines if not line.startswith("#"))

    def volume(self, name: str) -> list[str]:
        return list(self.state()["volumes"][name]["content"])


def to_docker(call: list[str]) -> list[str]:
    """A ``wslc`` call in the docker vocabulary the scenarios are written in."""
    if call[:1] == ["version"]:
        return ["info"]
    if call[:1] == ["remove"]:
        return ["rm", *call[1:]]
    if call[:1] == ["rmi"]:
        return ["image", "rm", *call[1:]]
    if call[:1] == ["inspect"] and _value(call, "--type") == "image":
        return ["image", "inspect", call[-1]]
    if call[:1] == ["inspect"]:
        return ["inspect", "--type", _value(call, "--type") or "container", call[-1]]
    if call[:2] == ["volume", "inspect"]:
        return ["volume", "inspect", call[-1]]
    if call[:2] == ["volume", "ls"]:
        return [c for c in call if c != "-q"]
    if call[:1] == ["run"] and "AUTODO_RUNTIME=wslc" in call:
        at = call.index("AUTODO_RUNTIME=wslc")
        call = call[: at - 1] + call[at + 1 :]  # CTR-005.c: only the twin passes it
    if call[:1] == ["run"]:
        return ["unless-stopped" if c == "always" and call[i - 1] == "--restart" else c
                for i, c in enumerate(call)]  # fmt: skip
    return call


def _value(call: list[str], flag: str) -> str:
    return call[call.index(flag) + 1] if flag in call else ""


@pytest.fixture(params=FLAVOURS)
def host(request: pytest.FixtureRequest, tmp_path: Path, system_tools: Path) -> Iterator[Host]:
    """A sandboxed host for each launcher: the POSIX one and its PowerShell twin (LCH-016.a)."""
    yield Host(tmp_path, system_tools, request.param)


@pytest.fixture
def sh_host(tmp_path: Path, system_tools: Path) -> Iterator[Host]:
    """A sandboxed host for what only the POSIX launcher does (install.sh, docker or podman)."""
    if WINDOWS:
        pytest.skip("the POSIX launcher doesn't run on Windows")
    yield Host(tmp_path, system_tools, "sh")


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
