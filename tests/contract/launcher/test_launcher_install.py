"""install.sh and `autodo install` against a fake runtime (LCH-001, LCH-003, LCH-011, LCH-012)."""

from __future__ import annotations

import hashlib
import stat

import pytest

from tests.contract.launcher.conftest import IMAGE, Host, digest, mutating, ref

# Every test here that takes ``host`` also runs against the PowerShell twin on ``wslc``.
pytestmark = [pytest.mark.spec("LCH-016.a")]


def _mode(path: object) -> int:
    from pathlib import Path

    return stat.S_IMODE(Path(str(path)).stat().st_mode)


# ── LCH-001 installer ───────────────────────────────────────────────────────
@pytest.mark.spec("LCH-001.a")
def test_fresh_install_from_the_site(sh_host: Host) -> None:
    host = sh_host
    host.runtime("docker").releases(("1.0.0", "stable"), ("1.1.0-rc.1", "next"))
    result = host.install_script("--channel", "next")
    assert result.returncode == 0, result.stderr
    installed = host.launcher_path
    assert installed.read_bytes() == (host.site / "autodo").read_bytes()
    assert _mode(installed) == 0o755
    assert "not on your PATH" in result.stdout
    assert ["pull", ref("1.1.0-rc.1")] in host.calls()
    assert host.settings()["channel"] == "next"


@pytest.mark.spec("LCH-019.a")
def test_install_sh_again(sh_host: Host) -> None:
    host = sh_host
    host.runtime("docker").releases(("1.0.0", "stable"), ("1.1.0-rc.1", "next"))
    assert host.install_script("--channel", "next").returncode == 0
    host.publish(launcher=host.launcher + b"# a newer launcher\n")
    host.forget_calls()
    result = host.install_script("--channel", "next")
    assert result.returncode == 0, result.stderr
    assert host.launcher_path.read_bytes() == (host.site / "autodo").read_bytes()
    assert "already installed" in result.stdout
    for hint in ("autodo upgrade", "autodo start", "autodo status"):
        assert hint in result.stdout
    assert not [c for c in host.calls() if c[0] in ("pull", "run")]


@pytest.mark.spec("LCH-001.b")
def test_checksum_mismatch_installs_nothing(sh_host: Host) -> None:
    host = sh_host
    host.runtime("docker").releases(("1.0.0", "stable"))
    wrong = hashlib.sha256(b"something else").hexdigest()
    host.publish(sums=f"{wrong}  autodo\n")
    result = host.install_script()
    assert result.returncode != 0
    assert "did not match its checksum" in result.stderr
    assert not (host.launcher_path).exists()
    assert host.calls() == [["info"]]


@pytest.mark.spec("LCH-001.c")
def test_no_container_runtime(sh_host: Host) -> None:
    host = sh_host
    host.releases(("1.0.0", "stable"))
    result = host.install_script()
    assert result.returncode != 0
    assert "needs docker or podman" in result.stderr
    assert "https://autodo.now/#install" in result.stderr
    assert not (host.home / ".local" / "bin").exists()


@pytest.mark.spec("LCH-001.c")
def test_a_runtime_that_does_not_answer_counts_as_none(sh_host: Host) -> None:
    host = sh_host
    host.runtime("docker").releases(("1.0.0", "stable"))
    host.set(info_fails=["docker"])
    result = host.install_script()
    assert result.returncode != 0
    assert "needs docker or podman" in result.stderr
    assert not (host.home / ".local" / "bin").exists()


@pytest.mark.spec("LCH-001.d")
def test_macos_is_not_supported_yet(sh_host: Host) -> None:
    host = sh_host
    host.runtime("docker").releases(("1.0.0", "stable"))
    uname = host.bin / "uname"
    uname.write_text("#!/bin/sh\necho Darwin\n")
    uname.chmod(0o755)
    result = host.install_script()
    assert result.returncode != 0
    assert "macOS is not supported yet" in result.stderr
    assert not (host.home / ".local" / "bin").exists()
    assert host.calls() == []


