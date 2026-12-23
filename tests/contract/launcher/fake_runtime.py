"""A fake docker, podman, wslc and cosign for the launcher contract tests (platform/launcher, D11).

Called as ``fake_runtime.py <name> <args…>`` by a ``docker``, ``podman``, ``wslc`` or ``cosign``
wrapper on ``PATH``. As ``wslc`` it behaves as ``wslc`` 3.0.5 does (launcher-windows-wslc, design
D3): restart policies ``no`` and ``always`` only, ``--format`` only ``json`` or ``table``, JSON from
``inspect``, no ``--add-host``, and ``remove``/``rmi`` instead of ``rm``/``image rm``.

It keeps a small JSON world in ``$FAKE_WORLD`` and appends every invocation, as a JSON list, to
``$FAKE_LOG``. Volumes hold a list of the images that ran on them, so tests can see
which state a volume holds after copies and restores. Nothing real is touched.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

LABEL = "now.autodo.launcher"


def load(path: Path) -> dict[str, Any]:
    world: dict[str, Any] = json.loads(path.read_text()) if path.exists() else {}
    world.setdefault("info_fails", [])
    world.setdefault("pull_fails", [])
    world.setdefault("unhealthy", [])
    world.setdefault("images", [])
    world.setdefault("containers", {})
    world.setdefault("volumes", {})
    world.setdefault("token", "fake-setup-token")
    world.setdefault("cosign_fails", [])
    return world


def _labels(args: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for i, a in enumerate(args):
        if a == "--label" and i + 1 < len(args):
            key, _, value = args[i + 1].partition("=")
            out[key] = value
    return out


def _format(fmt: str, labels: dict[str, str], status: str, name: str) -> str:
    if "Labels" in fmt:
        return labels.get(LABEL, "<no value>")
    if "State.Status" in fmt:
        return status
    return name


def _no_such(kind: str, name: str) -> int:
    print(f"Error: No such {kind}: {name}", file=sys.stderr)
    return 1


def _option(args: list[str], name: str) -> str:
    return args[args.index(name) + 1] if name in args else ""


def _healthy(world: dict[str, Any], image: str) -> bool:
    return not any(bad in image for bad in world["unhealthy"])


VALUE_FLAGS = {
    "--name",
    "--label",
    "--restart",
    "-p",
    "-v",
    "--entrypoint",
    "--user",
    "--network",
    "--add-host",
    "--cap-drop",
    "--security-opt",
    "-e",
}

WSLC_COMMANDS = {"version", "pull", "inspect", "rmi", "volume", "run", "start", "stop", "remove",
                 "logs", "exec"}  # fmt: skip
_DRIVE = re.compile(r"^[A-Za-z]:[\\/]")


def mount(spec: str) -> tuple[str, str]:
    """``source:target[:mode]`` with a Windows drive letter allowed in the source."""
    drive = ""
    if _DRIVE.match(spec):
        drive, spec = spec[:2], spec[2:]
    source, target = spec.split(":")[:2]
    return drive + source, target


def run(world: dict[str, Any], args: list[str], name: str = "docker") -> int:
    flags: dict[str, list[str]] = {}
    i = 0
    while i < len(args) and args[i].startswith("-"):
        if args[i] in VALUE_FLAGS:
            flags.setdefault(args[i], []).append(args[i + 1])
            i += 2
        else:
            flags.setdefault(args[i], []).append("")
            i += 1
    image, command = args[i], args[i + 1 :]
    if name == "wslc":
        unknown = [f for f in ("--add-host", "--security-opt") if f in flags]
        if unknown:
            print(
                f"Option name was not recognized for the current command: '{unknown[0]}'",
                file=sys.stderr,
            )
            return 1
        bad = [r for r in flags.get("--restart", []) if r not in ("no", "always")]
        if bad:
            policy = bad[0]
            message = f"Restart policy '{policy}' is not supported."
            print(f"{message} Supported values are no and always.", file=sys.stderr)
            return 1
    if image not in world["images"]:
        print(f"Error: image {image} not present", file=sys.stderr)
        return 125
    mounts = {mount(m)[1]: mount(m)[0] for m in flags.get("-v", [])}
    for source in mounts.values():
        if (
            not source.startswith("/")
            and not _DRIVE.match(source)
            and source not in world["volumes"]
        ):
            world["volumes"][source] = {"labels": {}, "content": []}
    if "--rm" in flags:
        if "/from" in mounts and "/to" in mounts and command[:1] == ["-c"]:
            source, target = world["volumes"][mounts["/from"]], world["volumes"][mounts["/to"]]
            target["content"] = list(source["content"])
        return 0
    name = flags["--name"][0]
    if name in world["containers"]:
        print(f"Error: container name {name} is already in use", file=sys.stderr)
        return 125
    world["containers"][name] = {
        "image": image,
        "labels": _labels(args),
        "status": "running",
        "args": args,
    }
    if "/state" in mounts:
        world["volumes"][mounts["/state"]]["content"].append(image)
    return 0


def main(argv: list[str]) -> int:
    name, args = argv[0], argv[1:]
    log = Path(os.environ["FAKE_LOG"])
    with log.open("a") as fh:
        fh.write(json.dumps([name, *args]) + "\n")
    path = Path(os.environ["FAKE_WORLD"])
    world = load(path)
    try:
        code = dispatch(world, name, args)
    finally:
        path.write_text(json.dumps(world, indent=1))
    return code


def cosign(world: dict[str, Any], args: list[str]) -> int:
    """``cosign verify <ref> …``: fails for refs containing an entry of ``cosign_fails``."""
    if not args or args[0] != "verify":
        print(f"fake cosign: unsupported command {args}", file=sys.stderr)
        return 2
    target = next(a for a in args[1:] if not a.startswith("-") and "@" in a)
    if any(bad in target for bad in world["cosign_fails"]):
        print("Error: no matching signatures", file=sys.stderr)
        return 1
    print(f"Verification for {target} --")
    return 0


def _json(value: object) -> int:
    print(json.dumps(value))
    return 0


def wslc(world: dict[str, Any], args: list[str]) -> int:
    """What ``wslc`` 3.0.5 does differently; everything else is as docker (dispatch)."""
    cmd, rest = (args[0] if args else ""), args[1:]
    if cmd not in WSLC_COMMANDS:
        print(f"Unrecognized command: '{cmd}'", file=sys.stderr)
        return 2
    fmt = _option(rest, "--format")
    if fmt and fmt not in ("json", "table"):
        print(f"Invalid format value: {fmt} is not a recognized format type.", file=sys.stderr)
        return 1
    if cmd == "version":
        print("wslc 3.0.5.0")
        return 0
    if cmd == "inspect":
        target, kind = rest[-1], _option(rest, "--type") or "container"
        if kind == "image":
            if target not in world["images"]:
                print(f"Object not found: {target}\n[]")
                return 1
            return _json([{"Id": "sha256:" + "0" * 64, "RepoDigests": [target]}])
        box = world["containers"].get(target)
        if box is None:
            print(f"Object not found: {target}\n[]")
            return 1
        state = {"Status": box["status"], "Running": box["status"] == "running"}
        return _json([{"Name": "/" + target, "Config": {"Labels": box["labels"]}, "State": state}])
    if cmd == "volume" and rest[:1] == ["inspect"]:
        target = rest[-1]
        if target not in world["volumes"]:
            print(f"Object not found: {target}\n[]")
            return 1
        return _json([{"Name": target, "Labels": world["volumes"][target]["labels"] or None}])
    if cmd == "volume" and rest[:1] == ["ls"]:
        if "-q" not in rest:
            print("fake wslc: the launcher lists volume names with -q", file=sys.stderr)
            return 2
        rest = [a for a in rest if a != "-q"]
        return dispatch(world, "docker", ["volume", *rest])
    if cmd == "remove":
        return dispatch(world, "docker", ["rm", *rest])
    if cmd == "rmi":
        return dispatch(world, "docker", ["image", "rm", *rest])
    if cmd == "run":
        return run(world, rest, "wslc")
    return dispatch(world, "docker", args)


def dispatch(world: dict[str, Any], name: str, args: list[str]) -> int:
    if name == "cosign":
        return cosign(world, args)
    if name == "wslc":
        return wslc(world, args)
    cmd = args[0] if args else ""
    rest = args[1:]
    containers: dict[str, Any] = world["containers"]
    volumes: dict[str, Any] = world["volumes"]
    if cmd == "info":
        return 1 if name in world["info_fails"] else 0
    if cmd == "pull":
        ref = rest[-1]
        if any(bad in ref for bad in world["pull_fails"]):
            print(f"Error: pull {ref} failed", file=sys.stderr)
            return 1
        if ref not in world["images"]:
            world["images"].append(ref)
        return 0
    if cmd == "image":
        sub, ref = rest[0], rest[-1]
        if ref not in world["images"]:
            return _no_such("image", ref)
        if sub == "rm":
            world["images"].remove(ref)
        return 0
    if cmd == "volume":
        sub, target = rest[0], rest[-1]
        if sub == "create":
            volumes.setdefault(target, {"labels": _labels(rest), "content": []})
            print(target)
            return 0
        if sub == "ls":
            want = _option(rest, "--filter").removeprefix("label=")
            key, _, value = want.partition("=")
            for vname, vol in volumes.items():
                if not want or vol["labels"].get(key) == value:
                    print(vname)
            return 0
        if target not in volumes:
            return _no_such("volume", target)
        if sub == "inspect":
            vol = volumes[target]
            print(_format(_option(rest, "--format"), vol["labels"], "", target))
            return 0
        if sub == "rm":
            del volumes[target]
            return 0
        return 2
    if cmd == "run":
        return run(world, rest, name)
    if cmd in {"inspect", "start", "stop", "rm", "logs", "exec"}:
        target = rest[0] if cmd == "exec" else rest[-1]
        if target not in containers:
            return _no_such("container", target)
        box = containers[target]
        if cmd == "inspect":
            print(_format(_option(rest, "--format"), box["labels"], box["status"], target))
        elif cmd == "start":
            box["status"] = "running"
        elif cmd == "stop":
            box["status"] = "exited"
        elif cmd == "rm":
            del containers[target]
        elif cmd == "logs":
            print(f"autodo {box['image']} starting")
            tokens = world["token"]  # a string, a list of them (oldest first), or None for none
            for token in [tokens] if isinstance(tokens, str) else tokens or []:
                print(f"setup token: {token}")
        elif cmd == "exec":
            ok = rest[1:] == ["autodo", "healthcheck"] and box["status"] == "running"
            return 0 if ok and _healthy(world, box["image"]) else 1
        return 0
    print(f"fake runtime: unsupported command {args}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
