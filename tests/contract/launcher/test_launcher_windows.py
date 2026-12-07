"""The Windows installer and what the PowerShell twin does on ``wslc`` (LCH-015, LCH-017, LCH-018).

Every LCH-002 to LCH-014 scenario also runs against the twin through the ``host`` fixture
(LCH-016.a); this module covers what is Windows-only.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from tests.contract.launcher.conftest import WINDOWS, Host, digest, ref

WSLC_SUBCOMMANDS = {"version", "pull", "inspect", "rmi", "run", "start", "stop", "remove", "logs",
                    "exec"}  # fmt: skip
WSLC_VOLUME = {"create", "inspect", "ls", "rm"}


@pytest.fixture
def ps_host(tmp_path: Path, system_tools: Path) -> Host:
    return Host(tmp_path, system_tools, "ps")


# ── LCH-015 the Windows installer ───────────────────────────────────────────
@pytest.mark.spec("LCH-015.a")
def test_fresh_install_on_windows(ps_host: Host) -> None:
    host = ps_host
    host.runtime("wslc").releases(("1.0.0", "stable"), ("1.1.0-rc.1", "next"))
    result = host.install_script("--channel", "next")
    assert result.returncode == 0, result.stderr
    assert host.launcher_path.read_bytes() == (host.site / "autodo.ps1").read_bytes()
    shim = (host.bin_dir / "autodo.cmd").read_text()
    assert "-ExecutionPolicy Bypass" in shim
    assert "autodo.ps1" in shim
    assert str(host.bin_dir) in result.stdout
    assert "Open a new terminal" in result.stdout
    assert ["pull", ref("1.1.0-rc.1")] in host.calls()
    assert host.settings()["channel"] == "next"
    if WINDOWS:  # the user PATH is a Windows thing; elsewhere the installer only says so
        import winreg  # type: ignore[import-not-found,unused-ignore]

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:  # type: ignore[attr-defined,unused-ignore]
            path, _ = winreg.QueryValueEx(key, "Path")  # type: ignore[attr-defined,unused-ignore]
        assert str(host.bin_dir) in str(path).split(";")


@pytest.mark.spec("LCH-015.b")
def test_windows_checksum_mismatch_installs_nothing(ps_host: Host) -> None:
    host = ps_host
    host.runtime("wslc").releases(("1.0.0", "stable"))
    wrong = hashlib.sha256(b"something else").hexdigest()
    host.publish(sums=f"{wrong}  autodo.ps1\n")
    result = host.install_script()
    assert result.returncode != 0
    assert "did not match its checksum" in result.stderr
    assert not host.launcher_path.exists()
    assert host.raw_calls() == [["version"]]


@pytest.mark.spec("LCH-015.c")
def test_no_wslc(ps_host: Host) -> None:
    host = ps_host
    host.releases(("1.0.0", "stable"))
    result = host.install_script()
    assert result.returncode != 0
    assert "WSL 3.0.5 or later" in result.stderr
    assert "wslc" in result.stderr
    assert "https://autodo.now/install/#windows" in result.stderr
    assert not host.bin_dir.exists()


# ── LCH-017 driving wslc ────────────────────────────────────────────────────
@pytest.mark.spec("LCH-017.a")
def test_run_flags_on_wslc(ps_host: Host) -> None:
    host = ps_host
    host.runtime("wslc").releases(("1.0.0", "stable"))
    result = host.run("install")
    assert result.returncode == 0, result.stderr
    run = next(c for c in host.raw_calls() if c[0] == "run")
    assert run == [
        "run", "-d", "--name", "autodo", "--label", "now.autodo.launcher=autodo",
        "--restart", "always", "-p", "127.0.0.1:8443:8443", "-e", "AUTODO_RUNTIME=wslc",
        "-v", "autodo-state:/state", ref("1.0.0"),
    ]  # fmt: skip
    assert host.settings()["runtime"] == "wslc"


def _wslc_call_ok(call: list[str]) -> bool:
    if call[0] == "volume":
        return call[1] in WSLC_VOLUME
    if call[0] == "exec":
        return call == ["exec", "autodo-test", "autodo", "healthcheck"]
    return call[0] in WSLC_SUBCOMMANDS


@pytest.mark.spec("LCH-017.b")
def test_inspection_through_json_only(ps_host: Host) -> None:
    host = ps_host
    instance = {"AUTODO_INSTANCE": "autodo-test"}
    host.runtime("wslc").releases(("1.0.0", "stable"))
    assert host.run("install", **instance).returncode == 0
    assert "running" in host.run("status", **instance).stdout
    assert host.run("stop", **instance).returncode == 0
    assert "exited" in host.run("status", **instance).stdout
    assert host.run("start", **instance).returncode == 0
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    assert host.run("upgrade", **instance).returncode == 0
    assert host.settings("autodo-test")["version"] == "1.1.0"
    assert host.run("rollback", **instance).returncode == 0
    assert host.settings("autodo-test")["digest"] == digest("1.0.0")
    host.tty.write_text("autodo-test\n")
    result = host.run("uninstall", "--purge", **instance)
    assert result.returncode == 0, result.stderr

    calls = host.raw_calls()
    assert len(calls) > 20
    assert [c for c in calls if any("{{" in a for a in c)] == []
    assert [c for c in calls if not _wslc_call_ok(c)] == []
    formats = {c[c.index("--format") + 1] for c in calls if "--format" in c}
    assert formats <= {"json"}
    assert host.state()["volumes"] == {}
    assert host.state()["containers"] == {}


# ── LCH-018 Windows paths ───────────────────────────────────────────────────
@pytest.mark.spec("LCH-018.a")
def test_windows_paths(ps_host: Host) -> None:
    host = ps_host
    host.runtime("wslc").releases(("1.0.0", "stable"))
    result = host.run("install")
    assert result.returncode == 0, result.stderr
    run = next(c for c in host.raw_calls() if c[0] == "run")
    assert [run[i + 1] for i, a in enumerate(run) if a == "-v"] == ["autodo-state:/state"]
    settings = host.home / ".config" / "autodo" / "autodo.env"  # %APPDATA%\autodo\autodo.env
    assert host.settings_path() == settings
    assert not [line for line in settings.read_text().splitlines() if line.startswith("backup=")]

    opened = host.tmp / "opened"
    if not WINDOWS:  # on Windows the default browser opens; elsewhere the twin uses xdg-open
        opener = host.bin / "xdg-open"
        opener.write_text(f'#!/bin/sh\necho "$@" > "{opened}"\n')
        opener.chmod(0o755)
    result = host.run("open")
    assert result.returncode == 0, result.stderr
    assert "https://localhost:8443/" in result.stdout
    if not WINDOWS:
        assert opened.read_text().strip() == "https://localhost:8443/"
