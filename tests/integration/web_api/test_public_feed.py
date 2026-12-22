"""The public calendar feed for Proton or Google Calendar (calendar-export, web-access).

CAL-005.a/b/c, CAL-006.a/b, CAL-007.a, WEB-002.c: the feed-only listener and its switches.
CAL-009.a/b/c, CAL-010.a/b, CAL-011.a: Tailscale inside the container publishes it, here a fake
``tailscale`` that records what it is asked. CAL-013.a/b/c: paused from Connections.
CAL-014.a/b/c/d: tailnet devices Tailscale forwards to the loopback stay out. CAL-015.a/b/c,
CAL-016.a: the internet's door stays narrow. EVT-014.c: no
booking details in either feed. The listener runs for real on a free port; the internet is a
``client`` address. Synthetic only.
"""

from __future__ import annotations

import dataclasses
import logging
import socket
import threading
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx
import pytest
import uvicorn
from starlette.testclient import TestClient as FeedClient

from autodo.adapters.net.egress import Allowlist, ConnectProxy
from autodo.adapters.net.tailscale import HOSTS as TAILSCALE_HOSTS
from autodo.adapters.net.tailscale import TailscalePublisher
from autodo.adapters.web import public_feed
from autodo.adapters.web.app import create_web_app
from autodo.adapters.web.public_feed import PublicFeedListener, feed_app
from autodo.core.health import Status
from autodo.health import HealthService
from autodo.settings.calendar import PUBLIC_PORT_SETTING
from autodo.settings.region import TIME_ZONE_SETTING
from tests.fixtures.followups import events
from tests.fixtures.ics import events as events_of
from tests.fixtures.ports import serving, spare_port
from tests.fixtures.site import ORIGIN, Site
from tests.fixtures.tailscale import FEED_HOST, FakeTailscale
from tests.integration.web_api.conftest import log_in
from tests.integration.web_api.test_calendar_api import WED, flight, home

INTERNET = "203.0.113.7"
KEY = "tskey-" + "auth-test-0123456789"


def answers(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.2)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def wait(port: int, up: bool) -> None:
    until(lambda: answers(port) == up, f"port {port} {'never opened' if up else 'stayed open'}")


def until(done: Callable[[], bool], what: str) -> None:
    for _ in range(200):
        if done():
            return
        time.sleep(0.05)
    raise AssertionError(what)


@pytest.fixture
def s(site: Site) -> Site:
    site.clock.now = WED
    return site


@pytest.fixture
def held() -> Iterator[int]:
    """A loopback port with a real connection behind it, as every loopback client has (CAL-014)."""
    with (
        socket.create_server(("127.0.0.1", 0)) as server,
        socket.create_connection(server.getsockname()) as connection,
    ):
        yield connection.getsockname()[1]


def loopback(s: Site, built: Path, held: int) -> FeedClient:
    """The app, asked by a loopback client that holds a real connection."""
    context = dataclasses.replace(s.context(), built=built)
    return FeedClient(
        create_web_app(context), base_url=ORIGIN, client=("127.0.0.1", held), follow_redirects=False
    )


@pytest.fixture
def app(s: Site, built: Path, held: int) -> Iterator[Any]:
    client = log_in(s, loopback(s, built, held))
    s.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/Amsterdam")
    yield client


@pytest.fixture
def port(s: Site, app: Any) -> int:
    chosen = spare_port()
    by = s.instance.attribution("user:alex")
    with s.instance.store.session() as session:
        session.set_setting(PUBLIC_PORT_SETTING, str(chosen), by)
    return chosen


@pytest.fixture
def fake(tmp_path: Path) -> FakeTailscale:
    return FakeTailscale(tmp_path)


@pytest.fixture
def reached() -> list[tuple[str, int]]:
    return []


@pytest.fixture
def listener(
    s: Site, port: int, fake: FakeTailscale, reached: list[tuple[str, int]]
) -> Iterator[PublicFeedListener]:
    """Wired as the runtime wires it: it follows every change of the public feeds."""

    def connect(host: str, to: int) -> socket.socket:
        reached.append((host, to))
        ours, theirs = socket.socketpair()
        threading.Thread(target=lambda: (time.sleep(0.5), theirs.close()), daemon=True).start()
        return ours

    publisher = TailscalePublisher(fake.root, bin_dir=fake.bin, connect=connect)
    found = PublicFeedListener(s.instance, "127.0.0.1", publisher)
    s.instance.calendar.on_public_change(found.sync)
    found.sync()
    yield found
    found.stop()


