"""The UI preview and screenshots (capability platform/dev-loop DEV-004, DEV-005)."""

from __future__ import annotations

import re
from pathlib import Path

import httpx
import pytest

from tools.ui_preview import (
    HOST,
    SCREENS,
    SHOTS_DIR,
    dev_server,
    instance_server,
    parse_shots,
    shot_plan,
)


@pytest.mark.spec("DEV-004.a")
def test_synthetic_data_on_loopback(tmp_path: Path) -> None:
    with instance_server(tmp_path, 0) as served:
        assert HOST == "127.0.0.1" and re.fullmatch(r"https://127\.0\.0\.1:\d+", served.url)
        assert served.user == "alex"
        assert (tmp_path / "state").is_dir()  # a fresh state folder under the given root
        origin = {"Origin": served.url}
        with httpx.Client(base_url=served.url, verify=False) as client:  # noqa: S501
            login = client.post(
                "/api/firstrun/login",
                json={"user": served.user, "password": served.password, "next": ""},
                headers=origin,
            )
            assert login.status_code == 200, login.text
            assert client.get("/api/shell").json()["user"] == served.user
            assert client.get("/api/today").status_code == 200


@pytest.mark.spec("DEV-004.b")
def test_watching_for_changes() -> None:
    command, env = dev_server("https://127.0.0.1:8765", 5173)
    assert command[:3] == ["npx", "--no-install", "vite"]
    assert command[command.index("--host") + 1] == HOST
    assert command[command.index("--port") + 1] == "5173"
    assert env["AUTODO_API"] == "https://127.0.0.1:8765"
    # Vite serves frontend/src/ itself and sends /api to the seeded instance, as its own origin.
    config = Path("frontend/vite.config.ts").read_text()
    assert "process.env.AUTODO_API" in config
    assert '"/api": apiProxy(api)' in config and "changeOrigin: true" in config


@pytest.mark.spec("DEV-005.a")
def test_narrowed_screenshots() -> None:
    args = parse_shots(["today", "--dark", "--phone"])
    assert args.out == SHOTS_DIR
    assert [s.file for s in args.plan] == ["today-phone-dark.png"]
    assert args.plan[0].path == "/"
    everything = shot_plan()
    assert len(everything) == len(SCREENS) * 4
    with pytest.raises(SystemExit, match="unknown screen"):
        shot_plan(["home"])
