"""The Windows installer and what the PowerShell twin does on ``wslc`` (LCH-015, LCH-017, LCH-018).

Every LCH-002 to LCH-014 scenario also runs against the twin through the ``host`` fixture
(LCH-016.a); this module covers what is Windows-only.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest

from tests.contract.launcher.conftest import PS_INSTALLER, PWSH, WINDOWS, Host, digest, ref

WSLC_SUBCOMMANDS = {"version", "pull", "inspect", "rmi", "run", "start", "stop", "remove", "logs",
                    "exec"}  # fmt: skip
WSLC_VOLUME = {"create", "inspect", "ls", "rm"}


@pytest.fixture
def ps_host(tmp_path: Path, system_tools: Path) -> Host:
    return Host(tmp_path, system_tools, "ps")


def _ps1_in_bin(host: Host) -> list[str]:
    """``.ps1`` files right in the folder on PATH: PowerShell would run one before the shim."""
    return sorted(p.name for p in host.bin_dir.glob("*.ps1"))


def _shim_target(host: Host) -> Path:
    """The script ``autodo.cmd`` runs, with ``%~dp0`` (the shim's own folder) filled in."""
    line = (host.bin_dir / "autodo.cmd").read_text().splitlines()[0]
    quoted = line.split('-File "', 1)[1].split('"', 1)[0]
    return host.bin_dir / quoted.replace("%~dp0", "").replace("\\", "/")


def _powershell(host: Host, command: str, **env: str) -> subprocess.CompletedProcess[str]:
    assert PWSH, "PowerShell is needed for the twin's contract tests"
    return subprocess.run(
        [PWSH, "-NoProfile", "-NonInteractive", "-Command", command],
        env=host.env(**env),
        cwd=host.tmp,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


# ── LCH-015 the Windows installer ───────────────────────────────────────────
@pytest.mark.spec("LCH-015.a")
def test_fresh_install_on_windows(ps_host: Host) -> None:
    host = ps_host
    host.runtime("wslc").releases(("1.0.0", "stable"), ("1.1.0-rc.1", "next"))
    result = host.install_script("--channel", "next")
    assert result.returncode == 0, result.stderr
    assert host.launcher_path == host.bin_dir / "launcher" / "autodo.ps1"
    assert host.launcher_path.read_bytes() == (host.site / "autodo.ps1").read_bytes()
    assert _ps1_in_bin(host) == []
    shim = (host.bin_dir / "autodo.cmd").read_text()
    assert "-ExecutionPolicy Bypass" in shim
    assert '"%~dp0launcher\\autodo.ps1" %*' in shim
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
    assert not (host.bin_dir / "autodo.ps1").exists()
    assert host.raw_calls() == [["version"]]


@pytest.mark.spec("LCH-015.c")
def test_no_wslc(ps_host: Host) -> None:
    host = ps_host
    host.releases(("1.0.0", "stable"))
    result = host.install_script()
    assert result.returncode != 0
    assert "WSL 3.0.5 or later" in result.stderr
    assert "wslc" in result.stderr
    assert "https://autodo.now/#windows" in result.stderr
    assert not host.bin_dir.exists()


@pytest.mark.spec("LCH-015.d")
def test_restricted_execution_policy(ps_host: Host) -> None:
    host = ps_host
    host.runtime("wslc").releases(("1.0.0", "stable"), ("1.1.0-rc.1", "next"))
    # `PSExecutionPolicyPreference` is the Process scope of the execution policy, which wins over
    # CurrentUser and LocalMachine. PowerShell enforces the policy only on Windows.
    restricted = {"PSExecutionPolicyPreference": "Restricted"}
    # As `irm https://autodo.now/install.ps1 | iex` runs it: a script block, never a script file.
    source = str(PS_INSTALLER).replace("'", "''")
    block = f"[scriptblock]::Create([IO.File]::ReadAllText('{source}'))"
    result = _powershell(host, f"& ({block}) --channel next; exit $LASTEXITCODE", **restricted)
    assert result.returncode == 0, result.stderr
    assert _ps1_in_bin(host) == []
    assert _shim_target(host) == host.launcher_path
    on_path = {"PATH": f"{host.bin_dir};{host.env()['PATH']}"}
    if WINDOWS:
        # The policy is in force: the launcher itself, run as a script file, is refused.
        refused = _powershell(host, f"& '{host.launcher_path}' status", **restricted)
        assert refused.returncode != 0
        assert "running scripts is disabled" in " ".join((refused.stdout + refused.stderr).split())
        typed = [
            _powershell(host, "autodo status; exit $LASTEXITCODE", **restricted, **on_path),
            subprocess.run(
                ["cmd.exe", "/d", "/c", "autodo status"],
                env=host.env(**restricted, **on_path),
                cwd=host.tmp,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            ),
        ]
    else:  # the shim is for cmd.exe: run what it runs, the way it runs it
        typed = [
            _powershell(
                host,
                f"& '{host.launcher_path}' status; exit $LASTEXITCODE",
                **restricted,
            )
        ]
    for result in typed:
        assert result.returncode == 0, result.stderr
        assert "autodo 1.1.0-rc.1 (next)" in result.stdout
    if WINDOWS:  # the shim passes the exit code on, and survives `uninstall` deleting it
        wrong = _powershell(host, "autodo rollback; exit $LASTEXITCODE", **restricted, **on_path)
        assert wrong.returncode == 1  # nothing to roll back to (LCH-007.b)
        assert "no earlier version" in wrong.stdout + wrong.stderr
        gone = _powershell(host, "autodo uninstall; exit $LASTEXITCODE", **restricted, **on_path)
        assert gone.returncode == 0, gone.stderr
        assert "cannot be found" not in gone.stdout + gone.stderr
        assert not (host.bin_dir / "autodo.cmd").exists()


def _as_script_block(host: Host, *args: str) -> subprocess.CompletedProcess[str]:
    """Run the installer as ``irm … | iex`` does, then show that the session goes on."""
    source = str(PS_INSTALLER).replace("'", "''")
    block = f"[scriptblock]::Create([IO.File]::ReadAllText('{source}'))"
    return _powershell(
        host,
        "$ErrorActionPreference = 'SilentlyContinue'; "
        f"& ({block}) {' '.join(args)}; "
        "[Console]::Out.WriteLine('session goes on: ' + $LASTEXITCODE + ' ' + "
        "$ErrorActionPreference)",
    )


@pytest.mark.spec("LCH-021.a")
def test_script_block_leaves_the_session_running(ps_host: Host, tmp_path: Path) -> None:
    host = ps_host
    host.runtime("wslc").releases(("1.0.0", "stable"), ("1.1.0-rc.1", "next"))
    installed = _as_script_block(host, "--channel", "next")
    assert "session goes on: 0 SilentlyContinue" in installed.stdout, installed.stderr
    assert host.settings()["channel"] == "next"

    (tmp_path / "no-wslc").mkdir()
    bare = Host(tmp_path / "no-wslc", host.tools, "ps")
    bare.releases(("1.0.0", "stable"))
    failed = _as_script_block(bare)
    assert "WSL 3.0.5 or later" in failed.stderr
    assert "session goes on: 1 SilentlyContinue" in failed.stdout, failed.stderr


# ── LCH-018 Windows paths: the shim layout ──────────────────────────────────
@pytest.mark.spec("LCH-018.b")
def test_self_update_and_uninstall_keep_the_shim_layout(ps_host: Host) -> None:
    host = ps_host
    host.runtime("wslc").releases(("1.0.0", "stable"))
    assert host.install_script().returncode == 0
    (host.bin_dir / "autodo.ps1").write_bytes(host.launcher)  # left by an earlier installer
    (host.bin_dir / "autodo.cmd").unlink()
    host.publish(launcher=host.launcher + b"# a newer launcher\n")
    result = host.run("self-update")
    assert result.returncode == 0, result.stderr
    assert host.launcher_path.read_bytes() == (host.site / "autodo.ps1").read_bytes()
    assert _shim_target(host) == host.launcher_path
    assert _ps1_in_bin(host) == []
    result = host.run("uninstall")
    assert result.returncode == 0, result.stderr
    assert not (host.bin_dir / "autodo.cmd").exists()
    assert not host.launcher_path.parent.exists()


# ── LCH-019 running the installer again ─────────────────────────────────────
@pytest.mark.spec("LCH-019.b")
def test_install_ps1_again(ps_host: Host) -> None:
    host = ps_host
    host.runtime("wslc").releases(("1.0.0", "stable"), ("1.1.0-rc.1", "next"))
    assert host.install_script("--channel", "next").returncode == 0
    (host.bin_dir / "autodo.ps1").write_bytes(host.launcher)  # left by an earlier installer
    host.publish(launcher=host.launcher + b"# a newer launcher\n")
    host.forget_calls()
    result = host.install_script("--channel", "next")
    assert result.returncode == 0, result.stderr
    assert host.launcher_path.read_bytes() == (host.site / "autodo.ps1").read_bytes()
    assert _ps1_in_bin(host) == []
    assert "already installed" in result.stdout
    for hint in ("autodo upgrade", "autodo start", "autodo status"):
        assert hint in result.stdout
    assert not [c for c in host.raw_calls() if c[0] in ("pull", "run")]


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
        "--restart", "always", "--cap-drop", "ALL", "-p", "127.0.0.1:8443:8443",
        "-e", "AUTODO_RUNTIME=wslc", "-v", "autodo-state:/state", ref("1.0.0"),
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
