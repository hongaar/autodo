"""A stand-in for the official Proton Drive CLI, as autodo calls it (synthetic, no network).

It behaves like the CLI's source shows (cli/v0.9.0): the session is ``auth-session.json`` in
``PROTON_DRIVE_CACHE_DIR`` with ``PROTON_DRIVE_CREDENTIALS_STORE=unsafe_file``, ``--json`` output,
``auth login`` printing ``{"signInUrl": ...}``, ``filesystem list|create-folder|upload|download|
trash|delete|move|rename``, and ``delete`` only working on ``/trash/...``. Each call refreshes the
session file. Like the pinned CLI (0.8.0), ``move <source>... <folder>`` takes no options and
keeps the name; ``rename <path> <name>`` renames in place.

The drive lives in ``<state>/drive``; ``<state>/calls.jsonl`` records argv and environment;
``<state>/connect`` (optional) lists ``host`` lines to reach through ``HTTPS_PROXY``;
``<state>/uids`` (optional) makes ``filesystem list`` give each node a ``uid`` that stays across a
move or rename, as the SDK's nodes have; ``<state>/crash`` (optional) makes every call but
``auth login`` print its text to stderr and fail, as the real CLI does with a JavaScript
stack trace; ``<state>/no-avx`` (optional) makes every call quit at once, as the Bun build does on
a processor without AVX: killed by ``SIGILL`` without a word when the file is empty, or printing
its text.
Run it as ``python fake_proton_cli.py --state <dir> <args>``, usually through
:func:`install`, which writes an executable wrapper.
"""

from __future__ import annotations

import json
import os
import signal
import socket
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

SESSION = "auth-session.json"


def install(bin_dir: Path, state: Path) -> Path:
    """Write an executable ``proton-drive`` into ``bin_dir`` that runs this fake on ``state``."""
    state.mkdir(parents=True, exist_ok=True)
    (state / "drive" / "my-files").mkdir(parents=True, exist_ok=True)
    (state / "trash").mkdir(exist_ok=True)
    bin_dir.mkdir(parents=True, exist_ok=True)
    exe = bin_dir / "proton-drive"
    exe.write_text(
        f'#!/bin/sh\nexec {sys.executable} {Path(__file__).resolve()} --state {state} "$@"\n'
    )
    exe.chmod(0o755)
    return exe


def _fail(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr)
    sys.exit(code)


def _connect_through_proxy(state: Path) -> None:
    hosts = state / "connect"
    if not hosts.is_file():
        return
    proxy = urlsplit(os.environ.get("HTTPS_PROXY", ""))
    results: dict[str, str] = {}
    for host in hosts.read_text().split():
        try:
            with socket.create_connection((proxy.hostname, proxy.port), timeout=5) as sock:
                sock.sendall(f"CONNECT {host}:443 HTTP/1.1\r\nHost: {host}:443\r\n\r\n".encode())
                results[host] = sock.recv(200).split(b"\r\n", 1)[0].decode()
        except OSError as exc:
            results[host] = f"error {exc}"
    (state / "connected.json").write_text(json.dumps(results))


