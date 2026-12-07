"""A fake docker/podman (and cosign) for the launcher contract tests (platform/launcher, design D11).

Called as ``fake_runtime.py <name> <args…>`` by a ``docker``, ``podman`` or ``cosign`` wrapper on ``PATH``. It
keeps a small JSON world in ``$FAKE_WORLD`` and appends every invocation, as a JSON list, to
``$FAKE_LOG``. Volumes hold a list of the images that ran on them, so tests can see which state a
volume holds after copies and restores. Nothing real is touched.
"""

from __future__ import annotations

import json
import os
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
}


def run(world: dict[str, Any], args: list[str]) -> int:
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
    if image not in world["images"]:
        print(f"Error: image {image} not present", file=sys.stderr)
        return 125
    mounts = {m.split(":")[1]: m.split(":")[0] for m in flags.get("-v", [])}
    for source in mounts.values():
        if not source.startswith("/") and source not in world["volumes"]:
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


def dispatch(world: dict[str, Any], name: str, args: list[str]) -> int:
    if name == "cosign":
        return cosign(world, args)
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
        return run(world, rest)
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
            print(f"setup token: {world['token']}")
        elif cmd == "exec":
            ok = rest[1:] == ["autodo", "healthcheck"] and box["status"] == "running"
            return 0 if ok and _healthy(world, box["image"]) else 1
        return 0
    print(f"fake runtime: unsupported command {args}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
