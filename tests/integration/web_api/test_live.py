"""The app's event stream and what announces a change (API-008, API-009). Synthetic only.

The test client hands over a streamed answer once it ends, so each stream here runs in a thread and
is ended by logging out or closing, after which its whole body is read.
"""

from __future__ import annotations

import dataclasses
import json
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from autodo.adapters.web.app import create_web_app
from autodo.core.health import CheckResult, HealthReport, Status
from autodo.instance import Instance
from autodo.notices import TOPICS
from tests.fixtures.sharing import Pair, add_todo, pair
from tests.fixtures.site import ORIGIN, Site, make_site

WAIT_S = 5.0


class Stream:
    """One tab's open stream at ``/api/shell/events``."""

    def __init__(self, client: Any, instance: Instance, tab: str) -> None:
        self.instance = instance
        self.answer: Any = None
        before = instance.notices.listening()
        self._thread = threading.Thread(
            target=lambda: setattr(self, "answer", client.get(f"/api/shell/events?tab={tab}")),
            daemon=True,
        )
        self._thread.start()
        until(lambda: instance.notices.listening() > before or self._thread.is_alive() is False)

    def body(self) -> str:
        self._thread.join(WAIT_S)
        assert not self._thread.is_alive(), "the stream did not end"
        return self.answer.text

    def stale(self) -> list[list[str]]:
        """The topics of every ``stale`` event, in order."""
        found: list[list[str]] = []
        for block in self.body().split("\n\n"):
            lines = block.splitlines()
            if "event: stale" in lines:
                data = next(line for line in lines if line.startswith("data: "))
                assert json.loads(data.removeprefix("data: ")).keys() == {"topics"}
                found.append(json.loads(data.removeprefix("data: "))["topics"])
        return found


def until(done: Callable[[], bool]) -> None:
    deadline = time.monotonic() + WAIT_S
    while not done():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.01)


def settle() -> None:
    """Let the stream gather the notices and send them (a quarter second)."""
    time.sleep(0.5)


def client_of(site: Site, keep_alive_s: float = 15.0) -> Any:
    from fastapi.testclient import TestClient

    context = dataclasses.replace(site.context(), keep_alive_s=keep_alive_s)
    return TestClient(
        create_web_app(context),
        base_url=ORIGIN,
        client=("127.0.0.1", 50000),
        follow_redirects=False,
    )


def logged_in(site: Site, keep_alive_s: float = 15.0, name: str = "alex") -> Any:
    client = client_of(site, keep_alive_s)
    assert site.login(client, name).status_code == 200
    return client


def post(client: Any, path: str, tab: str = "", body: object = None) -> Any:
    headers = {"Origin": ORIGIN, **({"X-Autodo-Tab": tab} if tab else {})}
    return client.post(path, json=body, headers=headers)


def home(site: Site) -> int:
    return next(s.id for s in site.instance.scopes.scopes() if s.name == "Household")


@pytest.mark.spec("API-008.a")
def test_no_session_no_stream(site: Site) -> None:
    answer = client_of(site).get("/api/shell/events")
    assert answer.status_code == 401
    assert answer.json() == {"error": {"code": "login_required"}}
    assert site.instance.notices.listening() == 0


@pytest.mark.spec("API-008.b", "API-008.d")
def test_only_topic_names_and_logging_out_ends_it(site: Site) -> None:
    app = logged_in(site)
    stream = Stream(app, site.instance, "tab-1")
    site.instance.notices.announce(["mail"])
    settle()
    assert post(app, "/api/shell/logout").status_code == 200
    events = stream.stale()  # each event's data holds topic names only
    assert any("mail" in topics for topics in events), events
    assert stream.answer.headers["content-type"].startswith("text/event-stream")
    assert site.instance.notices.listening() == 0


@pytest.mark.spec("API-008.c")
def test_keep_alive(site: Site) -> None:
    app = logged_in(site, keep_alive_s=0.05)
    stream = Stream(app, site.instance, "tab-1")
    time.sleep(0.3)
    site.instance.notices.end_all()
    assert ": keep-alive" in stream.body()
    assert stream.stale() == []


@pytest.mark.spec("API-009.a")
def test_a_new_health_problem(site: Site) -> None:
    failing = [False]

    def health() -> HealthReport:
        status = Status.FAIL if failing[0] else Status.OK
        return HealthReport((CheckResult("disk-space", status, ()),), site.clock())

    site.health = health
    app = logged_in(site)
    assert app.get("/api/today").status_code == 200  # the first report: no problems
    stream = Stream(app, site.instance, "tab-1")
    failing[0] = True
    site.clock.advance(minutes=6)
    assert app.get("/api/today").status_code == 200  # the checks run again
    settle()
    site.instance.notices.end_all()
    assert stream.stale() == [["today", "office"]]


@pytest.mark.spec("API-009.b")
def test_a_finished_mail_sync(site: Site) -> None:
    app = logged_in(site)
    stream = Stream(app, site.instance, "tab-1")
    site.instance.run_job("mail-sweep")
    settle()
    site.instance.notices.end_all()
    assert stream.stale() == [["today", "mail", "office"]]


def test_upkeep_jobs_leave_today_alone(site: Site) -> None:
    app = logged_in(site)
    stream = Stream(app, site.instance, "tab-1")
    site.instance.run_job("search-reindex")
    settle()
    site.instance.notices.end_all()
    assert stream.stale() == [["office"]]


@pytest.mark.spec("API-009.c")
def test_a_press_in_another_tab(site: Site) -> None:
    app = logged_in(site)
    found = site.instance.todos.add("alex", home(site), "Sign the daycare renewal")
    first = Stream(app, site.instance, "tab-1")
    second = Stream(app, site.instance, "tab-2")
    assert post(app, f"/api/today/cards/todo:{found}/done", "tab-1").status_code == 200
    settle()
    site.instance.notices.end_all()
    assert second.stale() == [["today"]]
    assert first.stale() == []


def test_a_refused_change_announces_nothing(site: Site) -> None:
    app = logged_in(site)
    stream = Stream(app, site.instance, "tab-1")
    assert post(app, "/api/today/cards/todo:999/done", "tab-2").status_code == 409
    settle()
    site.instance.notices.end_all()
    assert stream.stale() == []


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pair]:
    found = pair(tmp_path)
    yield found
    found.close()


@pytest.mark.spec("API-009.d")
def test_a_reader_takes_in_a_newer_copy(p: Pair) -> None:
    from tests.fixtures.instance import PASSWORD

    site = make_site(p.sam, p.clock)
    app = client_of(site)
    assert site.login(app, "sam", PASSWORD).status_code == 200
    stream = Stream(app, p.sam, "tab-1")
    add_todo(p.alex, "synthetic todo to take in")
    p.alex.run_job("sync")
    p.sam.run_job("sync")
    settle()
    p.sam.notices.end_all()
    assert list(TOPICS) in stream.stale()
