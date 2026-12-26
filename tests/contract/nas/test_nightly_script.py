"""The script the NAS guide gives for DSM's Task Scheduler (REL-027), taken from the guide and run
against a fake ``docker`` that keeps one container, one image tag and its volumes in a file."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

GUIDE = Path(__file__).resolve().parents[3] / "site" / "docs" / "nas.md"
TAG = "ghcr.io/hongaar/autodo:stable"
STATE, COPY = "autodo_state", "autodo-before-update"

FAKE = r"""
import json, os, sys
path = os.environ["FAKE_WORLD"]
w = json.load(open(path))
args = sys.argv[1:]
w["calls"].append(args)
code, out = 0, ""

def fails(what):
    return what in w["fails"]

def healthy():
    return w["running"] and not (w["image"] == "new" and fails("start"))

if args[0] == "exec" and args[1] == "autodo" and args[2] == "autodo":
    if args[3] == "update-wanted" and len(args) == 4:
        code = 0 if w["wanted"] else 1
    elif args[3] == "update-wanted":
        w["went_back"] = args[5]
        code = 0 if healthy() else 1
    else:
        code = 0 if healthy() else 1
elif args[0] == "inspect":
    f = args[2]
    label = f.split("com.docker.compose.")[1].split('"')[0] if "compose." in f else ""
    out = {
        "project": "autodo",
        "project.working_dir": "/volume1/docker/autodo",
        "project.config_files": "/volume1/docker/autodo/compose.yaml",
        "service": "autodo",
    }.get(label) or (
        "autodo_state" if "Mounts" in f else w["tagged_as"] if "Config.Image" in f else w["image"]
    )
elif args[0] == "pull":
    if fails("pull"):
        code = 1
    else:
        w["tag"] = w["published"]
elif args[:2] == ["image", "inspect"]:
    out = "1.2.0" if "version" in args[3] else w["tag"]
elif args[0] == "tag":
    w["tag"] = args[1]
elif args[0] == "stop":
    w["running"] = False
elif args[0] == "start":
    w["running"] = True
elif args[:2] == ["volume", "rm"]:
    code = 0 if w["volumes"].pop(args[2], None) is not None else 1
elif args[0] == "run":
    source, target = (a.split(":")[0] for a in args if a.endswith((":/from:ro", ":/to")))
    w["volumes"].setdefault(target, "")
    if fails("copy"):
        code = 1
    else:
        w["volumes"][target] = w["volumes"][source]
elif args[0] == "compose":
    w["image"], w["running"] = w["tag"], True
    if w["image"] == "new":
        w["volumes"]["autodo_state"] = "opened by the new version"
elif args[:2] != ["image", "rm"]:
    code, out = 64, "undeclared: " + " ".join(args)
json.dump(w, open(path, "w"))
if out:
    print(out)
sys.exit(code)
"""


def script() -> str:
    """The guide is the only copy of the script."""
    found = re.findall(
        r"^```fold Show script\n(#!/bin/sh\n.*?)^```$",
        GUIDE.read_text(encoding="utf-8"),
        re.M | re.S,
    )
    assert len(found) == 1
    return str(found[0])


@dataclass
class Night:
    code: int
    said: str
    world: dict[str, Any]

    @property
    def calls(self) -> list[list[str]]:
        return self.world["calls"]

    def at(self, *start: str) -> int:
        """Which call was the first that begins with ``start``."""
        return next(n for n, c in enumerate(self.calls) if c[: len(start)] == list(start))


@pytest.fixture
def night(tmp_path: Path) -> Any:
    def run(wanted: bool = True, published: str = "new", fails: tuple[str, ...] = ()) -> Night:
        bin_ = tmp_path / "bin"
        bin_.mkdir()
        (tmp_path / "fake.py").write_text(FAKE, encoding="utf-8")
        docker, sleep = bin_ / "docker", bin_ / "sleep"
        docker.write_text(f'#!/bin/sh\nexec "{sys.executable}" -IS "{tmp_path}/fake.py" "$@"\n')
        sleep.write_text("#!/bin/sh\n")
        docker.chmod(0o755)
        sleep.chmod(0o755)
        world = tmp_path / "world.json"
        world.write_text(
            json.dumps(
                {
                    "wanted": wanted,
                    "published": published,
                    "fails": fails,
                    "tagged_as": TAG,
                    "tag": "old",
                    "image": "old",
                    "running": True,
                    "went_back": None,
                    "volumes": {STATE: "data", COPY: "an earlier copy", "autodo_ollama": "model"},
                    "calls": [],
                }
            )
        )
        env = {"PATH": f"{bin_}{os.pathsep}/usr/bin:/bin", "FAKE_WORLD": str(world)}
        (tmp_path / "nightly.sh").write_text(script(), encoding="utf-8")
        done = subprocess.run(
            ["sh", str(tmp_path / "nightly.sh")],
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert "undeclared" not in done.stdout and done.stderr == ""
        return Night(done.returncode, done.stdout, json.loads(world.read_text()))

    return run


@pytest.mark.spec("REL-027.a")
def test_nothing_wanted(night: Any) -> None:
    found = night(wanted=False)
    assert found.calls == [["exec", "autodo", "autodo", "update-wanted"]]
    assert (found.code, found.said) == (0, "")


@pytest.mark.spec("REL-027.b")
def test_a_successful_update(night: Any) -> None:
    found = night()
    assert found.code == 0 and "updated to 1.2.0" in found.said
    assert found.at("pull") < found.at("stop") < found.at("run") < found.at("compose")
    world = found.world
    assert (world["image"], world["running"], world["went_back"]) == ("new", True, None)
    assert world["volumes"][COPY] == "data"  # one copy, from right before
    assert set(world["volumes"]) == {STATE, COPY, "autodo_ollama"}
    assert [c[-1] for c in found.calls if c[0] == "compose"] == ["autodo"]
    assert [c for c in found.calls if c[0] in ("stop", "start")] == [["stop", "autodo"]]


@pytest.mark.spec("REL-027.c")
def test_the_new_version_does_not_start(night: Any) -> None:
    found = night(fails=("start",))
    world = found.world
    assert found.code == 1 and "going back" in found.said
    assert (world["image"], world["tag"], world["running"]) == ("old", "old", True)
    assert world["volumes"][STATE] == "data"
    assert world["went_back"] == "1.2.0"


@pytest.mark.spec("REL-027.d")
@pytest.mark.parametrize("what", ["pull", "copy"])
def test_the_pull_or_the_copy_fails(night: Any, what: str) -> None:
    found = night(fails=(what,))
    world = found.world
    assert found.code == 1 and "nothing changed" in found.said
    assert (world["image"], world["tag"], world["running"]) == ("old", "old", True)
    assert world["volumes"][STATE] == "data" and world["went_back"] is None
    assert not [c for c in found.calls if c[0] == "compose"]


def test_no_newer_version_yet(night: Any) -> None:
    found = night(published="old")
    assert found.code == 0 and not [c for c in found.calls if c[0] == "stop"]