# ── LCH-003 install ─────────────────────────────────────────────────────────
@pytest.mark.spec("LCH-003.a")
def test_default_install(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    result = host.run("install")
    assert result.returncode == 0, result.stderr
    calls = host.calls()
    assert ["pull", ref("1.0.0")] in calls
    assert ["volume", "create", "--label", "now.autodo.launcher=autodo", "autodo-state"] in calls
    run = next(c for c in calls if c[0] == "run")
    no_new_privileges = [] if host.ps else ["--security-opt", "no-new-privileges"]  # LCH-017
    assert run == [
        "run", "-d", "--name", "autodo", "--label", "now.autodo.launcher=autodo",
        "--restart", "unless-stopped", "--cap-drop", "ALL", *no_new_privileges,
        "-p", "127.0.0.1:8443:8443",
        "-v", "autodo-state:/state", ref("1.0.0"),
    ]  # fmt: skip
    assert "https://localhost:8443/" in result.stdout
    assert "setup token: fake-setup-token" in result.stdout
    settings = host.settings()
    assert settings["runtime"] == host.runtime_name
    assert settings["channel"] == "stable"
    assert settings["port"] == "8443"
    assert settings["lan"] == "0"
    assert settings["version"] == "1.0.0"
    assert settings["digest"] == digest("1.0.0")
    assert settings["image"] == IMAGE


@pytest.mark.spec("LCH-003.a")
def test_releases_json_written_by_the_site_build_is_read(host: Host) -> None:
    host.runtime("docker").releases(
        ("1.0.0", "stable"), ("1.0.1", "stable"), ("1.1.0-rc.2", "next")
    )
    assert host.run("install").returncode == 0
    assert host.settings()["version"] == "1.0.1"
    assert host.run("uninstall").returncode == 0
    assert host.run("install", "--channel", "next").returncode == 0
    assert host.settings()["version"] == "1.1.0-rc.2"


@pytest.mark.spec("LCH-003.a")
def test_no_release_on_the_channel_yet(host: Host) -> None:
    host.runtime("docker").releases(("1.1.0-rc.1", "next"))
    result = host.run("install")
    assert result.returncode != 0
    assert "no release on the stable channel" in result.stderr
    assert mutating(host.calls()) == []


@pytest.mark.spec("LCH-003.b")
def test_options_are_applied_and_kept(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"), ("1.1.0-rc.1", "next"))
    result = host.run("install", "--channel", "next", "--port", "9443", "--lan")
    assert result.returncode == 0, result.stderr
    run = next(c for c in host.calls() if c[0] == "run")
    assert run[run.index("-p") + 1] == "9443:8443"
    assert run.count("-v") == 1 and "autodo-state:/state" in run
    assert run[-1] == ref("1.1.0-rc.1")
    settings = host.settings()
    assert (settings["channel"], settings["port"], settings["lan"]) == ("next", "9443", "1")
    assert "backup" not in settings
    assert "https://localhost:9443/" in result.stdout


@pytest.mark.spec("LCH-003.b")
def test_backup_option_is_gone(host: Host) -> None:
    backup = host.tmp / "b"
    backup.mkdir()
    host.runtime("docker").releases(("1.0.0", "stable"))
    result = host.run("install", "--backup", str(backup), AUTODO_INSTANCE="autodo-test")
    assert result.returncode != 0
    assert "--backup is gone" in result.stderr and "Cloud storage" in result.stderr
    assert host.calls() == []


@pytest.mark.spec("LCH-003.b")
@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("--channel", "beta"), "stable or next"),
        (("--port", "80a"), "must be a number"),
        (("--port", "70000"), "between 1 and 65535"),
        (("--wat",), "unknown option"),
    ],
)
def test_bad_options_change_nothing(host: Host, args: tuple[str, ...], message: str) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    result = host.run("install", *args)
    assert result.returncode != 0
    assert message in result.stderr
    assert host.calls() == []


