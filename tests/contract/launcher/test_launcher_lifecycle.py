"""Running, upgrading, rolling back and removing autodo with a fake runtime (LCH-002, 004-010)."""

from __future__ import annotations

import hashlib
import stat
from pathlib import Path

import pytest

from tests.contract.launcher.conftest import WINDOWS, Host, digest, mutating, ref

# Every test here that takes ``host`` also runs against the PowerShell twin on ``wslc``.
pytestmark = [pytest.mark.spec("LCH-016.a")]

# ── LCH-004 everyday commands ───────────────────────────────────────────────


@pytest.mark.spec("LCH-004.a")
def test_status(installed: Host) -> None:
    (installed.site / "releases.json").unlink()  # status needs no network
    result = installed.run("status")
    assert result.returncode == 0, result.stderr
    out = result.stdout
    for part in (
        "1.0.0",
        "stable",
        digest("1.0.0")[7:19],
        "running",
        "healthy",
        "https://localhost:8443/",
    ):
        assert part in out
    assert digest("1.0.0")[7:20] not in out


@pytest.mark.spec("LCH-004.a")
def test_status_of_a_stopped_instance(installed: Host) -> None:
    assert installed.run("stop").returncode == 0
    result = installed.run("status")
    assert "exited" in result.stdout
    assert "healthy" not in result.stdout


@pytest.mark.spec("LCH-004.b")
def test_start_stop_and_logs(installed: Host) -> None:
    assert installed.run("stop").returncode == 0
    assert installed.run("start").returncode == 0
    logs = installed.run("logs", "-f")
    assert logs.returncode == 0
    assert "setup token" in logs.stdout
    calls = installed.calls()
    assert ["stop", "autodo"] in calls
    assert ["start", "autodo"] in calls
    assert ["logs", "-f", "autodo"] in calls


@pytest.mark.spec("LCH-004.b")
@pytest.mark.parametrize(
    ("env", "opener"),
    [
        ({}, "xdg-open"),
        ({"WSL_DISTRO_NAME": "Ubuntu"}, "wslview"),
        ({"WSL_DISTRO_NAME": "Ubuntu"}, "explorer.exe"),
    ],
)
def test_open(installed: Host, env: dict[str, str], opener: str) -> None:
    if installed.ps and (opener != "xdg-open" or WINDOWS):
        pytest.skip("WSL2 openers are the POSIX launcher's; on Windows the twin opens the browser")
    opened = installed.tmp / "opened"
    script = installed.bin / opener
    script.write_text(f'#!/bin/sh\necho "$@" > "{opened}"\n')
    script.chmod(0o755)
    result = installed.run("open", **env)
    assert result.returncode == 0, result.stderr
    assert "https://localhost:8443/" in result.stdout
    assert opened.read_text().strip() == "https://localhost:8443/"


@pytest.mark.spec("LCH-004.c")
@pytest.mark.spec("LCH-020.c")
@pytest.mark.parametrize(
    "command",
    ["status", "start", "stop", "logs", "token", "open", "upgrade", "rollback", "uninstall"],
)
def test_not_installed(host: Host, command: str) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    result = host.run(command)
    assert result.returncode != 0
    assert "not installed" in result.stderr
    assert "autodo install" in result.stderr
    assert host.calls() == []


# ── LCH-020 printing the setup token ────────────────────────────────────────
@pytest.mark.spec("LCH-020.a")
def test_token_prints_the_newest_setup_token(installed: Host) -> None:
    installed.set(token=["OLD-TOKEN", "NEW-TOKEN"])
    result = installed.run("token")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["NEW-TOKEN"]
    assert ["logs", "autodo"] in installed.calls()


@pytest.mark.spec("LCH-020.b")
def test_token_without_a_setup_token_in_the_log(installed: Host) -> None:
    installed.set(token=None)
    result = installed.run("token")
    assert result.returncode != 0
    assert result.stdout == ""
    assert "no setup token" in result.stderr
    assert "set up already" in result.stderr


# ── LCH-005 checking for an upgrade ─────────────────────────────────────────
@pytest.mark.spec("LCH-005.a")
def test_newer_version_available(installed: Host) -> None:
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    result = installed.run("upgrade", "--check")
    assert result.returncode == 0, result.stderr
    assert "1.0.0" in result.stdout
    assert "1.1.0" in result.stdout
    assert "https://autodo.now/changelog/#v1.1.0" in result.stdout
    assert mutating(installed.calls()) == []
    assert installed.settings()["version"] == "1.0.0"


