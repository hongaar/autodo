"""A fake container runtime for ``scripts/upgrade-test`` (spec REL-006), driven as
``AUTODO_CONTAINER_RUNTIME``.

Each "container" is a real ``autodo run`` process; each "volume" is a folder under
``FAKE_RUNTIME_ROOT``. ``FAKE_RUNTIME_VERSIONS`` (``old=1.0.0,new=1.1.0``) gives each image the
version it reports. Every invocation is appended to ``ledger.jsonl`` so tests can see which names
the script touched. Only the subcommands and flags the script uses are understood.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(REPO / "backend")]

from autodo.adapters.container.layout import (  # noqa: E402
    CONTAINER_ENV,
    MOUNT_ROOT_ENV,
    MOUNTINFO_ENV,
    ROUTES_ENV,
)
from autodo.config import DATA_DIR_ENV  # noqa: E402
from tests.fixtures.container import ROUTES, mountinfo_line  # noqa: E402

ROOT = Path(os.environ["FAKE_RUNTIME_ROOT"])
VERSIONS = dict(
    item.split("=", 1) for item in os.environ.get("FAKE_RUNTIME_VERSIONS", "").split(",") if item
)
ENTRY = (
    "import autodo; autodo.__version__ = {version!r}; "
    "from autodo.cli import main; raise SystemExit(main())"
)


def _volume(name: str) -> Path:
    return ROOT / "volumes" / name


def _box(name: str) -> Path:
    return ROOT / "containers" / name


def _pid(name: str) -> int | None:
    path = _box(name) / "pid"
    return int(path.read_text()) if path.exists() else None


def _running(name: str) -> bool:
    pid = _pid(name)
    if pid is None or (_box(name) / "exit").exists():
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def _healthy(name: str) -> bool:
    """Running, and answering a TLS handshake against its own CA, so a listener that another
    process put on the same port never counts as this container."""
    if not _running(name):
        return False
    port = int((_box(name) / "port").read_text())
    ca = Path((_box(name) / "state").read_text()) / "tls" / "ca.pem"
    if not ca.exists():
        return False
    context = ssl.create_default_context(cafile=str(ca))
    try:
        with (
            socket.create_connection(("127.0.0.1", port), timeout=1) as sock,
            context.wrap_socket(sock, server_hostname="localhost"),
        ):
            return True
    except OSError:
        return False


def _stop(name: str) -> None:
    pid = _pid(name)
    if pid is None or not _running(name):
        return
    os.killpg(pid, signal.SIGTERM)
    deadline = time.monotonic() + 15
    while _running(name) and time.monotonic() < deadline:
        time.sleep(0.1)
    if _running(name):
        os.killpg(pid, signal.SIGKILL)


def run(args: list[str]) -> int:
    name, port, image, mounts, once = "", "", "", {}, False
    while args:
        flag = args.pop(0)
        if flag == "--name":
            name = args.pop(0)
        elif flag == "-p":
            port = args.pop(0).rsplit(":", 2)[1]
        elif flag == "-v":
            volume, target = args.pop(0).split(":", 1)
            mounts[target] = _volume(volume)
        elif flag in ("--user", "--entrypoint"):
            args.pop(0)
        elif flag == "--rm":
            once = True
        elif flag == "-d":
            continue
        else:
            image = flag
            break  # the rest is the command
    if once:
        # The one-off `chown` of a volume: the fake's volumes are folders this user already owns.
        return 0 if image in VERSIONS and all(m.is_dir() for m in mounts.values()) else 1
    box = _box(name)
    shutil.rmtree(box, ignore_errors=True)
    (box / "mnt").mkdir(parents=True)
    state = mounts["/state"]
    points = [state]
    if "/backup" in mounts:
        (box / "mnt" / "backup").symlink_to(mounts["/backup"])
        points.append(box / "mnt" / "backup")
    (box / "mountinfo").write_text(
        "".join(mountinfo_line(i, p) for i, p in enumerate([Path("/"), *points])), encoding="utf-8"
    )
    (box / "route").write_text(ROUTES, encoding="ascii")
    (box / "port").write_text(port)
    (box / "state").write_text(str(state))
    env = {
        **os.environ,
        DATA_DIR_ENV: str(state),
        MOUNTINFO_ENV: str(box / "mountinfo"),
        ROUTES_ENV: str(box / "route"),
        MOUNT_ROOT_ENV: str(box / "mnt"),
        CONTAINER_ENV: "1",
        "PYTHONPATH": str(REPO / "backend"),
    }
    command = [sys.executable, "-c", ENTRY.format(version=VERSIONS[image]), "run", "--port", port]
    shell = f'{" ".join(map(_quote, command))} > "$1/log" 2>&1; echo $? > "$1/exit"'
    proc = subprocess.Popen(
        ["sh", "-c", shell, "sh", str(box)], env=env, start_new_session=True, cwd=REPO
    )
    (box / "pid").write_text(str(proc.pid))
    return 0


def _quote(part: str) -> str:
    return "'" + part.replace("'", "'\\''") + "'"


def inspect(args: list[str]) -> int:
    fmt, name = args[1], args[2]
    if not _box(name).exists():
        return 1
    if "Running" in fmt:
        print("true" if _running(name) else "false")
    elif "Health" in fmt:
        print("healthy" if _healthy(name) else "starting")
    elif "ExitCode" in fmt:
        exit_file = _box(name) / "exit"
        print(exit_file.read_text().strip() if exit_file.exists() else "0")
    return 0


def main(argv: list[str]) -> int:
    with (ROOT / "ledger.jsonl").open("a", encoding="utf-8") as ledger:
        ledger.write(json.dumps(argv) + "\n")
    command, *args = argv
    if command == "run":
        return run(args)
    if command == "inspect":
        return inspect(args)
    if command == "logs":
        log = _box(args[0]) / "log"
        if not log.exists():
            return 1
        sys.stdout.write(log.read_text(encoding="utf-8", errors="replace"))
        return 0
    if command == "cp":
        source, dest = args
        name, path = source.split(":", 1)
        state = _box(name) / "state"
        if not state.exists():
            return 1
        shutil.copyfile(Path(state.read_text()) / Path(path).relative_to("/state"), dest)
        return 0
    if command == "stop":
        _stop(args[-1])
        return 0
    if command == "rm":
        name = args[-1]
        if not _box(name).exists():
            return 1
        _stop(name)
        shutil.rmtree(_box(name))
        return 0
    if command == "volume" and args[0] == "create":
        _volume(args[1]).mkdir(parents=True, mode=0o700)
        return 0
    if command == "volume" and args[0] == "rm":
        if not _volume(args[1]).exists():
            return 1
        shutil.rmtree(_volume(args[1]))
        return 0
    print(f"fake runtime: unsupported: {argv}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
