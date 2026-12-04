"""The UI preview and screenshots (capability platform/dev-loop DEV-004, DEV-005)."""

from __future__ import annotations

import socket
import threading
import time
from pathlib import Path

import httpx
import pytest

from tests.fixtures.html import one, text
from tests.fixtures.instance import PASSWORD
from tools.ui_preview import (
    HOST,
    SOURCE,
    css_watch_command,
    preview_server,
    restarts_on,
    shot_plan,
    shots_env,
)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.mark.spec("DEV-004.a")
def test_synthetic_data_on_loopback(tmp_path: Path) -> None:
    port = _free_port()
    with preview_server(tmp_path, port) as (server, url, user):
        assert server.config.host == HOST == "127.0.0.1"
        assert url == f"https://127.0.0.1:{port}" and user == "alex"
        assert (tmp_path / "state").is_dir()  # a fresh state folder under the given root
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        deadline = time.monotonic() + 10
        while not server.started:
            assert time.monotonic() < deadline, "the preview did not start"
            time.sleep(0.02)
        try:
            with httpx.Client(base_url=url, verify=False, follow_redirects=True) as client:  # noqa: S501
                login = client.get("/login")
                csrf = {"Origin": url}
                home = client.post(
                    "/login", data={"username": user, "password": PASSWORD}, headers=csrf
                )
                assert login.status_code == 200 and home.status_code == 200
                assert text(one(home.text, "h1")) == f"Hello, {user}"
        finally:
            server.should_exit = True
            thread.join(timeout=10)


@pytest.mark.spec("DEV-004.b")
def test_watching_for_changes() -> None:
    root = Path("/repo")
    css = css_watch_command(root)
    assert "--watch" in css
    assert css[css.index("-i") + 1] == "/repo/src/autodo/adapters/web/styles/app.css"
    assert css[css.index("-o") + 1] == "/repo/src/autodo/adapters/web/static/app.css"
    assert Path("src") == SOURCE
    assert restarts_on("src/autodo/adapters/web/app.py")
    assert restarts_on("src/autodo/adapters/web/templates/home.html")
    assert not restarts_on("src/autodo/adapters/web/static/app.css")
    assert not restarts_on("src/autodo/adapters/web/styles/app.css")  # Tailwind rebuilds it


@pytest.mark.spec("DEV-005.a")
def test_narrowed_screenshots() -> None:
    env = shots_env(["home", "--dark", "--phone"])
    assert env == {
        "UI_SHOTS": ".ui-shots",
        "UI_SHOTS_PAGES": "home",
        "UI_SHOTS_SCHEMES": "dark",
        "UI_SHOTS_SIZES": "phone",
    }
    paths = ["/", "/settings", "/scopes/1", "/scopes/1/memory", "/scopes"]
    plan = shot_plan(paths, ["home"], ["dark"], ["phone"])
    assert [s.file for s in plan] == ["home-phone-dark.png"]
    scopes = shot_plan(paths, ["scopes-1"], ["light"], ["desktop"])
    assert [s.file for s in scopes] == [
        "scopes-1-desktop-light.png",
        "scopes-1-memory-desktop-light.png",
    ]
    everything = shot_plan(paths)
    assert len(everything) == len(paths) * 4
