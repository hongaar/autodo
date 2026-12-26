# ruff: noqa: F811  (the public feed's fixtures are imported, and named as arguments)
"""autodo on the household's tailnet (web-access, calendar-export).

WEB-006.a/b/c/d/e: "Open on your tailnet" serves the app to the tailnet through autodo's own
Tailscale, here a fake ``tailscale`` that records what it is asked and plays a tailnet device.
WEB-007.a/b: its health check. WEB-009.a/b/c: back after a restart, still locked. CAL-014.e/g:
tailnet devices reach the app, never the proxy, while it
is on, and never through the feed's device. CAL-015.b, CAL-016.b: the feed and the tailnet
together. The app runs for real on a loopback port.
Synthetic only.
"""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from autodo.adapters.net.tailscale import TailscalePublisher
from autodo.adapters.web import public_feed
from autodo.adapters.web.public_feed import PublicFeedListener
from autodo.core.health import Status
from autodo.health import HealthService
from tests.fixtures.followups import events
from tests.fixtures.site import ORIGIN, Site
from tests.fixtures.tailscale import FEED_HOST, HOST, FakeTailscale
from tests.integration.web_api.test_calendar_api import home
from tests.integration.web_api.test_public_feed import (  # noqa: F401 (fixtures)
    CONNECT,
    KEY,
    app,
    fake,
    get,
    go_public,
    held,
    internet,
    locally,
    port,
    post,
    proxy_of,
    s,
    served,
    status,
    token_of,
    until,
)

TAILNET = f"https://{HOST}"
SERVE = ["serve", "--bg", "--https=443"]


@pytest.fixture
def listener(
    s: Site,
    port: int,
    served: int,
    fake: FakeTailscale,
) -> Iterator[PublicFeedListener]:
    """Wired as the runtime wires it, with the app's own port to serve to the tailnet."""

    def connect(host: str, to: int) -> socket.socket:
        ours, theirs = socket.socketpair()
        threading.Thread(target=lambda: (time.sleep(0.5), theirs.close()), daemon=True).start()
        return ours

    publisher = TailscalePublisher(fake.root, bin_dir=fake.bin, connect=connect)
    found = PublicFeedListener(s.instance, "127.0.0.1", publisher, app_port=served)
    s.instance.calendar.on_public_change(found.sync)
    found.sync()
    yield found
    found.stop()


def store_key(s: Site) -> None:
    s.instance.calendar.set_tailscale_key("alex", KEY)


def tailnet(app: Any, on: bool) -> Any:
    return app.put("/api/settings/computer.tailnet", json={"value": on}, headers={"Origin": ORIGIN})


def up(listener: PublicFeedListener) -> None:
    listener.wait()
    until(lambda: listener.publisher.state().tailnet_host is not None, "Tailscale never came up")


def serves_app(served: int) -> list[str]:
    return [*SERVE, f"https+insecure://127.0.0.1:{served}"]


def funnels(commands: list[list[str]]) -> list[list[str]]:
    return [c for c in commands if c[0] == "funnel"]