def post(client: Any, path: str, body: object = None) -> Any:
    return client.post(path, json=body, headers={"Origin": ORIGIN})


def go_public(app: Any, plain: bool = False, key: str | None = KEY) -> dict[str, Any]:
    body = {"public": True, "plain_titles": plain, "tailscale_key": key}
    answer = post(app, "/api/calendar/feed/public", body)
    assert answer.status_code == 200, answer.text
    return answer.json()


def token_of(url: str) -> str:
    return url.rsplit("/", 1)[1].removesuffix(".ics")


def internet(s: Site) -> FeedClient:
    """The feed-only listener's app, asked from a public address."""
    return FeedClient(feed_app(s.instance), client=(INTERNET, 50000))


@pytest.mark.spec("CAL-005.a")
def test_turned_on(s: Site, app: Any, port: int, listener: PublicFeedListener) -> None:
    assert not answers(port)
    body = go_public(app)
    wait(port, True)
    assert body["public_path"] == f"/feed/{token_of(body['url'])}.ics"
    assert body["feed"]["public"] is True and body["feed"]["has_key"] is True
    fetched = httpx.get(f"http://127.0.0.1:{port}/feed/{token_of(body['url'])}.ics")
    assert fetched.status_code == 200 and "VCALENDAR" in fetched.text
    (on,) = [e for e in events(s.instance, "calendar") if e.code == "calendar.public_on"]
    assert on.actor == "user:alex" and on.subject == "alex"


@pytest.mark.spec("CAL-005.b")
def test_off_by_default_and_off_again(
    s: Site, app: Any, port: int, listener: PublicFeedListener
) -> None:
    post(app, "/api/calendar/feed/new")
    assert not listener.running and not answers(port)
    go_public(app)
    wait(port, True)
    answer = post(app, "/api/calendar/feed/public", {"public": False})
    assert answer.status_code == 200 and answer.json()["feed"]["public"] is False
    wait(port, False)
    assert not listener.running
    assert "calendar.public_off" in [e.code for e in events(s.instance, "calendar")]
    go_public(app)
    wait(port, True)
    post(app, "/api/calendar/feed/off")
    wait(port, False)


@pytest.mark.spec("CAL-005.c")
def test_a_new_link_kills_the_old_one(s: Site, app: Any) -> None:
    old = token_of(go_public(app)["url"])
    renewed = post(app, "/api/calendar/feed/new").json()
    new = token_of(renewed["url"])
    assert renewed["public_path"] == f"/feed/{new}.ics"
    feed = internet(s)
    assert feed.get(f"/feed/{old}.ics").status_code == 404
    answer = feed.get(f"/feed/{new}.ics")
    assert answer.status_code == 200 and "VCALENDAR" in answer.text


@pytest.mark.spec("CAL-006.a")
def test_from_the_internet(s: Site, app: Any) -> None:
    token = token_of(go_public(app)["url"])
    answer = internet(s).get(f"/feed/{token}.ics")
    assert answer.status_code == 200
    assert answer.headers["content-type"].startswith("text/calendar")
    (fetch,) = [e for e in events(s.instance, "calendar") if e.code == "calendar.fetched_public"]
    assert fetch.facts["client"] == INTERNET and fetch.at == s.clock()


@pytest.mark.spec("CAL-006.a")
def test_only_a_public_feed_and_at_most_60_an_hour(s: Site, app: Any) -> None:
    home_only = token_of(post(app, "/api/calendar/feed/new").json()["url"])
    feed = internet(s)
    assert feed.get(f"/feed/{home_only}.ics").status_code == 404
    token = token_of(go_public(app)["url"])
    for _ in range(60):
        assert feed.get(f"/feed/{token}.ics").status_code == 200
    assert feed.get(f"/feed/{token}.ics").status_code == 429
    s.clock.now = WED.replace(hour=10, minute=1)
    assert feed.get(f"/feed/{token}.ics").status_code == 200


