"""The update link: registering it, and what opens when it is pressed (LCH-025, LCH-026).

On Linux the sandboxed ``HOME`` holds the registration and a fake ``xdg-mime`` records the call; on
Windows the twin writes a registry key of the test's own.
"""

from __future__ import annotations

import shutil
import subprocess
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.contract.launcher.conftest import PWSH, WINDOWS, Host, digest, mutating, ref

FLAG = "AUTODO_UPDATE_LINK=1"
DESKTOP = {"DISPLAY": ":0"}


class Linked:
    """A host whose launcher is installed where the installer puts it, with a place to register."""

    def __init__(self, host: Host) -> None:
        self.host = host
        self.key = f"HKCU:\\Software\\Classes\\autodo-test-{uuid.uuid4().hex}"
        host.launcher_path.parent.mkdir(parents=True)
        shutil.copyfile(host.site / host.launcher_name, host.launcher_path)
        host.launcher_path.chmod(0o755)
        self.mime = host.tmp / "mime.log"
        self.opener()

    def opener(self, code: int = 0) -> None:
        """The system's own way to register a link on Linux, answering ``code``."""
        if WINDOWS:
            return
        for name in ("xdg-mime", "update-desktop-database"):
            tool = self.host.bin / name
            tool.unlink(missing_ok=True)
            tool.write_text(f'#!/bin/sh\necho "{name} $*" >> "{self.mime}"\nexit {code}\n')
            tool.chmod(0o755)

    def run(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return self.host.run(*args, **({"AUTODO_LINK_KEY": self.key} | DESKTOP | env))

    @property
    def file(self) -> Path:
        return self.host.home / ".local" / "share" / "applications" / "autodo-update.desktop"

    def _reg(self, command: str) -> str:
        assert PWSH
        done = subprocess.run(
            [PWSH, "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True, text=True, timeout=60, check=False,
        )  # fmt: skip
        return done.stdout.strip()

    def command(self) -> str | None:
        """The registered command, or ``None``."""
        if WINDOWS:
            path = f"{self.key}\\shell\\open\\command"
            read = f"(Get-ItemProperty -LiteralPath '{path}').'(default)'"
            return self._reg(f"if (Test-Path '{path}') {{ {read} }}") or None
        if not self.file.exists():
            return None
        lines = self.file.read_text().splitlines()
        assert "MimeType=x-scheme-handler/autodo;" in lines and "Terminal=true" in lines
        return next(x.removeprefix("Exec=") for x in lines if x.startswith("Exec="))

    def forget(self) -> None:
        if WINDOWS:
            self._reg(f"Remove-Item -Recurse -Force '{self.key}' -ErrorAction SilentlyContinue")

    def container_run(self) -> list[str]:
        return [c for c in self.host.raw_calls() if c[:2] == ["run", "-d"]][-1]


@pytest.fixture
def linked(host: Host) -> Iterator[Linked]:
    if host.ps and not WINDOWS:
        pytest.skip("the twin registers its link in the Windows registry")
    host.runtime("docker").releases(("1.0.0", "stable"))
    found = Linked(host)
    yield found
    found.forget()


@pytest.mark.spec("LCH-025.a")
def test_registered_on_install(linked: Linked) -> None:
    result = linked.run("install")
    assert result.returncode == 0, result.stderr
    command = linked.command()
    assert command is not None
    assert str(linked.host.launcher_path) in command and command.endswith(" update-link")
    assert "%" not in command  # no placeholder for the link's text
    run = linked.container_run()
    assert run[run.index(FLAG) - 1] == "-e"
    if not WINDOWS:
        default = "xdg-mime default autodo-update.desktop x-scheme-handler/autodo"
        assert default in linked.mime.read_text().splitlines()


@pytest.mark.spec("LCH-025.a")
def test_registered_by_the_first_upgrade_that_knows_it(linked: Linked) -> None:
    host = linked.host
    host.launcher_path.rename(host.launcher_path.with_suffix(".away"))
    assert linked.run("install").returncode == 0
    assert linked.command() is None and FLAG not in linked.container_run()
    host.launcher_path.with_suffix(".away").rename(host.launcher_path)
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    assert linked.run("upgrade").returncode == 0
    assert linked.command() is not None and FLAG in linked.container_run()


@pytest.mark.spec("LCH-025.a")
@pytest.mark.skipif(WINDOWS, reason="a session without a display is a Linux thing")
def test_kept_when_upgrading_over_ssh_or_recreating(linked: Linked) -> None:
    assert linked.run("install").returncode == 0
    linked.host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    for command in (("upgrade",), ("lan", "on"), ("rollback",)):
        assert linked.run(*command, DISPLAY="").returncode == 0
        assert linked.command() is not None and FLAG in linked.container_run()


@pytest.mark.spec("LCH-025.b")
@pytest.mark.parametrize(
    "env",
    [{"DISPLAY": ""}, {"WSL_DISTRO_NAME": "Ubuntu"}, {"AUTODO_INSTANCE": "autodo-test"}],
    ids=["no-desktop", "wsl", "another-instance"],
)
def test_not_registered(linked: Linked, env: dict[str, str]) -> None:
    if WINDOWS and "AUTODO_INSTANCE" not in env:
        pytest.skip("Windows always has a desktop")
    result = linked.run("install", **env)
    assert result.returncode == 0, result.stderr
    assert linked.command() is None
    assert FLAG not in linked.container_run()


@pytest.mark.spec("LCH-025.b")
def test_another_instance_leaves_the_link_alone(linked: Linked) -> None:
    assert linked.run("install").returncode == 0
    other = {"AUTODO_INSTANCE": "autodo-test"}
    assert linked.run("install", "--port", "9443", **other).returncode == 0
    assert FLAG not in linked.container_run()
    assert linked.run("uninstall", **other).returncode == 0
    assert linked.command() is not None


@pytest.mark.spec("LCH-025.c")
def test_registering_fails(linked: Linked) -> None:
    linked.opener(code=3)
    extra = {"AUTODO_LINK_KEY": "NOWHERE:\\autodo"} if WINDOWS else {}
    result = linked.run("install", **extra)
    assert result.returncode == 0, result.stderr
    assert "autodo 1.0.0 is running: https://localhost:8443/" in result.stdout
    assert "Updating from the web page isn't available" in result.stdout
    assert linked.command() is None
    assert FLAG not in linked.container_run()


@pytest.mark.spec("LCH-025.d")
def test_removed_on_uninstall(linked: Linked) -> None:
    assert linked.run("install").returncode == 0
    assert linked.command() is not None
    result = linked.run("uninstall")
    assert result.returncode == 0, result.stderr
    assert linked.command() is None


@pytest.mark.spec("LCH-017.a")
@pytest.mark.skipif(not WINDOWS, reason="the twin registers its link in the Windows registry")
def test_run_flags_on_wslc_with_the_link(linked: Linked) -> None:
    assert linked.run("install").returncode == 0
    run = linked.container_run()
    at = run.index("AUTODO_RUNTIME=wslc")
    assert run[at - 1 : at + 5] == [
        "-e", "AUTODO_RUNTIME=wslc", "-e", FLAG, "-v", "autodo-state:/state",
    ]  # fmt: skip


# ── LCH-026 what the link opens ─────────────────────────────────────────────
@pytest.fixture
def behind(installed: Host) -> Host:
    """1.0.0 runs and stable 1.1.0 is out."""
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    return installed


@pytest.mark.spec("LCH-026.a")
def test_confirmed(behind: Host) -> None:
    behind.tty.write_text("y\n\n")
    result = behind.run("update-link")
    assert result.returncode == 0, result.stderr
    before, after = result.stdout.split("Update now? [y/N] ")
    for part in ("1.0.0", "1.1.0", "https://autodo.now/changelog/#v1.1.0"):
        assert part in before
    assert "autodo is upgraded to 1.1.0" in after
    assert "Press Enter to close this window." in after
    assert behind.settings()["version"] == "1.1.0"
    calls = mutating(behind.calls())
    assert calls[0] == ["pull", ref("1.1.0")]
    assert calls[1] == ["stop", "autodo"]
    assert "autodo-state-pre-1.0.0" in behind.state()["volumes"]


@pytest.mark.spec("LCH-026.a")
def test_a_failed_upgrade_keeps_its_window(behind: Host) -> None:
    behind.set(unhealthy=[digest("1.1.0")])
    behind.tty.write_text("y\n\n")
    result = behind.run("update-link")
    assert behind.settings()["version"] == "1.0.0"
    assert result.returncode == 1
    assert "is running again with the state from before the upgrade" in result.stderr
    assert "Press Enter to close this window." in result.stdout


@pytest.mark.spec("LCH-026.b")
@pytest.mark.parametrize("answer", ["n\n\n", "\n\n", "", "autodo\n\n"])
def test_not_confirmed(behind: Host, answer: str) -> None:
    behind.tty.write_text(answer)
    result = behind.run("update-link")
    assert result.returncode == 0, result.stderr
    assert "Nothing was changed." in result.stdout
    assert mutating(behind.calls()) == []


@pytest.mark.spec("LCH-026.b")
def test_nothing_without_a_terminal(behind: Host) -> None:
    result = behind.run("update-link")  # no terminal file
    assert result.returncode == 1
    assert "autodo upgrade" in result.stderr
    assert behind.calls() == []


@pytest.mark.spec("LCH-026.c")
def test_the_links_text_changes_nothing(behind: Host) -> None:
    behind.tty.write_text("\n\n")
    plain = behind.run("update-link")
    sneaky = behind.run("update-link", "autodo://uninstall?--purge")
    assert (sneaky.returncode, sneaky.stdout) == (plain.returncode, plain.stdout)
    assert mutating(behind.calls()) == []


@pytest.mark.spec("LCH-026.d")
def test_nothing_newer(installed: Host) -> None:
    installed.tty.write_text("\n")
    result = installed.run("update-link")
    assert result.returncode == 0, result.stderr
    assert "autodo 1.0.0 is up to date (stable)." in result.stdout
    assert "Update now?" not in result.stdout
    assert "Press Enter to close this window." in result.stdout
    assert mutating(installed.calls()) == []