@pytest.mark.spec("WEB-006.a")
def test_on_with_a_key(
    s: Site,
    app: Any,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    store_key(s)
    answer = tailnet(app, True)
    assert answer.status_code == 200, answer.text
    up(listener)
    commands = fake.commands()
    (started,) = [c for c in commands if c[0] == "up"]
    assert "--hostname=autodo" in started
    assert serves_app(served) in commands
    assert funnels(commands) == []
    assert app.get("/api/office/installation").json()["tailnet"] == TAILNET
    changed = [e for e in events(s.instance, "setting") if e.code == "setting.changed"]
    assert any(e.facts.get("key") == "computer.tailnet" and e.actor == "user:alex" for e in changed)


@pytest.mark.spec("WEB-006.b")
def test_no_key(
    s: Site,
    app: Any,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    answer = tailnet(app, True)
    assert answer.status_code == 422
    assert answer.json()["error"]["code"] == "no_tailscale_key"
    assert s.instance.settings.tailnet is False
    listener.wait()
    assert not listener.publisher.running and fake.calls("tailscaled") == []
    via = app.put(
        "/api/office/connections/tailscale/tailnet", json={"on": True}, headers={"Origin": ORIGIN}
    )
    assert via.status_code == 422 and via.json()["error"]["code"] == "no_tailscale_key"


@pytest.mark.spec("WEB-006.c")
def test_off_again(
    s: Site,
    app: Any,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    store_key(s)
    tailnet(app, True)
    up(listener)
    assert tailnet(app, False).status_code == 200
    listener.wait()
    assert not listener.publisher.running
    assert app.get("/api/office/installation").json()["tailnet"] is None
    codes = [e.facts.get("key") for e in events(s.instance, "setting")]
    assert codes.count("computer.tailnet") == 2
    # With a public feed on, Tailscale keeps running for the feed only.
    tailnet(app, True)
    up(listener)
    go_public(app)
    until(lambda: listener.publisher.state().feed_host is not None, "Funnel never came up")
    tailnet(app, False)
    until(lambda: not listener.publisher.app.running, "the app stayed on the tailnet")
    assert listener.publisher.state().tailnet_host is None
    assert listener.publisher.state().feed_host == FEED_HOST
    assert len(fake.daemons("autodo-feed")) == 1


@pytest.mark.spec("WEB-006.d")
def test_a_tailnet_device_logs_in(
    s: Site,
    app: Any,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    store_key(s)
    tailnet(app, True)
    up(listener)
    assert status(fake.forward(served, get("/api/shell"))) == 401
    assert status(fake.forward(served, login(TAILNET))) == 200
    assert status(fake.forward(served, login("https://evil.example"))) == 403


def login(origin: str) -> bytes:
    from tests.fixtures.instance import PASSWORD

    body = f'{{"user": "alex", "password": "{PASSWORD}", "next": ""}}'.encode()
    head = (
        f"POST /api/firstrun/login HTTP/1.1\r\nHost: {HOST}\r\nOrigin: {origin}\r\n"
        f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n"
        "Connection: close\r\n\r\n"
    )
    return head.encode() + body


@pytest.mark.spec("WEB-006.e")
def test_never_public(
    s: Site,
    app: Any,
    port: int,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    store_key(s)
    tailnet(app, True)
    up(listener)
    go_public(app)
    until(lambda: listener.publisher.state().feed_host is not None, "Funnel never came up")
    assert serves_app(served) in fake.commands("autodo")
    assert funnels(fake.commands("autodo")) == []
    public = fake.commands("autodo-feed")
    assert funnels(public) == [["funnel", "--bg", "--https=443", f"http://127.0.0.1:{port}"]]
    assert [c for c in public if c[0] == "serve"] == [["serve", "reset"]]


def tailnet_check(s: Site) -> Any:
    (check,) = [r for r in HealthService(s.instance).run().results if r.name == "tailnet"]
    return check


@pytest.mark.spec("WEB-007.a")
def test_health_says_the_key_was_refused(
    s: Site,
    app: Any,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    fake.refuse_keys()
    store_key(s)
    tailnet(app, True)
    listener.wait()
    until(
        lambda: listener.publisher.state().tailnet_problem == "key_refused",
        "the key was not refused",
    )
    check = tailnet_check(s)
    assert check.status is Status.WARN
    assert [said.code for said in check.says] == ["tailnet.key_refused"]
    assert "tailnet.docs" in check.fixes


@pytest.mark.spec("WEB-007.b")
def test_off_is_healthy(s: Site, app: Any) -> None:
    check = tailnet_check(s)
    assert check.status is Status.OK and [said.code for said in check.says] == ["tailnet.off"]


@pytest.mark.spec("CAL-014.e")
def test_open_on_the_tailnet(
    s: Site,
    app: Any,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
    tmp_path: Path,
) -> None:
    store_key(s)
    tailnet(app, True)
    up(listener)
    assert status(fake.forward(served, get("/login"))) == 200
    assert fake.egress(CONNECT).startswith(b"HTTP/1.1 200")
    assert fake.forward(proxy_of(fake), CONNECT) == b""
    tailnet(app, False)
    listener.wait()
    assert not listener.publisher.running


@pytest.mark.spec("CAL-016.b")
def test_feed_and_tailnet_together(
    s: Site,
    app: Any,
    port: int,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    store_key(s)
    tailnet(app, True)
    up(listener)
    before = fake.commands("autodo")
    go_public(app)
    until(lambda: listener.publisher.state().feed_host is not None, "Funnel never came up")
    post(app, "/api/calendar/feed/public", {"public": False})
    until(lambda: not listener.publisher.feed.running, "the feed's Tailscale stayed up")
    assert funnels(fake.commands("autodo-feed")) == [
        ["funnel", "--bg", "--https=443", f"http://127.0.0.1:{port}"]
    ]
    assert fake.commands("autodo") == before
    assert listener.publisher.state().tailnet_host == HOST
    assert len(fake.daemons("autodo")) == 1


@pytest.mark.spec("CAL-014.g")
def test_the_feeds_device_never_leads_to_the_app(
    s: Site,
    app: Any,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    store_key(s)
    tailnet(app, True)
    up(listener)
    go_public(app)
    until(lambda: listener.publisher.state().feed_host is not None, "Funnel never came up")
    assert status(fake.forward(served, get("/login"), "autodo")) == 200
    assert status(fake.forward(served, get("/login"), "autodo-feed")) == 403
    assert status(locally(served, get("/login"))) == 200


@pytest.mark.spec("CAL-015.b")
def test_links_in_the_feed_lead_to_the_app_on_the_tailnet(
    s: Site,
    app: Any,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    s.instance.todos.add("alex", home(s), "Sign the daycare renewal", "2026-12-11")
    store_key(s)
    tailnet(app, True)
    up(listener)
    token = token_of(go_public(app)["url"])
    until(lambda: listener.publisher.state().feed_host is not None, "Funnel never came up")
    answer = internet(s).get(f"/feed/{token}.ics", headers={"Host": "evil.example"})
    assert answer.status_code == 200
    assert f"{TAILNET}/card/todo:" in answer.text and FEED_HOST not in answer.text
    assert "evil.example" not in answer.text


# ── after a restart (WEB-009.a, WEB-009.b, WEB-009.c) ───────────────────────
@pytest.fixture
def restart(
    s: Site,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[Callable[[], PublicFeedListener]]:
    """autodo stops and starts again, locked."""
    monkeypatch.setattr(public_feed, "RECONNECT_SECONDS", 0.05)
    started: list[PublicFeedListener] = []

    def again() -> PublicFeedListener:
        listener.stop()
        s.instance.close()
        (fake.bin / "calls.jsonl").unlink(missing_ok=True)
        publisher = TailscalePublisher(fake.root, bin_dir=fake.bin)
        found = PublicFeedListener(s.instance, "127.0.0.1", publisher, app_port=served)
        s.instance.on_unlock(found.sync)
        started.append(found)
        found.reconnect()
        return found

    yield again
    for found in started:
        found.stop()


@pytest.mark.spec("WEB-009.a")
def test_back_while_locked(
    s: Site,
    app: Any,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
    restart: Callable[[], PublicFeedListener],
) -> None:
    store_key(s)
    tailnet(app, True)
    go_public(app)
    up(listener)
    until(lambda: listener.publisher.state().feed_host is not None, "Funnel never came up")
    used = fake.keys()
    fake.network(up=False)
    again = restart()
    until(lambda: len(fake.daemons("autodo")) > 1, "it did not try again")
    assert again.publisher.state().tailnet_host is None
    fake.network(up=True)
    until(lambda: again.publisher.state().tailnet_host == HOST, "it never came back")
    assert not s.instance.unlocked
    assert fake.keys() == used
    assert fake.commands("autodo")[-1] == serves_app(served)
    assert fake.daemons("autodo-feed") == [] and not again.running
    before = fake.commands("autodo")
    assert status(fake.forward(served, get("/api/shell"), "autodo")) == 401
    assert status(fake.forward(served, login(TAILNET), "autodo")) == 200
    assert s.instance.unlocked
    until(lambda: again.publisher.state().feed_host is not None, "the feed never came back")
    again.wait()
    assert fake.commands("autodo") == before
    assert again.publisher.state().tailnet_host == HOST


@pytest.mark.spec("WEB-009.b")
@pytest.mark.parametrize("how", ["switch", "key"])
def test_off_stays_off(
    s: Site,
    app: Any,
    fake: FakeTailscale,
    listener: PublicFeedListener,
    restart: Callable[[], PublicFeedListener],
    how: str,
) -> None:
    store_key(s)
    tailnet(app, True)
    up(listener)
    if how == "switch":
        tailnet(app, False)
    else:
        s.instance.calendar.set_tailscale_key("alex", None)
    until(lambda: not listener.publisher.running, "Tailscale stayed up")
    again = restart()
    again.wait()
    assert fake.daemons() == [] and not again.publisher.running


@pytest.mark.spec("WEB-009.c")
def test_tailscale_forgot_the_device(
    s: Site,
    app: Any,
    served: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
    restart: Callable[[], PublicFeedListener],
) -> None:
    store_key(s)
    tailnet(app, True)
    up(listener)
    fake.forget()
    again = restart()
    again.wait()
    assert len(fake.daemons("autodo")) == 1  # one attempt, then it waits for the key
    assert again.publisher.state().tailnet_host is None
    assert status(locally(served, login(f"https://{HOST}"))) == 200
    until(lambda: again.publisher.state().tailnet_host == HOST, "it never came up with the key")
    assert fake.keys() == [KEY, KEY]
