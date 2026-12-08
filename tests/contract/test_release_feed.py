"""What the release check sends to autodo.now, and nothing else (REL-018.a, REL-018.c, REL-019.c).

The network is a recording stand-in; no request leaves the test.
"""

from __future__ import annotations

import httpx2
import pytest

from autodo.adapters.net.onehost import Refused
from autodo.adapters.net.release_feed import HOST, MAX_BYTES, client, parse
from autodo.ports.releases import FeedFailed, Listed
from tests.fixtures.releases import Network, feed, releases_json


@pytest.mark.spec("REL-018.a")
def test_exactly_one_anonymous_request() -> None:
    network = Network().serve(releases_json("1.2.0", "1.3.0-rc.1"))
    found = feed(network).latest()
    assert found == {
        "stable": Listed("1.2.0", "https://autodo.now/changelog/#v1.2.0"),
        "next": Listed("1.3.0-rc.1", "https://autodo.now/changelog/#v1.3.0-rc.1"),
    }
    [request] = network.requests
    assert request.method == "GET"
    assert str(request.url) == "https://autodo.now/releases.json"
    assert request.url.query == b""
    assert request.headers["user-agent"] == "autodo"
    assert "cookie" not in request.headers and "authorization" not in request.headers
    sent = str(request.url) + "".join(f"{k}:{v}" for k, v in request.headers.items())
    for private in ("1.0.0", "rc", "alex", "laptop"):
        assert private not in sent


@pytest.mark.spec("REL-018.c")
def test_other_hosts_are_refused_before_sending() -> None:
    network = Network().serve(b"{}")
    with client(network) as http:
        for url in ("https://other.example.net/releases.json", f"http://{HOST}/releases.json"):
            with pytest.raises(Refused):
                http.get(url)
    assert network.requests == []


@pytest.mark.spec("REL-018.c")
def test_redirects_are_refused() -> None:
    away = httpx2.Response(302, headers={"location": "https://other.example.net/releases.json"})
    network = Network().serve(away)
    with pytest.raises(FeedFailed, match=r"other\.example\.net"):
        feed(network).latest()
    assert [r.url.host for r in network.requests] == [HOST]
    same = httpx2.Response(301, headers={"location": "/elsewhere.json"})
    with pytest.raises(FeedFailed, match="301"):
        feed(Network().serve(same)).latest()


@pytest.mark.spec("REL-019.c")
@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        (httpx2.Response(503), "HTTP status 503"),
        (httpx2.Response(200, content=b"<html>"), "not valid JSON"),
        (httpx2.Response(200, content=b'{"versions": []}'), "lists no channels"),
        (httpx2.Response(200, content=b"{" + b" " * MAX_BYTES + b"}"), "larger than 64 KiB"),
    ],
)
def test_unusable_answers_fail_with_a_reason(answer: httpx2.Response, reason: str) -> None:
    with pytest.raises(FeedFailed, match=reason):
        feed(Network().serve(answer)).latest()


@pytest.mark.spec("REL-019.c")
def test_a_timeout_fails_with_a_reason() -> None:
    class Slow(httpx2.BaseTransport):
        def handle_request(self, request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ReadTimeout("slow", request=request)

    from autodo.adapters.net.release_feed import AutodoNowFeed

    with pytest.raises(FeedFailed, match="10 seconds"):
        AutodoNowFeed(Slow()).latest()


def test_a_missing_channel_is_left_out() -> None:
    assert parse(b'{"channels": {"stable": null, "next": {"version": "1.0.0-rc.1"}}}') == {}
