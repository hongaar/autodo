"""The dev loop: compose stack, hot reload and `scripts/dev up` (platform/dev-loop DEV-001..003)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tools.guardrails.selfcheck import check_dev_compose
from tools.image_contract import check_runtime

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = (ROOT / "compose.dev.yaml").read_text(encoding="utf-8")


def _check(tmp_path: Path, text: str) -> list[str]:
    (tmp_path / "compose.dev.yaml").write_text(text, encoding="utf-8")
    return check_dev_compose(tmp_path)


# ── DEV-001 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("DEV-001.a")
def test_repository_compose_file_passes() -> None:
    assert check_dev_compose(ROOT) == []


@pytest.mark.spec("DEV-001.a")
@pytest.mark.parametrize(
    ("old", "new", "named"),
    [
        ("target: runtime", "target: dev", "`runtime` target"),
        (
            "./backend/autodo:/opt/venv/lib/python3.13/site-packages/autodo:ro",
            "./backend/autodo:/opt/venv/lib/python3.13/site-packages/autodo",
            "read-only",
        ),
        ("      - autodo-dev-state:/state\n", "      - ./dev-state:/state\n", "only host path"),
        ("      - autodo-dev-state:/state\n", "", "/state must be a named volume"),
        ('AUTODO_DEV_RELOAD: "1"', 'AUTODO_DEV_RELOAD: "0"', "AUTODO_DEV_RELOAD=1"),
        ('"127.0.0.1:8444:8443"', '"8444:8443"', "127.0.0.1 only"),
        ('"127.0.0.1:8444:8443"', '"127.0.0.1:8443:8443"', "launcher's instance uses 8443"),
        ("name: autodo-dev\n", "name: autodo\n", "project must be named `autodo-dev`"),
        ("      - autodo-dev-state:/state\n", "      - state:/state\n", "named autodo-dev-*"),
        ("./backend/autodo:", "./:", "only host path mounted must be ./backend"),
    ],
)
def test_each_broken_rule_is_named(tmp_path: Path, old: str, new: str, named: str) -> None:
    assert old in COMPOSE, old
    problems = _check(tmp_path, COMPOSE.replace(old, new))
    assert any(named in p for p in problems), problems


@pytest.mark.spec("DEV-001.b")
@pytest.mark.parametrize(
    "reference",
    [
        "~/autodo-data:/data",
        "~/.password-store:/pw:ro",
        "~/.gnupg:/gnupg:ro",
        "/var/run/docker.sock:/var/run/docker.sock",
        "/run/podman/podman.sock:/run/podman.sock",
        "$SSH_AUTH_SOCK:/ssh-agent",
    ],
)
def test_forbidden_references_are_named(tmp_path: Path, reference: str) -> None:
    text = COMPOSE.replace(
        "      - autodo-dev-state:/state\n",
        f"      - autodo-dev-state:/state\n      - {reference}\n",
    )
    problems = _check(tmp_path, text)
    line = text.splitlines().index(f"      - {reference}") + 1
    assert any(f"compose.dev.yaml:{line}:" in p and "never see" in p for p in problems), problems


# ── DEV-002 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("DEV-002.a")
def test_reload_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import uvicorn

    from autodo import runtime
    from tests.fixtures.container import fake_container

    container = fake_container(tmp_path / "c")
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: calls.append((a, k)))
    monkeypatch.setenv(runtime.RELOAD_ENV, "1")
    assert runtime.run(container.layout(), port=18443) == 0
    ((args, kwargs),) = calls
    assert args == ("autodo.runtime:dev_app",)
    assert kwargs["reload"] is True and kwargs["factory"] is True
    assert kwargs["reload_dirs"] == [str(runtime.PACKAGE_DIR)]
    assert kwargs["ssl_certfile"].endswith("server.pem")
    assert "dev reload on" in capsys.readouterr().out


@pytest.mark.spec("DEV-002.a")
def test_reload_worker_builds_the_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from autodo import runtime
    from tests.fixtures.container import fake_container

    container = fake_container(tmp_path / "c")
    for name, value in container.env().items():
        monkeypatch.setenv(name, value)
    app = runtime.dev_app()
    assert any(getattr(r, "path", "") == "/healthz" for r in app.routes)


@pytest.mark.spec("DEV-002.b")
def test_reload_off_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import uvicorn

    from autodo import runtime
    from autodo.adapters.web import server
    from tests.fixtures.container import fake_container

    monkeypatch.delenv(runtime.RELOAD_ENV, raising=False)
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: pytest.fail("no reload without the flag"))

    class Stopped(Exception):
        pass

    def fake_build(*_args: Any, **_kwargs: Any) -> Any:
        raise Stopped

    monkeypatch.setattr(server, "build_server", fake_build)
    with pytest.raises(Stopped):
        runtime.run(fake_container(tmp_path / "c").layout(), port=18443)
    assert "dev reload on" not in capsys.readouterr().out
    containerfile = (ROOT / "Containerfile").read_text(encoding="utf-8")
    assert check_runtime(containerfile) == []
    broken = containerfile.replace(
        "    AUTODO_CONTAINER=1", "    AUTODO_CONTAINER=1 \\\n    AUTODO_DEV_RELOAD=1"
    )
    assert broken != containerfile
    assert any("AUTODO_DEV_RELOAD" in p and "DEV-002.b" in p for p in check_runtime(broken))


# ── DEV-003 ─────────────────────────────────────────────────────────────────
# Built at runtime so secret scanners don't flag the fake token.
FAKE_TOKEN = "-".join(("ABCD", "EFGH", "JKMN", "PQRS", "TVWX", "YZ01", "2345", "6789"))
FAKE_RUNTIME = f"""#!/usr/bin/env bash
echo "$*" >> "$FAKE_LOG"
case "$*" in
  *" logs --no-color app") echo "app-1  | setup token: {FAKE_TOKEN}" ;;
esac
exit 0
"""


def _scripts_dev(tmp_path: Path, *args: str) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    if shutil.which("bash") is None:
        pytest.skip("bash is required")
    fake = tmp_path / "fake-runtime"
    fake.write_text(FAKE_RUNTIME, encoding="utf-8")
    fake.chmod(0o755)
    log = tmp_path / "calls.log"
    env = {**os.environ, "AUTODO_CONTAINER_RUNTIME": str(fake), "FAKE_LOG": str(log)}
    result = subprocess.run(
        [str(ROOT / "scripts" / "dev"), *args],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return result, calls


@pytest.mark.spec("DEV-003.a")
def test_starting_the_stack(tmp_path: Path) -> None:
    result, calls = _scripts_dev(tmp_path, "up")
    assert result.returncode == 0, result.stderr
    compose = f"compose -f {ROOT / 'compose.dev.yaml'}"
    assert calls[0] == f"{compose} up -d --build"
    assert f"{compose} exec -T app autodo healthcheck" in calls
    assert "https://localhost:8444/" in result.stdout
    assert f"setup token: {FAKE_TOKEN}" in result.stdout


@pytest.mark.spec("DEV-003.b")
def test_stopping_the_stack(tmp_path: Path) -> None:
    compose = f"compose -f {ROOT / 'compose.dev.yaml'}"
    result, calls = _scripts_dev(tmp_path, "down")
    assert result.returncode == 0, result.stderr
    assert calls == [f"{compose} down"]
    (tmp_path / "calls.log").unlink()
    result, calls = _scripts_dev(tmp_path, "down", "--wipe")
    assert result.returncode == 0, result.stderr
    assert calls == [f"{compose} down --volumes"]