@pytest.mark.spec("LCH-003.c")
def test_not_healthy_in_time(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    host.set(unhealthy=[digest("1.0.0")])
    result = host.run("install", AUTODO_HEALTH_TIMEOUT="2")
    assert result.returncode != 0
    assert "did not become healthy within 2 seconds" in result.stderr
    assert "autodo logs" in result.stderr
    assert "autodo uninstall" in result.stderr
    assert "setup token" in result.stderr  # the last log lines
    assert host.run("uninstall").returncode == 0


@pytest.mark.spec("LCH-003.d")
def test_already_installed(installed: Host) -> None:
    result = installed.run("install")
    assert result.returncode != 0
    assert "already installed" in result.stderr
    for hint in ("autodo upgrade", "autodo start", "autodo status"):
        assert hint in result.stderr
    assert installed.calls() == []


# ── LCH-011 only what the launcher created ─────────────────────────────────
def _foreign_container(host: Host, name: str) -> None:
    host.set(containers={name: {"image": "busybox", "labels": {}, "status": "running"}})


@pytest.mark.spec("LCH-011.a")
def test_install_leaves_a_foreign_container_alone(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    _foreign_container(host, "autodo-test")
    result = host.run("install", AUTODO_INSTANCE="autodo-test")
    assert result.returncode != 0
    assert "container autodo-test was not created by the autodo launcher" in result.stderr
    assert "only manages what it created" in result.stderr
    assert mutating(host.calls()) == []


@pytest.mark.spec("LCH-011.a")
@pytest.mark.parametrize(
    "command", [("upgrade",), ("uninstall", "--purge"), ("stop",), ("rollback",)]
)
def test_other_commands_leave_a_foreign_container_alone(
    host: Host, command: tuple[str, ...]
) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    assert host.run("install", AUTODO_INSTANCE="autodo-test").returncode == 0
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    world = host.state()
    world["containers"]["autodo-test"]["labels"] = {}  # replaced by hand behind the launcher's back
    world["volumes"]["autodo-test-state-pre-1.0.0"] = {
        "labels": {"now.autodo.launcher": "autodo-test"},
        "content": [],
    }
    host.set(**world)
    settings = host.settings_path("autodo-test")
    settings.write_text(
        settings.read_text()
        .replace("previous_version=\n", "previous_version=1.0.0\n")
        .replace("previous_digest=\n", f"previous_digest={digest('1.0.0')}\n")
    )
    host.tty.write_text("autodo-test\n")
    host.forget_calls()
    result = host.run(*command, AUTODO_INSTANCE="autodo-test")
    assert result.returncode != 0
    assert "was not created by the autodo launcher" in result.stderr
    assert mutating(host.calls()) == []


@pytest.mark.spec("LCH-011.b")
def test_install_leaves_a_foreign_volume_alone(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    host.set(volumes={"autodo-test-state": {"labels": {}, "content": ["someone else's"]}})
    result = host.run("install", AUTODO_INSTANCE="autodo-test")
    assert result.returncode != 0
    assert "volume autodo-test-state was not created by the autodo launcher" in result.stderr
    assert mutating(host.calls()) == []
    assert host.volume("autodo-test-state") == ["someone else's"]


@pytest.mark.spec("LCH-011.a")
def test_reinstall_reuses_its_own_volume(installed: Host) -> None:
    before = installed.volume("autodo-state")
    assert installed.run("uninstall").returncode == 0
    assert installed.run("install").returncode == 0
    assert installed.volume("autodo-state")[: len(before)] == before


# ── LCH-012 choosing the runtime ───────────────────────────────────────────
@pytest.mark.spec("LCH-012.a")
@pytest.mark.parametrize(
    ("present", "env", "fails", "chosen"),
    [
        (("docker", "podman"), {"AUTODO_RUNTIME": "podman"}, [], "podman"),
        (("docker", "podman"), {}, [], "docker"),
        (("podman",), {}, [], "podman"),
        (("docker", "podman"), {}, ["docker"], "podman"),
    ],
)
def test_runtime_choice(
    sh_host: Host, present: tuple[str, ...], env: dict[str, str], fails: list[str], chosen: str
) -> None:
    host = sh_host
    host.runtime(*present).releases(("1.0.0", "stable"))
    host.set(info_fails=fails)
    result = host.run("install", **env)
    assert result.returncode == 0, result.stderr
    assert host.settings()["runtime"] == chosen
    pulls = [c for c in host.calls() if c[0] == "pull"]
    assert len(pulls) == 1
    host.forget_calls()
    assert host.run("stop").returncode == 0
    assert host.runtimes_called() == {chosen}


@pytest.mark.spec("LCH-012.a")
def test_podman_reboot_note(sh_host: Host) -> None:
    host = sh_host
    host.runtime("podman").releases(("1.0.0", "stable"))
    result = host.run("install")
    assert result.returncode == 0, result.stderr
    assert "podman-restart.service" in result.stdout
