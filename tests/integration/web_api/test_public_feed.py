"""The public calendar feed for Proton or Google Calendar (calendar-export, web-access).

CAL-005.a/b/c, CAL-006.a/b, CAL-007.a, WEB-002.c: the feed-only listener and its switches. The
listener runs for real on a free port; the internet is a ``client`` address. Synthetic only.
"""

from __future__ import annotations

import socket
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from starlette.testclient import TestClient as FeedClient

from autodo.adapters.web.public_feed import PublicFeedListener, feed_app
from autodo.settings.calendar import PUBLIC_PORT_SETTING
from autodo.settings.region import TIME_ZONE_SETTING
from tests.fixtures.followups import events
from tests.fixtures.ics import events as events_of
from tests.fixtures.site import ORIGIN, Site
from tests.integration.web_api.conftest import app_client, log_in
from tests.integration.web_api.test_calendar_api import WED, home

INTERNET = "203.0.113.7"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def answers(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.2)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def wait(port: int, up: bool) -> None:
    for _ in range(100):
        if answers(port) == up:
            return
        time.sleep(0.05)
    raise AssertionError(f"port {port} {'never opened' if up else 'stayed open'}")


@pytest.fixture
def s(site: Site) -> Site:
    site.clock.now = WED
    return site


@pytest.fixture
def app(s: Site, built: Path) -> Iterator[Any]:
    client = log_in(s, app_client(s, built))
    s.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/Amsterdam")
    yield client


@pytest.fixture
def port(s: Site, app: Any) -> int:
    chosen = free_port()
    by = s.instance.attribution("user:alex")
    with s.instance.store.session() as session:
        session.set_setting(PUBLIC_PORT_SETTING, str(chosen), by)
    return chosen


@pytest.fixture
def listener(s: Site, port: int) -> Iterator[PublicFeedListener]:
    """Wired as the runtime wires it: it follows every change of the public feeds."""
    found = PublicFeedListener(s.instance, "127.0.0.1")
    s.instance.calendar.on_public_change(found.sync)
    found.sync()
    yield found
    found.stop()


def post(client: Any, path: str, body: object = None) -> Any:
    return client.post(path, json=body, headers={"Origin": ORIGIN})


def go_public(app: Any, plain: bool = False) -> dict[str, Any]:
    answer = post(app, "/api/calendar/feed/public", {"public": True, "plain_titles": plain})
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
    assert body["public_url"].endswith(f":8443/feed/{token_of(body['url'])}.ics")
    assert body["feed"]["public"] is True
    assert body["feed"]["funnel"] == f"tailscale funnel --bg --https=8443 http://127.0.0.1:{port}"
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
    assert renewed["public_url"].endswith(f"/feed/{new}.ics")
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