@pytest.mark.spec("LCH-005.b")
@pytest.mark.parametrize("args", [("--check",), ()])
def test_up_to_date(installed: Host, args: tuple[str, ...]) -> None:
    result = installed.run("upgrade", *args)
    assert result.returncode == 0, result.stderr
    assert "up to date" in result.stdout
    assert mutating(installed.calls()) == []


@pytest.mark.spec("LCH-005.c")
def test_never_downgrade(host: Host) -> None:
    host.runtime("docker").releases(("1.1.0-rc.2", "next"))
    assert host.run("install", "--channel", "next").returncode == 0
    host.releases(("1.1.0-rc.1", "next"))
    host.forget_calls()
    result = host.run("upgrade")
    assert result.returncode == 0
    assert "newer than the newest on next" in result.stdout
    assert mutating(host.calls()) == []


@pytest.mark.spec("LCH-005.c")
@pytest.mark.parametrize(
    ("installed_version", "newest", "upgrades"),
    [
        ("1.0.0-rc.3", "1.0.0", True),
        ("1.0.0", "1.0.1-rc.1", True),
        ("1.0.0-rc.9", "1.0.0-rc.10", True),
        ("1.9.0", "1.10.0", True),
        ("1.0.0", "1.0.0-rc.9", False),
        ("2.0.0", "1.99.99", False),
    ],
)
def test_semver_order(host: Host, installed_version: str, newest: str, upgrades: bool) -> None:
    def channel(v: str) -> str:
        return "next" if "-rc." in v else "stable"

    host.runtime("docker").releases((installed_version, channel(installed_version)))
    assert host.run("install", "--channel", "next").returncode == 0
    host.releases((newest, channel(newest)))
    result = host.run("upgrade", "--check")
    assert ("is available" in result.stdout) is upgrades, result.stdout


# ── LCH-006 upgrade with an automatic rollback ──────────────────────────────
def _two_old_copies(host: Host) -> None:
    world = host.state()
    for v in ("0.9.0", "0.10.0"):
        world["volumes"][f"autodo-state-pre-{v}"] = {
            "labels": {"now.autodo.launcher": "autodo"},
            "content": [v],
        }
    world["volumes"]["autodo-state-pre-0.1.0-other"] = {
        "labels": {"now.autodo.launcher": "other"},
        "content": [],
    }
    host.set(**world)


