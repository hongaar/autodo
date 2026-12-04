"""Client allowlist, headers and cross-site protection (platform/web-access)."""

from __future__ import annotations

import re

import pytest

from autodo.adapters.state import save_settings
from autodo.adapters.web.app import create_web_app
from tests.fixtures.instance import PASSWORD
from tests.integration.web.conftest import ORIGIN, Site


@pytest.fixture
def lan(site: Site) -> Site:
    """WEB-002 is the client rule while LAN access is on (CTR-005.b)."""
    instance = site.instance
    save_settings(instance.paths, instance.settings.with_web(True, ()))
    instance.reload()
    return site


@pytest.mark.spec("WEB-002.a")
@pytest.mark.parametrize(
    "address", ["127.0.0.1", "::1", "192.168.1.20", "10.0.0.5", "172.16.4.4", "fd12::1", "fe80::1"]
)
def test_local_and_lan_clients_are_served(lan: Site, address: str) -> None:
    client = lan.client(address)
    assert client.get("/login").status_code == 200
    assert lan.login(client).status_code == 303  # type: ignore[attr-defined]
    assert client.get("/").status_code == 200


@pytest.mark.spec("WEB-002.b")
@pytest.mark.parametrize("address", ["203.0.113.7", "2001:db8::1"])
@pytest.mark.parametrize("path", ["/login", "/", "/static/app.css"])
def test_other_clients_are_refused(lan: Site, address: str, path: str) -> None:
    response = lan.client(address).get(path)
    assert response.status_code == 403
    assert response.text == "Forbidden"


@pytest.mark.spec("WEB-002.b")
def test_refused_clients_cannot_log_in(lan: Site) -> None:
    client = lan.client("203.0.113.7")
    assert lan.login(client).status_code == 403  # type: ignore[attr-defined]
    assert not lan.instance.unlocked
    without_runtime = create_web_app(lan.context().__class__(lan.instance))  # WEB-002 alone
    from fastapi.testclient import TestClient

    direct = TestClient(without_runtime, base_url=ORIGIN, client=("203.0.113.7", 1))
    assert direct.get("/login").status_code == 403


@pytest.mark.spec("WEB-003.a")
def test_security_headers(site: Site, fresh: Site) -> None:
    fresh.setup.issue()
    wizard = fresh.client()
    for path in ("/setup", "/tls"):
        response = wizard.get(path)
        assert response.headers["cache-control"] == "no-store", path
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    client = site.logged_in()
    pages = ("/login", "/recovery", "/", "/settings", "/users", "/audit", "/health")
    for path in (*pages, "/static/app.css", "/nope"):
        response = client.get(path)
        csp = response.headers["content-security-policy"]
        assert "default-src 'self'" in csp
        assert "frame-ancestors 'none'" in csp
        assert "unsafe-inline" not in csp
        assert response.headers["referrer-policy"] == "same-origin"
        assert response.headers["x-content-type-options"] == "nosniff"
        if path.startswith("/static/"):
            assert "no-store" not in response.headers.get("cache-control", "")
        else:
            assert response.headers["cache-control"] == "no-store"
    scripts = re.findall(r"<script([^>]*)>(.*?)</script>", client.get("/").text, re.S)
    assert scripts, "the chat panel loads its script"
    for attributes, body in scripts:
        assert re.search(r'src="/static/[\w.]+"', attributes), "no inline script"
        assert not body.strip()


@pytest.mark.spec("WEB-004.a")
@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "https://evil.example.com"},
        {},
        {"Referer": "https://evil.example.com/x"},
        {"Origin": "http://testserver"},
    ],
    ids=["foreign-origin", "no-origin-or-referer", "foreign-referer", "plain-http-origin"],
)
def test_cross_site_posts_are_refused(site: Site, headers: dict[str, str]) -> None:
    fresh = site.client()
    login = fresh.post("/login", data={"username": "alex", "password": PASSWORD}, headers=headers)
    assert login.status_code == 403
    assert "set-cookie" not in login.headers

    client = site.logged_in()
    app = client.app
    posts = sorted(
        {r.path for r in app.routes if "POST" in getattr(r, "methods", set())}  # type: ignore[attr-defined]
    )
    assert {"/login", "/logout", "/recovery", "/setup", "/users", "/settings/instance"} <= set(
        posts
    )
    for path in posts:
        target = path.replace("{name}", "sam").replace("{job}", "backup")
        response = client.post(target, data={"name": "evil", "lan": "on"}, headers=headers)
        assert response.status_code == 403, path
    page = client.get("/settings")
    assert page.status_code == 200
    assert site.instance.instance_name() == "alex-laptop"
    assert not site.instance.settings.lan
    assert [u.name for u in site.instance.users()] == ["alex", "sam"]


def test_same_origin_referer_is_accepted(site: Site) -> None:
    client = site.client()
    response = client.post(
        "/login",
        data={"username": "alex", "password": PASSWORD},
        headers={"Referer": f"{ORIGIN}/login"},
    )
    assert response.status_code == 303