def main() -> None:
    args = sys.argv[1:]
    assert args[0] == "--state"
    state = Path(args[1])
    args = [a for a in args[2:] if a != "--json"]
    cache = Path(os.environ["PROTON_DRIVE_CACHE_DIR"])
    with (state / "calls.jsonl").open("a") as log:
        log.write(json.dumps({"argv": args, "env": dict(os.environ), "cache": str(cache)}) + "\n")
    no_avx = state / "no-avx"
    if no_avx.exists():
        if said := no_avx.read_text():
            _fail(said)
        os.kill(os.getpid(), signal.SIGILL)
    _connect_through_proxy(state)
    if os.environ.get("PROTON_DRIVE_CREDENTIALS_STORE") != "unsafe_file":
        _fail("libsecret not available")
    if args[:2] == ["auth", "login"]:
        print(json.dumps({"signInUrl": "https://account.proton.me/login?synthetic=1"}), flush=True)
        for _ in range(200):
            if (state / "deny").exists():
                _fail("sign-in refused")
            if (state / "approve").exists():
                break
            time.sleep(0.05)
        else:
            _fail("timed out")
        (cache / SESSION).write_text(json.dumps({"uid": "synthetic", "refresh": 0}))
        (cache / "clientUid.json").write_text(json.dumps({"clientUid": "synthetic"}))
        return
    crash = state / "crash"
    if crash.is_file():
        _fail(crash.read_text())
    session_file = cache / SESSION
    if not session_file.is_file() or (state / "expired").exists():
        _fail("Not logged in. Run `auth login` first.")
    session = json.loads(session_file.read_text())
    session["refresh"] = int(session.get("refresh", 0)) + 1
    session_file.write_text(json.dumps(session))
    (state / "last_session.json").write_text(json.dumps(session))
    if (state / "fail").exists() and args[1:2] == ["upload"]:
        names = (state / "fail").read_text().split()
        if any(Path(a).name in names for a in args):
            _fail("upload failed: synthetic error")
    drive = state / "drive"

    def at(path: str) -> Path:
        assert path.startswith("/"), path
        return drive / path.lstrip("/")

    command = args[:2]
    rest = [a for a in args[2:]]
    if command == ["filesystem", "list"]:
        folder = at(rest[0])
        if not folder.is_dir():
            _fail(f"Node not found: {rest[0]}")
        nodes = [
            {
                "name": p.name,
                "type": "folder" if p.is_dir() else "file",
                "size": p.stat().st_size,
                "modificationTime": int(p.stat().st_mtime),
            }
            | ({"uid": f"node-{p.stat().st_ino}"} if (state / "uids").exists() else {})
            for p in sorted(folder.iterdir())
            if not p.name.startswith(".")
        ]
        print(json.dumps(nodes))
    elif command == ["filesystem", "create-folder"]:
        at(rest[0]).joinpath(rest[1]).mkdir()
        print("[]")
    elif command == ["filesystem", "upload"]:
        files = [a for a in rest if not a.startswith("--")]
        strategy = rest[rest.index("--file-conflict-strategy") + 1]
        files = [a for a in files if a not in (strategy,)]
        local, parent = Path(files[0]), at(files[1])
        target = parent / local.name
        if target.exists() and strategy != "create-new-revision":
            _fail("conflict")
        tmp = parent / f".{local.name}.uploading"
        tmp.write_bytes(local.read_bytes())
        tmp.replace(target)
        print("[]")
    elif command == ["filesystem", "download"]:
        source = at(rest[0])
        if not source.is_file():
            _fail(f"Node not found: {rest[0]}")
        Path(rest[1]).joinpath(source.name).write_bytes(source.read_bytes())
        print("[]")
    elif command == ["filesystem", "move"]:
        options = [a for a in rest if a.startswith("-")]
        if options:  # the pinned CLI's move takes no options, ``--name`` included
            _fail(f"Unknown option '{options[0]}'.")
        source, folder = at(rest[0]), at(rest[1])
        if not source.exists() or not folder.is_dir():
            _fail(f"Node not found: {rest[0]}")
        if (folder / source.name).exists():
            _fail("conflict")
        source.replace(folder / source.name)
        print("[]")
    elif command == ["filesystem", "rename"]:
        source = at(rest[0])
        if not source.exists():
            _fail(f"Node not found: {rest[0]}")
        if (source.parent / rest[1]).exists():
            _fail("conflict")
        source.replace(source.parent / rest[1])
        print("[]")
    elif command == ["filesystem", "trash"]:
        source = at(rest[0])
        source.replace(state / "trash" / source.name)
        print("[]")
    elif command == ["filesystem", "delete"]:
        if not rest[0].startswith("/trash/"):
            _fail("You can permanently delete items only from trash. Trash your files first.")
        (state / "trash" / rest[0].removeprefix("/trash/")).unlink()
        print("[]")
    else:
        _fail(f"unknown command {args}", 2)


if __name__ == "__main__":
    main()