@pytest.mark.spec("CAL-006.b")
@pytest.mark.parametrize(
    "path", ["/", "/login", "/api/today", "/api/shell", "/assets/app.js", "/feed/made-up.ics"]
)
def test_nothing_else(s: Site, app: Any, path: str) -> None:
    go_public(app)
    answer = internet(s).get(path)
    assert answer.status_code == 404
    assert answer.text == "404"


@pytest.mark.spec("CAL-006.b")
def test_other_methods(s: Site, app: Any) -> None:
    token = token_of(go_public(app)["url"])
    feed = internet(s)
    assert feed.post(f"/feed/{token}.ics").status_code == 405
    assert feed.delete(f"/feed/{token}.ics").status_code == 405
    assert feed.post("/api/firstrun/login").status_code == 404


@pytest.mark.spec("CAL-007.a")
def test_titles_hidden(s: Site, app: Any) -> None:
    s.instance.events.add(
        "alex", home(s), "Parents' evening", "2026-12-09", "16:00", "16:30", "De Regenboog"
    )
    token = token_of(go_public(app, plain=True)["url"])
    (public,) = events_of(internet(s).get(f"/feed/{token}.ics").content)
    (own,) = events_of(s.client().get(f"/calendar/{token}.ics").content)
    assert (public.summary, own.summary) == ("autodo", "Parents' evening")
    assert (public.start, public.end) == (own.start, own.end)
    assert "LOCATION" not in public.keys and "LOCATION" in own.keys
    codes = [e.code for e in events(s.instance, "calendar")]
    assert "calendar.plain_on" in codes


@pytest.mark.spec("WEB-002.c")
def test_the_public_feed_does_not_open_the_app(s: Site, app: Any) -> None:
    token = token_of(go_public(app)["url"])
    for path in (f"/feed/{token}.ics", f"/calendar/{token}.ics"):
        answer = s.client(INTERNET).get(path)
        assert answer.status_code == 403 and "VCALENDAR" not in answer.text


# ── Tailscale publishes it (CAL-009, CAL-010, CAL-011) ──────────────────────
def feed(app: Any) -> dict[str, Any]:
    answer = app.get("/api/calendar/feed")
    assert answer.status_code == 200
    return answer.json()


@pytest.mark.spec("CAL-009.a")
def test_tailscale_up_with_the_switch(
    s: Site, app: Any, port: int, fake: FakeTailscale, listener: PublicFeedListener
) -> None:
    body = go_public(app)
    listener.wait()
    commands = fake.commands()
    (up,) = [c for c in commands if c[0] == "up"]
    assert "--hostname=autodo-feed" in up
    (key_arg,) = [a for a in up if a.startswith("--auth-key=file:")]
    assert not Path(key_arg.removeprefix("--auth-key=file:")).exists()
    assert fake.keys() == [KEY]
    assert ["funnel", "--bg", "--https=443", f"http://127.0.0.1:{port}"] in commands
    shown = feed(app)
    assert shown["public_host"] == FEED_HOST and shown["public_problem"] is None
    url = f"https://{shown['public_host']}{body['public_path']}"
    assert url == f"https://autodo-feed.example-tailnet.ts.net/feed/{token_of(body['url'])}.ics"
    (up_event,) = [e for e in events(s.instance, "calendar") if e.code == "calendar.funnel_up"]
    assert up_event.facts["host"] == FEED_HOST