@pytest.mark.spec("LCH-006.a")
def test_successful_upgrade(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    assert host.run("install", "--port", "9443").returncode == 0
    path = host.settings_path()  # a settings file from a version that still had --backup
    path.write_text(path.read_text() + f"backup={host.tmp / 'b'}\n")
    _two_old_copies(host)
    before = host.volume("autodo-state")
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    host.forget_calls()

    result = host.run("upgrade")
    assert result.returncode == 0, result.stderr
    calls = mutating(host.calls())
    pull = calls.index(["pull", ref("1.1.0")])
    stop = calls.index(["stop", "autodo"])
    create = calls.index(
        ["volume", "create", "--label", "now.autodo.launcher=autodo", "autodo-state-pre-1.0.0"]
    )
    copy = next(
        i for i, c in enumerate(calls) if c[0] == "run" and "autodo-state-pre-1.0.0:/to" in c
    )
    rm = calls.index(["rm", "-f", "autodo"])
    run = next(i for i, c in enumerate(calls) if c[0] == "run" and c[-1] == ref("1.1.0"))
    assert pull < stop < create < copy < rm < run
    new = calls[run]
    assert new[new.index("-p") + 1] == "127.0.0.1:9443:8443"
    assert not any(":/backup" in arg for arg in new)

    assert host.volume("autodo-state-pre-1.0.0") == before
    volumes = host.state()["volumes"]
    assert "autodo-state-pre-0.9.0" not in volumes  # the oldest copy goes
    assert "autodo-state-pre-0.10.0" in volumes
    assert "autodo-state-pre-0.1.0-other" in volumes  # not this instance's
    settings = host.settings()
    assert (settings["version"], settings["digest"]) == ("1.1.0", digest("1.1.0"))
    assert (settings["previous_version"], settings["previous_digest"]) == ("1.0.0", digest("1.0.0"))
    assert "autodo rollback" in result.stdout
    assert "backup" not in settings


@pytest.mark.spec("LCH-006.a")
def test_the_copy_runs_without_network_on_the_old_image(installed: Host) -> None:
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    assert installed.run("upgrade").returncode == 0
    copy = next(c for c in installed.calls() if c[0] == "run" and "--rm" in c)
    assert copy[copy.index("--network") + 1] == "none"
    assert copy[copy.index("--entrypoint") + 1] == "sh"
    assert "autodo-state:/from:ro" in copy
    assert ref("1.0.0") in copy


@pytest.mark.spec("LCH-006.b")
def test_failed_upgrade_rolls_back_on_its_own(installed: Host) -> None:
    before = installed.volume("autodo-state")
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    installed.set(unhealthy=[digest("1.1.0")])
    result = installed.run("upgrade", AUTODO_HEALTH_TIMEOUT="1")
    assert result.returncode != 0
    assert "autodo 1.1.0 did not start" in result.stderr
    assert "autodo 1.0.0 is running again" in result.stderr
    calls = mutating(installed.calls())
    restore = next(
        i for i, c in enumerate(calls) if c[0] == "run" and "autodo-state-pre-1.0.0:/from:ro" in c
    )
    old = max(i for i, c in enumerate(calls) if c[0] == "run" and c[-1] == ref("1.0.0"))
    removed_new = max(i for i, c in enumerate(calls) if c == ["rm", "-f", "autodo"])
    assert removed_new < restore < old
    assert installed.volume("autodo-state") == [*before, ref("1.0.0")]
    assert ref("1.1.0") not in installed.volume("autodo-state")
    assert installed.state()["containers"]["autodo"]["image"] == ref("1.0.0")
    settings = installed.settings()
    assert settings["version"] == "1.0.0"
    assert settings["previous_version"] == ""


@pytest.mark.spec("LCH-006.c")
def test_pull_fails(installed: Host) -> None:
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    installed.set(pull_fails=[digest("1.1.0")])
    result = installed.run("upgrade")
    assert result.returncode != 0
    assert "nothing was changed" in result.stderr
    assert mutating(installed.calls()) == [["pull", ref("1.1.0")]]


# ── LCH-007 rollback ────────────────────────────────────────────────────────
@pytest.mark.spec("LCH-007.a")
def test_back_to_the_previous_version(installed: Host) -> None:
    before = installed.volume("autodo-state")
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    assert installed.run("upgrade").returncode == 0
    installed.forget_calls()
    result = installed.run("rollback")
    assert result.returncode == 0, result.stderr
    assert installed.volume("autodo-state") == [*before, ref("1.0.0")]
    assert installed.state()["containers"]["autodo"]["image"] == ref("1.0.0")
    settings = installed.settings()
    assert (settings["version"], settings["previous_version"]) == ("1.0.0", "1.1.0")
    assert any(c[0] == "run" and "autodo-state-pre-1.0.0:/from:ro" in c for c in installed.calls())


@pytest.mark.spec("LCH-007.b")
def test_nothing_to_roll_back_to(installed: Host) -> None:
    result = installed.run("rollback")
    assert result.returncode != 0
    assert "no earlier version to return to" in result.stderr
    assert mutating(installed.calls()) == []


# ── LCH-008 uninstall ───────────────────────────────────────────────────────
def _launcher_installed(host: Host) -> None:
    target = host.launcher_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(host.launcher)


@pytest.mark.spec("LCH-008.a")
def test_uninstall_keeps_the_data(installed: Host) -> None:
    _launcher_installed(installed)
    result = installed.run("uninstall")
    assert result.returncode == 0, result.stderr
    world = installed.state()
    assert "autodo" not in world["containers"]
    assert ref("1.0.0") not in world["images"]
    assert "autodo-state" in world["volumes"]
    assert not any(c[:2] == ["volume", "rm"] for c in installed.calls())
    assert not (installed.settings_path("autodo")).exists()
    assert not (installed.launcher_path).exists()
    assert "autodo-state" in result.stdout


@pytest.mark.spec("LCH-008.a")
def test_the_launcher_stays_while_another_instance_uses_it(installed: Host) -> None:
    _launcher_installed(installed)
    (installed.settings_path("autodo-second")).write_text("runtime=docker\n")
    assert installed.run("uninstall").returncode == 0
    assert (installed.launcher_path).exists()


@pytest.mark.spec("LCH-008.b")
def test_purge_after_typing_the_name(installed: Host) -> None:
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    assert installed.run("upgrade").returncode == 0
    installed.tty.write_text("autodo\n")
    result = installed.run("uninstall", "--purge")
    assert result.returncode == 0, result.stderr
    out = result.stdout
    assert out.index("Only the cloud copy and your recovery key restore the data") < out.index(
        "deleted"
    )
    volumes = installed.state()["volumes"]
    assert "autodo-state" not in volumes
    assert not [v for v in volumes if v.startswith("autodo-state-pre-")]
    images = installed.state()["images"]
    assert ref("1.0.0") not in images
    assert ref("1.1.0") not in images


@pytest.mark.spec("LCH-008.c")
@pytest.mark.parametrize("answer", ["autod\n", "yes\n", "", None])
def test_purge_refused(installed: Host, answer: str | None) -> None:
    if answer is not None:
        installed.tty.write_text(answer)
    result = installed.run("uninstall", "--purge")
    assert result.returncode != 0
    assert "nothing was removed" in result.stderr
    assert mutating(installed.calls()) == []
    assert (installed.settings_path("autodo")).exists()


# ── LCH-009 self-update ─────────────────────────────────────────────────────
@pytest.mark.spec("LCH-009.a")
def test_new_launcher(installed: Host) -> None:
    _launcher_installed(installed)
    installed.publish(launcher=installed.launcher + b"# a newer launcher\n")
    result = installed.run("self-update")
    assert result.returncode == 0, result.stderr
    target = installed.launcher_path
    assert target.read_bytes() == (installed.site / installed.launcher_name).read_bytes()
    if not installed.ps:
        assert stat.S_IMODE(target.stat().st_mode) == 0o755
    assert installed.calls() == []


@pytest.mark.spec("LCH-009.b")
@pytest.mark.parametrize("sums", ["wrong", "missing"])
def test_self_update_checksum_mismatch(installed: Host, sums: str) -> None:
    _launcher_installed(installed)
    current = (installed.launcher_path).read_bytes()
    text = (
        f"{hashlib.sha256(b'other').hexdigest()}  {installed.launcher_name}\n"
        if sums == "wrong"
        else ""
    )
    installed.publish(launcher=current + b"# tampered\n", sums=text)
    result = installed.run("self-update")
    assert result.returncode != 0
    assert "does not match its checksum" in result.stderr
    assert (installed.launcher_path).read_bytes() == current


# ── LCH-010 settings file ───────────────────────────────────────────────────
@pytest.mark.spec("LCH-010.a")
def test_settings_are_parsed_never_run(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    assert host.run("install", AUTODO_INSTANCE="autodo-test").returncode == 0
    pwned = host.tmp / "pwned"
    path = host.settings_path("autodo-test")
    path.write_text(
        path.read_text() + f"backup=$(touch {pwned})\n" + "x=1\n`touch " + str(pwned) + "`\n"
    )
    host.forget_calls()
    result = host.run("status", AUTODO_INSTANCE="autodo-test")
    assert result.returncode == 0, result.stderr
    assert not pwned.exists()
    targets = {c[-1] for c in host.calls() if c[0] == "inspect"} | {
        c[1] for c in host.calls() if c[0] == "exec"
    }
    assert targets == {"autodo-test"}


@pytest.mark.spec("LCH-010.a")
def test_settings_hold_no_secret(installed: Host) -> None:
    text = (installed.settings_path("autodo")).read_text()
    assert "fake-setup-token" not in text
    keys = {line.split("=", 1)[0] for line in text.splitlines() if not line.startswith("#")}
    assert keys == {
        "runtime", "channel", "port", "lan", "papers", "image",
        "version", "digest", "previous_version", "previous_digest",
    }  # fmt: skip


@pytest.mark.spec("LCH-010.a")
@pytest.mark.parametrize("name", ["Autodo", "-x", "a b", "a/b", ""])
def test_bad_instance_names(host: Host, name: str) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    result = host.run("status", AUTODO_INSTANCE=name)
    if name == "":
        assert result.returncode != 0  # empty means the default, which isn't installed
    else:
        assert "AUTODO_INSTANCE must be" in result.stderr
    assert host.calls() == []


# ── LCH-002 the launcher only drives the runtime ───────────────────────────
SUBCOMMANDS = {"info", "pull", "run", "start", "stop", "rm", "logs", "inspect", "exec"}
TWO_WORD = {("image", "inspect"), ("image", "rm"), ("volume", "create"), ("volume", "inspect"),
            ("volume", "ls"), ("volume", "rm")}  # fmt: skip


FORBIDDEN = (
    "--privileged",
    "--network host",
    "--network=host",
    "--net=host",
    "--pid",
    "--cap-add",
    "--device",
    "docker.sock",
    "podman.sock",
)


NO_NEW_PRIVILEGES = ["--security-opt", "no-new-privileges"]


def _check_call(call: list[str], instance: str, allowed_paths: set[str]) -> list[str]:
    problems: list[str] = []
    if call[0] not in SUBCOMMANDS and tuple(call[:2]) not in TWO_WORD:
        problems.append(f"undeclared subcommand: {call}")
    if call[0] == "exec" and call != ["exec", instance, "autodo", "healthcheck"]:
        problems.append(f"undeclared exec: {call}")
    joined = " ".join(call)
    for bad in FORBIDDEN:
        if bad in joined:
            problems.append(f"forbidden {bad}: {call}")
    for i, arg in enumerate(call):
        if arg.startswith("--security-opt") and call[i : i + 2] != NO_NEW_PRIVILEGES:
            problems.append(f"undeclared security option: {call}")
        if arg in ("-v", "--volume", "--mount"):
            source = call[i + 1].split(":")[0]
            if source.startswith((".", "/", "~")) and source not in allowed_paths:
                problems.append(f"undeclared host path {source}: {call}")
    return problems


@pytest.mark.spec("LCH-002.a")
def test_only_declared_runtime_calls(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    _launcher_installed(host)
    steps: list[tuple[tuple[str, ...], dict[str, str]]] = [
        (("install",), {}),
        (("status",), {}),
        (("logs",), {}),
        (("stop",), {}),
        (("start",), {}),
        (("open",), {}),
    ]
    for args, env in steps:
        assert host.run(*args, **env).returncode == 0, args
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    assert host.run("upgrade").returncode == 0
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"), ("1.2.0", "stable"))
    host.set(unhealthy=[digest("1.2.0")])
    assert host.run("upgrade").returncode != 0
    assert host.run("rollback").returncode == 0
    assert host.run("self-update").returncode == 0
    host.tty.write_text("autodo\n")
    assert host.run("uninstall", "--purge").returncode == 0

    calls = host.calls()
    assert len(calls) > 30
    problems = [p for c in calls for p in _check_call(c, "autodo", set())]
    assert problems == []
    assert host.state()["volumes"] == {}
    assert host.state()["containers"] == {}


@pytest.mark.spec("LCH-002.a")
@pytest.mark.parametrize(
    "call",
    [
        ["run", "--privileged", "x"],
        ["run", "--network", "host", "x"],
        ["run", "-v", "/var/run/docker.sock:/s", "x"],
        ["run", "-v", "/home/user:/h", "x"],
        ["run", "--cap-add", "SYS_ADMIN", "x"],
        ["run", "--security-opt", "seccomp=unconfined", "x"],
        ["exec", "autodo", "sh"],
        ["system", "prune"],
        ["volume", "prune"],
    ],
)
def test_the_contract_check_catches_violations(call: list[str]) -> None:
    assert _check_call(call, "autodo", set())


# ── LCH-024 the container gets no privileges it does not need ───────────────────
@pytest.mark.spec("LCH-024.a")
@pytest.mark.parametrize("runtime", ["docker", "podman"])
def test_every_container_runs_without_privileges(host: Host, runtime: str) -> None:
    host.runtime(runtime).releases(("1.0.0", "stable"))
    assert host.run("install").returncode == 0
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    assert host.run("upgrade").returncode == 0
    assert host.run("rollback").returncode == 0
    assert host.run("lan", "on").returncode == 0
    runs = _runs(host)
    assert len(runs) == 4
    for run in runs:
        assert run[run.index("--cap-drop") + 1] == "ALL"
        # wslc has no such option (LCH-017)
        assert (NO_NEW_PRIVILEGES[0] in run) is not host.ps


@pytest.mark.spec("LCH-024.b")
@pytest.mark.skipif(WINDOWS, reason="snaps exist on Linux only")
def test_docker_from_a_snap_starts(sh_host: Host) -> None:
    host = sh_host
    host.bin = host.tmp / "snap" / "bin"
    host.bin.mkdir(parents=True)
    host.runtime("docker").releases(("1.0.0", "stable"))
    result = host.run("install")
    assert result.returncode == 0, result.stderr
    (run,) = _runs(host)
    assert run[run.index("--cap-drop") + 1] == "ALL"
    assert "--security-opt" not in run


# ── LCH-022 a papers folder on this computer ────────────────────────────────────
def _papers(host: Host) -> Path:
    folder = host.tmp / "example-papers"
    folder.mkdir(exist_ok=True)
    return folder.resolve()


def _runs(host: Host) -> list[list[str]]:
    return [c for c in host.calls() if c[0] == "run" and "--rm" not in c]


@pytest.mark.spec("LCH-002.b")
def test_the_papers_folder_is_the_only_host_path(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    _launcher_installed(host)
    folder = str(_papers(host))
    assert host.run("install", "--papers", folder).returncode == 0
    for args in (("status",), ("logs",), ("stop",), ("start",), ("open",)):
        assert host.run(*args).returncode == 0, args
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    assert host.run("upgrade").returncode == 0
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"), ("1.2.0", "stable"))
    host.set(unhealthy=[digest("1.2.0")])
    assert host.run("upgrade").returncode != 0
    assert host.run("rollback").returncode == 0
    problems = [p for c in host.calls() for p in _check_call(c, "autodo", {folder})]
    assert problems == []
    runs = _runs(host)
    assert len(runs) >= 3
    for run in runs:  # install, upgrade, the failed upgrade's way back, rollback: all keep it
        assert f"{folder}:/papers" in run, run
    assert host.settings()["papers"] == folder


@pytest.mark.spec("LCH-022.a")
def test_adding_a_papers_folder_later(installed: Host) -> None:
    host = installed
    folder = str(_papers(host))
    before = host.state()["volumes"]
    result = host.run("papers", folder)
    assert result.returncode == 0, result.stderr
    (run,) = _runs(host)
    assert run[-1] == ref("1.0.0")
    assert f"{folder}:/papers" in run and "autodo-state:/state" in run
    assert "127.0.0.1:8443:8443" in run
    assert host.settings()["papers"] == folder
    after = host.state()["volumes"]
    assert {n: v["labels"] for n, v in after.items()} == {n: v["labels"] for n, v in before.items()}
    assert not [c for c in host.calls() if c[0] == "volume" and c[1] in ("create", "rm")]
    host.forget_calls()
    assert host.run("papers", "--none").returncode == 0
    (run,) = _runs(host)
    assert not [a for a in run if a.endswith(":/papers")]
    assert host.settings()["papers"] == ""


@pytest.mark.spec("LCH-022.b")
def test_a_papers_folder_that_does_not_exist(installed: Host) -> None:
    host = installed
    result = host.run("papers", str(host.tmp / "does-not-exist"))
    assert result.returncode != 0
    assert "does not exist" in result.stderr
    assert host.calls() == []


# ── LCH-023 LAN access after the install ────────────────────────────────────────
@pytest.mark.spec("LCH-023.a")
def test_turning_lan_access_on_and_off(installed: Host) -> None:
    host = installed
    before = host.state()["volumes"]
    result = host.run("lan", "on")
    assert result.returncode == 0, result.stderr
    assert "Open on the home network" in result.stdout
    (run,) = _runs(host)
    assert run[-1] == ref("1.0.0")
    assert "8443:8443" in run and "127.0.0.1:8443:8443" not in run
    assert "autodo-state:/state" in run
    assert host.settings()["lan"] == "1"
    assert "lan      on" in host.run("status").stdout
    host.forget_calls()
    result = host.run("lan", "off")
    assert result.returncode == 0, result.stderr
    (run,) = _runs(host)
    assert run[-1] == ref("1.0.0")
    assert "127.0.0.1:8443:8443" in run
    assert host.settings()["lan"] == "0"
    assert "lan      off" in host.run("status").stdout
    after = host.state()["volumes"]
    assert {n: v["labels"] for n, v in after.items()} == {n: v["labels"] for n, v in before.items()}
    assert not [c for c in host.calls() if c[0] == "volume" and c[1] in ("create", "rm")]


@pytest.mark.spec("LCH-023.b")
def test_lan_access_already_in_that_state(installed: Host) -> None:
    result = installed.run("lan", "off")
    assert result.returncode == 0, result.stderr
    assert "already off" in result.stdout
    assert not [c for c in installed.calls() if c[0] in ("rm", "run", "stop")]
    assert installed.settings()["lan"] == "0"


@pytest.mark.spec("LCH-023.c")
@pytest.mark.parametrize("args", [(), ("maybe",), ("on", "off")])
def test_lan_with_a_wrong_argument(installed: Host, args: tuple[str, ...]) -> None:
    result = installed.run("lan", *args)
    assert result.returncode != 0
    assert "autodo lan on" in result.stderr and "autodo lan off" in result.stderr
    assert installed.calls() == []
