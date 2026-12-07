"""``scripts/upgrade-test`` against a fake container runtime whose containers are real
``autodo run`` processes (spec REL-006)."""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "upgrade-test"
FAKE = REPO / "tests" / "fixtures" / "fake_runtime.py"
TIMEOUT = 300


@dataclass
class Result:
    code: int
    output: str
    root: Path

    def touched(self) -> set[str]:
        """Every container or volume name the script passed to the runtime."""
        names: set[str] = set()
        for line in (self.root / "ledger.jsonl").read_text(encoding="utf-8").splitlines():
            argv = json.loads(line)
            if argv[0] == "run":
                if "--name" in argv:
                    names.add(argv[argv.index("--name") + 1])
                names.update(a.split(":", 1)[0] for i, a in enumerate(argv) if argv[i - 1] == "-v")
            elif argv[0] == "volume":
                names.add(argv[2])
            elif argv[0] in ("inspect", "logs", "stop", "rm"):
                names.add(argv[-1])
            elif argv[0] == "cp":
                names.add(argv[1].split(":", 1)[0])
        return names

    def left(self) -> list[str]:
        return [
            p.name
            for folder in ("volumes", "containers")
            if (self.root / folder).exists()
            for p in (self.root / folder).iterdir()
        ]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def runtime(tmp_path: Path) -> Path:
    if shutil.which("restic") is None:
        pytest.fail("`restic` is required for this test; install it with apt (see README)")
    root = tmp_path / "runtime"
    (root / "volumes").mkdir(parents=True)
    wrapper = tmp_path / "fake-runtime"
    wrapper.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{FAKE}" "$@"\n', encoding="utf-8")
    wrapper.chmod(0o755)
    return root


def _upgrade_test(runtime: Path, versions: str, *, other: str = "someone-elses-volume") -> Result:
    (runtime / "volumes" / other).mkdir()
    env = {
        **os.environ,
        "AUTODO_CONTAINER_RUNTIME": str(runtime.parent / "fake-runtime"),
        "FAKE_RUNTIME_ROOT": str(runtime),
        "FAKE_RUNTIME_VERSIONS": versions,
        "UPGRADE_PORT": str(_free_port()),
        "UPGRADE_PYTHON": sys.executable,
    }
    done = subprocess.run(
        [str(SCRIPT), "old", "new"],
        env=env,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        check=False,
    )
    assert (runtime / "volumes" / other).is_dir(), "the script removed a volume it didn't create"
    (runtime / "volumes" / other).rmdir()
    return Result(done.returncode, done.stdout + done.stderr, runtime)


def _own_names_only(result: Result) -> None:
    touched = result.touched()
    assert touched
    pids = {name.rsplit("-", 1)[1] for name in touched}
    assert len(pids) == 1, touched
    assert all(name.startswith("autodo-upgrade-") for name in touched), touched


@pytest.mark.spec("REL-006.a", "REL-006.b", "REL-006.c")
def test_an_upgrade_opens_old_state_and_the_old_image_refuses_it(runtime: Path) -> None:
    result = _upgrade_test(runtime, "old=1.0.0,new=1.1.0")
    assert result.code == 0, result.output
    assert "seeded a scope, a fact and a backup" in result.output
    assert "the scope and the fact survived, and a new backup succeeded" in result.output
    assert "the old image refused the upgraded state (exit 3)" in result.output
    assert result.left() == []
    _own_names_only(result)


@pytest.mark.spec("REL-006.b")
def test_an_old_image_that_serves_the_upgraded_state_fails(runtime: Path) -> None:
    result = _upgrade_test(runtime, "old=1.1.0,new=1.1.0")
    assert result.code != 0
    assert "the old image serves the upgraded state" in result.output
    assert result.left() == []


@pytest.mark.spec("REL-006.c")
def test_a_failed_run_leaves_nothing_behind(runtime: Path) -> None:
    result = _upgrade_test(runtime, "old=1.1.0,new=1.0.0")  # the "new" image refuses the state
    assert result.code != 0
    assert "the new image exited" in result.output
    assert result.left() == []
    _own_names_only(result)