@pytest.mark.spec("CAL-009.b")
def test_tailscale_down_with_the_switch(
    s: Site,
    app: Any,
    built: Path,
    held: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    sam = log_in(s, loopback(s, built, held), "sam")
    go_public(app)
    go_public(sam)
    listener.wait()
    assert listener.publisher.running
    post(app, "/api/calendar/feed/public", {"public": False})
    assert listener.publisher.running and feed(app)["public_host"] == FEED_HOST
    post(sam, "/api/calendar/feed/off")
    assert not listener.publisher.running
    assert fake.commands()[-1] == ["serve", "reset"]
    assert feed(app)["public_host"] is None
    codes = [e.code for e in events(s.instance, "calendar")]
    assert "calendar.funnel_down" in codes


@pytest.mark.spec("CAL-009.c")
def test_tailscale_only_through_the_proxy(
    app: Any, fake: FakeTailscale, listener: PublicFeedListener, reached: list[tuple[str, int]]
) -> None:
    go_public(app)
    listener.wait()
    (daemon,) = fake.calls("tailscaled")
    assert "--no-logs-no-support" in daemon["args"]
    assert "--tun=userspace-networking" in daemon["args"]
    assert daemon["env"]["TS_DEBUG_ALWAYS_USE_DERP"] == "true"
    proxy = daemon["env"]["HTTPS_PROXY"]
    assert proxy.startswith("http://127.0.0.2:") and daemon["env"]["HTTP_PROXY"] == proxy
    host, port = proxy.removeprefix("http://").split(":")
    said: dict[str, bytes] = {}
    for name in (
        "controlplane.tailscale.com",
        "derp3.tailscale.com",
        "acme-v02.api.letsencrypt.org",
        "example.com",
        "llm.example.com",
    ):
        with socket.create_connection((host, int(port))) as sock:
            sock.sendall(f"CONNECT {name}:443 HTTP/1.1\r\n\r\n".encode())
            said[name] = sock.recv(100)
    assert said["controlplane.tailscale.com"].startswith(b"HTTP/1.1 200")
    assert said["derp3.tailscale.com"].startswith(b"HTTP/1.1 200")
    assert said["acme-v02.api.letsencrypt.org"].startswith(b"HTTP/1.1 200")
    assert said["example.com"].startswith(b"HTTP/1.1 403")
    assert said["llm.example.com"].startswith(b"HTTP/1.1 403")
    assert reached == [
        ("controlplane.tailscale.com", 443),
        ("derp3.tailscale.com", 443),
        ("acme-v02.api.letsencrypt.org", 443),
    ]


@pytest.mark.spec("CAL-010.a")
def test_the_key_is_asked_once(
    s: Site,
    app: Any,
    built: Path,
    held: int,
    fake: FakeTailscale,
    listener: PublicFeedListener,
) -> None:
    asked = post(app, "/api/calendar/feed/public", {"public": True, "plain_titles": False})
    assert asked.status_code == 422
    assert asked.json()["error"]["fields"] == {"tailscale_key": "needed"}
    assert feed(app)["public"] is False and feed(app)["has_key"] is False
    assert not listener.publisher.running
    go_public(app, key=KEY)
    assert feed(app)["public"] is True
    sam = log_in(s, loopback(s, built, held), "sam")
    assert go_public(sam, key=None)["feed"]["public"] is True
    listener.wait()
    assert fake.keys() == [KEY]


@pytest.mark.spec("CAL-010.b")
def test_the_key_is_never_shown(
    s: Site,
    app: Any,
    fake: FakeTailscale,
    listener: PublicFeedListener,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    fake.refuse_keys()
    seen = [go_public(app)]
    listener.wait()
    assert fake.keys() == [KEY]
    seen.append(feed(app))
    assert seen[-1]["public_problem"] == "key_refused"
    for path in (
        "/api/office/connections",
        "/api/office/installation/changes",
        "/api/office/installation/health",
    ):
        answer = app.get(path)
        assert answer.status_code == 200, path
        seen.append(answer.json())
    assert seen[2]["tailscale"]["state"] == "needs_you"
    assert KEY not in str(seen)
    assert KEY not in caplog.text
    assert KEY not in str([(e.code, e.facts, e.subject) for e in events(s.instance, "calendar")])


@pytest.mark.spec("CAL-011.a")
def test_health_says_funnel_is_not_allowed(
    s: Site, app: Any, fake: FakeTailscale, listener: PublicFeedListener
) -> None:
    fake.no_funnel()
    go_public(app)
    listener.wait()
    (check,) = [r for r in HealthService(s.instance).run().results if r.name == "calendar-feed"]
    assert check.status is Status.WARN
    assert [said.code for said in check.says] == ["feed.funnel_not_allowed"]
    assert "https://autodo.now/docs/calendar-feed" in check.hint
    assert feed(app)["public_problem"] == "funnel_not_allowed"


# ── Paused from Connections (CAL-013) ───────────────────────────────────────
def pause(app: Any, paused: bool) -> None:
    answer = app.put(
        "/api/office/connections/tailscale/paused",
        json={"paused": paused},
        headers={"Origin": ORIGIN},
    )
    assert answer.status_code == 200, answer.text


def tailscale_row(app: Any) -> dict[str, Any]:
    answer = app.get("/api/office/connections")
    assert answer.status_code == 200
    return dict(answer.json()["tailscale"])


@pytest.mark.spec("CAL-013.a")
def test_paused_from_connections(
    s: Site, app: Any, port: int, fake: FakeTailscale, listener: PublicFeedListener
) -> None:
    go_public(app)
    listener.wait()
    wait(port, True)
    assert tailscale_row(app)["paused"] is False
    pause(app, True)
    wait(port, False)
    assert not listener.publisher.running
    assert fake.commands()[-1] == ["serve", "reset"]
    shown = feed(app)
    assert shown["public"] is True and shown["public_host"] is None
    assert shown["public_problem"] == "paused"
    row = tailscale_row(app)
    assert row["paused"] is True and row["host"] is None and row["state"] == "fine"
    (paused,) = [e for e in events(s.instance, "calendar") if e.code == "calendar.paused"]
    assert paused.actor == "user:alex" and paused.subject == "alex"


@pytest.mark.spec("CAL-013.b")
def test_on_again_with_the_same_link(
    s: Site, app: Any, port: int, fake: FakeTailscale, listener: PublicFeedListener
) -> None:
    body = go_public(app)
    listener.wait()
    pause(app, True)
    wait(port, False)
    pause(app, False)
    wait(port, True)
    listener.wait()
    assert len([c for c in fake.commands() if c[0] == "up"]) == 2
    assert fake.keys()[-1] == KEY
    assert ["funnel", "--bg", "--https=443", f"http://127.0.0.1:{port}"] in fake.commands()
    fetched = httpx.get(f"http://127.0.0.1:{port}{body['public_path']}")
    assert fetched.status_code == 200 and "VCALENDAR" in fetched.text
    shown = feed(app)
    assert shown["public_host"] == FEED_HOST and shown["public_problem"] is None
    assert tailscale_row(app)["paused"] is False
    assert "calendar.resumed" in [e.code for e in events(s.instance, "calendar")]


@pytest.mark.spec("CAL-013.b")
def test_a_new_key_keeps_the_pause(s: Site, app: Any, listener: PublicFeedListener) -> None:
    go_public(app)
    listener.wait()
    pause(app, True)
    answer = app.put(
        "/api/office/connections/tailscale",
        json={"key": "tskey-" + "auth-test-9876543210"},
        headers={"Origin": ORIGIN},
    )
    assert answer.status_code == 200
    assert tailscale_row(app)["paused"] is True and not listener.publisher.running


@pytest.mark.spec("CAL-013.c")
def test_paused_is_healthy(s: Site, app: Any, listener: PublicFeedListener) -> None:
    go_public(app)
    listener.wait()
    pause(app, True)
    (check,) = [r for r in HealthService(s.instance).run().results if r.name == "calendar-feed"]
    assert check.status is Status.OK
    assert [said.code for said in check.says] == ["feed.paused"]


@pytest.mark.spec("EVT-014.c")
def test_details_never_in_the_feed(s: Site, app: Any) -> None:
    flight(s)
    token = token_of(go_public(app)["url"])
    for feed in (
        internet(s).get(f"/feed/{token}.ics").content,
        s.client().get(f"/calendar/{token}.ics").content,
    ):
        (found,) = events_of(feed)
        assert found.summary == "Flight EX 1693 to Lisbon"
        for secret in (b"K7QX2M", b"Lands at 09:20", b"airline.example.com"):
            assert secret not in feed


@pytest.fixture
def served(s: Site, built: Path) -> Iterator[int]:
    """The app on a real loopback port, so its clients are real connections (CAL-014)."""
    context = dataclasses.replace(s.context(), built=built)
    config = uvicorn.Config(create_web_app(context), port=0, log_level="warning", log_config=None)
    with serving(uvicorn.Server(config)) as port:
        yield port


def get(path: str = "/") -> bytes:
    return f"GET {path} HTTP/1.1\r\nHost: testserver\r\nConnection: close\r\n\r\n".encode()


def status(reply: bytes) -> int:
    return int(reply.split(b" ", 2)[1]) if reply.startswith(b"HTTP/1.1 ") else 0


def locally(port: int, send: bytes) -> bytes:
    """What a client of the app's own gets back when it sends ``send`` to the loopback ``port``."""
    with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
        try:
            sock.sendall(send)
            return sock.recv(100)
        except OSError:
            return b""


def proxy_of(fake: FakeTailscale) -> int:
    (daemon,) = fake.calls("tailscaled")
    return int(daemon["env"]["HTTPS_PROXY"].rsplit(":", 1)[1])


CONNECT = b"CONNECT controlplane.tailscale.com:443 HTTP/1.1\r\n\r\n"


@pytest.mark.spec("CAL-014.a")
def test_a_tailnet_device_is_refused(
    app: Any, served: int, fake: FakeTailscale, listener: PublicFeedListener
) -> None:
    go_public(app)
    listener.wait()
    assert status(fake.forward(served, get())) == 403
    assert status(locally(served, get())) not in (0, 403)


@pytest.mark.spec("CAL-014.b")
def test_a_local_client_is_served(
    app: Any, served: int, port: int, fake: FakeTailscale, listener: PublicFeedListener
) -> None:
    before = status(locally(served, get()))
    assert before not in (0, 403)
    body = go_public(app)
    listener.wait()
    assert app.get("/api/calendar/feed").status_code == 200
    assert status(locally(served, get())) == before
    wait(port, True)
    fetched = httpx.get(f"http://127.0.0.1:{port}/feed/{token_of(body['url'])}.ics")
    assert fetched.status_code == 200 and "VCALENDAR" in fetched.text
    assert fake.asked() == []


@pytest.fixture
def helper_proxy() -> Iterator[int]:
    """The port of a proxy autodo runs for another helper program, on the loopback."""

    def connect(host: str, to: int) -> socket.socket:
        ours, theirs = socket.socketpair()
        threading.Thread(target=lambda: (time.sleep(0.5), theirs.close()), daemon=True).start()
        return ours

    with ConnectProxy(Allowlist(TAILSCALE_HOSTS, "a helper"), connect) as proxy:
        yield int(proxy.url.rsplit(":", 1)[1])


@pytest.mark.spec("CAL-014.c")
def test_the_proxy_refuses_a_tailnet_device(
    app: Any,
    fake: FakeTailscale,
    listener: PublicFeedListener,
    helper_proxy: int,
    tmp_path: Path,
) -> None:
    go_public(app)
    listener.wait()
    assert locally(helper_proxy, CONNECT).startswith(b"HTTP/1.1 200")
    assert fake.forward(helper_proxy, CONNECT) == b""
    assert fake.forward(proxy_of(fake), CONNECT) == b""
    listener.publisher.feed.proc = tmp_path / "no-proc"
    assert locally(helper_proxy, CONNECT) == b""
    assert fake.asked() == []


@pytest.mark.spec("CAL-014.f")
def test_tailscale_reaches_the_internet_through_its_proxy(
    app: Any, fake: FakeTailscale, listener: PublicFeedListener, reached: list[tuple[str, int]]
) -> None:
    go_public(app)
    listener.wait()
    assert fake.egress(CONNECT).startswith(b"HTTP/1.1 200")
    assert ("controlplane.tailscale.com", 443) in reached
    assert fake.egress(CONNECT.replace(b"controlplane.tailscale.com", b"example.com")).startswith(
        b"HTTP/1.1 403"
    )


@pytest.mark.spec("CAL-014.d")
def test_a_burst_of_local_requests_is_served(
    app: Any, served: int, fake: FakeTailscale, listener: PublicFeedListener
) -> None:
    go_public(app)
    listener.wait()
    with ThreadPoolExecutor(30) as pool:
        answers = list(pool.map(lambda _: status(locally(served, get())), range(30)))
    assert all(found not in (0, 403) for found in answers), answers
    assert fake.asked() == []


# ── the internet's door stays narrow (CAL-015, CAL-016) ─────────────────────
def ask(port: int, request: bytes, wait_for: float = 2.0) -> bytes:
    """Send raw bytes to the listener and read until it closes or ``wait_for`` passes."""
    with socket.create_connection(("127.0.0.1", port)) as sock:
        sock.settimeout(wait_for)
        sock.sendall(request)
        reply = b""
        try:
            while chunk := sock.recv(65536):
                reply += chunk
        except TimeoutError:
            pass
        return reply


SAFE = {
    "x-content-type-options": "nosniff",
    "cache-control": "no-store",
    "referrer-policy": "no-referrer",
    "content-security-policy": "default-src 'none'",
}


@pytest.mark.spec("CAL-015.a")
def test_made_up_links_leave_nothing_behind(s: Site, app: Any) -> None:
    token = token_of(go_public(app)["url"])
    door = feed_app(s.instance)
    feed = FeedClient(door, client=(INTERNET, 50000))
    for n in range(1000):
        assert feed.get(f"/feed/made-up-{n}.ics").status_code == 404
    limit = door.state.limit
    assert len(limit) == 0
    for _ in range(60):
        assert feed.get(f"/feed/{token}.ics").status_code == 200
    assert feed.get(f"/feed/{token}.ics").status_code == 429
    assert len(limit) == 1


@pytest.mark.spec("CAL-015.b")
def test_no_redirect_and_no_name_from_the_client(
    s: Site, app: Any, listener: PublicFeedListener
) -> None:
    s.instance.todos.add("alex", home(s), "Sign the daycare renewal", "2026-12-11")
    token = token_of(go_public(app)["url"])
    listener.wait()
    feed = internet(s)
    slash = feed.get(f"/feed/{token}.ics/", follow_redirects=False)
    assert slash.status_code == 404 and "location" not in slash.headers
    served = feed.get(f"/feed/{token}.ics", headers={"Host": "evil.example"})
    assert served.status_code == 200
    # Not open on the tailnet, the app has no address there: only the feed's own name is left.
    assert f"https://{FEED_HOST}/card/todo:" in served.text and "evil.example" not in served.text
    for answer in (slash, served):
        assert {k: answer.headers.get(k) for k in SAFE} == SAFE


@pytest.mark.spec("CAL-015.c")
def test_slow_and_many_clients(
    app: Any, port: int, listener: PublicFeedListener, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert (public_feed.REQUEST_SECONDS, public_feed.CONNECTIONS) == (10.0, 16)
    token = token_of(go_public(app)["url"])
    wait(port, True)
    whole = f"GET /feed/{token}.ics HTTP/1.1\r\nHost: a\r\nConnection: close\r\n\r\n".encode()
    until(lambda: listener.connections == 0, "the probes stayed open")
    idle = [socket.create_connection(("127.0.0.1", port)) for _ in range(15)]
    try:
        until(lambda: listener.connections == 15, "the idle connections never arrived")
        assert ask(port, whole).startswith(b"HTTP/1.1 200")
        idle.append(socket.create_connection(("127.0.0.1", port)))
        until(lambda: listener.connections == 16, "the last idle connection never arrived")
        assert ask(port, whole).startswith(b"HTTP/1.1 503")
    finally:
        for sock in idle:
            sock.close()
    monkeypatch.setattr(public_feed, "REQUEST_SECONDS", 0.5)
    started = time.monotonic()
    assert ask(port, b"GET /feed/", wait_for=5) == b""
    assert time.monotonic() - started < 3


@pytest.mark.spec("CAL-016.a")
def test_funnel_only_to_the_listener_once_it_listens(
    port: int,
    app: Any,
    fake: FakeTailscale,
    listener: PublicFeedListener,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(public_feed, "RETRY_SECONDS", 0.2)
    with socket.create_server(("127.0.0.1", port)):
        go_public(app)
        listener.wait()
        assert not listener.running and not listener.publisher.running
        assert not [c for c in fake.commands() if c[0] in ("funnel", "serve")]
    until(lambda: listener.publisher.running, "Tailscale never came up once the port was free")
    listener.wait()
    commands = fake.commands()
    reset = commands.index(["serve", "reset"])
    assert commands.index(["funnel", "--bg", "--https=443", f"http://127.0.0.1:{port}"]) > reset
    assert listener.running
