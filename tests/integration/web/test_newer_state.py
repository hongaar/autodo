"""State written by a newer autodo is refused, older state is stamped (spec REL-007)."""

from __future__ import annotations

import hashlib
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from autodo.adapters.sqlite.store import connect
from autodo.adapters.state import INSTANCE_FILE
from autodo.runtime import EXIT_NEWER_STATE
from tests.fixtures.container import FakeContainer, fake_container
from tests.fixtures.instance import PASSWORD, claim
from tests.integration.web.conftest import Site

TIMEOUT = 30
RUNNING = "1.2.0"
# `autodo run` as a process that believes it is version 1.2.0.
ENTRY = (
    "import autodo; autodo.__version__ = {version!r}; "
    "from autodo.cli import main; raise SystemExit(main())"
)


@pytest.fixture
def container(tmp_path: Path) -> FakeContainer:
    built = fake_container(tmp_path / "container")
    claim(built.state).instance.close()
    return built


def _stamp(state: Path, version: str | None) -> None:
    path = state / INSTANCE_FILE
    data = json.loads(path.read_text(encoding="utf-8"))
    if version is None:
        data.pop("written_by_version", None)
    else:
        data["written_by_version"] = version
    path.write_text(json.dumps(data), encoding="utf-8")


def _stamped(state: Path) -> str | None:
    return json.loads((state / INSTANCE_FILE).read_text(encoding="utf-8")).get("written_by_version")


def _snapshot(state: Path) -> dict[str, str]:
    return {
        str(path.relative_to(state)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(state.rglob("*"))
        if path.is_file()
    }


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _popen(container: FakeContainer) -> subprocess.Popen[str]:
    port = str(_free_port())
    return subprocess.Popen(
        [sys.executable, "-c", ENTRY.format(version=RUNNING), "run", "--port", port],
        env={**os.environ, **container.env()},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


@pytest.mark.spec("REL-007.a")
def test_start_on_newer_state_exits_3_and_changes_nothing(container: FakeContainer) -> None:
    _stamp(container.state, "1.3.0")
    before = _snapshot(container.state)
    proc = _popen(container)
    output, _ = proc.communicate(timeout=TIMEOUT)
    assert proc.returncode == EXIT_NEWER_STATE, output
    assert "written by a newer autodo (1.3.0) than this one (1.2.0)" in output
    assert "autodo rollback" in output
    assert "dashboard on" not in output  # it never started serving
    assert _snapshot(container.state) == before


@pytest.mark.spec("REL-007.c")
@pytest.mark.parametrize("stamp", ["1.1.0", None])
def test_same_or_older_state_starts_and_is_stamped(
    container: FakeContainer, stamp: str | None
) -> None:
    _stamp(container.state, stamp)
    proc = _popen(container)
    lines: list[str] = []
    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            lines.append(line)
            if "LAN access is" in line:
                break
        assert proc.poll() is None, "".join(lines)
        assert f"autodo {RUNNING}: dashboard on" in "".join(lines)
    finally:
        proc.terminate()
        proc.wait(timeout=TIMEOUT)
    assert _stamped(container.state) == RUNNING


@pytest.mark.spec("REL-007.b")
def test_unknown_database_revision_keeps_the_instance_locked(site: Site) -> None:
    key = site.instance.vault.unlock_user("alex", PASSWORD).db
    connection = connect(site.instance.paths.db, key)
    connection.execute("UPDATE alembic_version SET version_num = '9999_from_the_future'")
    connection.commit()
    connection.close()
    before = _snapshot(site.state / "db")

    client = site.client()
    response = site.login(client)

    assert response.status_code == 409  # type: ignore[attr-defined]
    page = response.text  # type: ignore[attr-defined]
    assert "written by a newer autodo" in page
    assert "autodo rollback" in page
    assert not site.instance.unlocked
    assert _snapshot(site.state / "db") == before
    assert client.get("/").headers["location"].startswith("/login")
