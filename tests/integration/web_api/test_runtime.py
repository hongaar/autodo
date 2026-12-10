"""Who may reach the app, its liveness probe and claiming an unclaimed instance, through the app.

CTR-005.a/b/c, CTR-007.a/b, CTR-008.b/c/d. Synthetic only: documentation and loopback addresses.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from autodo.adapters.setup_token import SetupToken
from tests.fixtures.container import GATEWAY
from tests.fixtures.instance import PASSWORD
from tests.fixtures.site import ORIGIN, Site
from tests.integration.web_api.conftest import app_client

H = {"Origin": ORIGIN}


def entry(site: Site, address: str) -> Any:
    return site.client(address).get("/login")


# ── CTR-005 who may connect ─────────────────────────────────────────────────
@pytest.mark.spec("CTR-005.a")
def test_lan_off_serves_only_this_computer(site: Site) -> None:
    for address in ("127.0.0.1", "::1", GATEWAY):
        assert entry(site, address).status_code == 200, address
    for address in ("192.168.1.20", "172.17.0.9", "10.0.0.5", "203.0.113.7"):
        refused = entry(site, address)
        assert refused.status_code == 403, address
        assert "<script" not in refused.text
        assert site.client(address).get("/healthz").status_code == 403
        assert site.client(address).get("/api/shell").status_code == 403


@pytest.mark.spec("CTR-005.b")
def test_lan_on_applies_web_002(site: Site) -> None:
    site.logged_in()  # unlock
    site.instance.set_web("alex", True, "")
    assert entry(site, "192.168.1.20").status_code == 200
    assert entry(site, GATEWAY).status_code == 200
    refused = entry(site, "203.0.113.7")
    assert refused.status_code == 403 and "<script" not in refused.text


@pytest.mark.spec("CTR-005.c")
def test_lan_off_on_wslc_serves_its_link_local_forwarder(site: Site) -> None:
    site.runtime = "wslc"
    for address in ("169.254.73.254", "127.0.0.1", GATEWAY):
        assert entry(site, address).status_code == 200, address
    for address in ("192.168.1.20", "203.0.113.7"):
        assert entry(site, address).status_code == 403, address
    site.runtime = ""
    assert entry(site, "169.254.73.254").status_code == 403


@pytest.mark.spec("CTR-005.c")
def test_the_launcher_reports_the_runtime() -> None:
    from autodo.adapters.container.layout import ContainerLayout

    assert ContainerLayout.from_env({"AUTODO_RUNTIME": "wslc"}).runtime == "wslc"
    assert ContainerLayout.from_env({}).runtime == ""


# ── CTR-007 the liveness probe ──────────────────────────────────────────────
@pytest.mark.spec("CTR-007.a")
def test_healthz_reports_only_ok(fresh: Site, site: Site) -> None:
    for s in (fresh, site):
        response = s.client().get("/healthz")
        assert response.status_code == 200
        assert response.text.replace(" ", "") == '{"status":"ok"}'
        assert "default-src 'self'" in response.headers["Content-Security-Policy"]
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["Referrer-Policy"] == "same-origin"


@pytest.mark.spec("CTR-007.b")
def test_healthz_unhealthy_when_the_scheduler_stopped(site: Site) -> None:
    site.healthy[0] = False
    response = site.client().get("/healthz")
    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy"}


# ── CTR-008 claiming ────────────────────────────────────────────────────────
@pytest.mark.spec("CTR-008.b")
def test_unclaimed_instance_redirects_to_setup(fresh: Site) -> None:
    fresh.setup.issue()
    client = fresh.client()
    for path in ("/", "/login"):
        response = client.get(path)
        assert response.status_code in (303, 307), path
        assert response.headers["location"] == "/setup", path
    shell = client.get("/api/shell")
    assert shell.status_code == 409 and shell.json() == {"error": {"code": "not_set_up"}}
    for path in ("/setup", "/tls", "/tls/autodo-ca.pem", "/healthz", "/assets/app.js"):
        assert client.get(path).status_code == 200, path


def token(client: Any, value: str) -> Any:
    return client.post("/api/firstrun/setup/token", json={"token": value}, headers=H)


@pytest.mark.spec("CTR-008.c")
def test_claiming_the_instance(fresh: Site, built: Path) -> None:
    client = app_client(fresh, built)
    assert token(client, fresh.setup.issue()).status_code == 200
    calls: list[tuple[str, str, dict[str, Any]]] = [
        ("POST", "/start", {"existing": False}),
        ("PUT", "/machine", {"computer": "alex-laptop", "language": "en"}),
        ("PUT", "/user", {"user": "alex", "password": PASSWORD, "password2": PASSWORD}),
    ]
    for method, path, body in calls:
        answer = client.request(method, f"/api/firstrun/setup{path}", json=body, headers=H)
        assert answer.status_code == 200, (path, answer.text)
    groups = client.get("/api/firstrun/setup").json()["sheet"]["groups"]
    done = client.post("/api/firstrun/setup/confirm", json={"last_group": groups[-1]}, headers=H)
    assert done.status_code == 200, done.text
    instance = fresh.instance
    assert instance.claimed() and instance.unlocked
    assert instance.paths.instance_file.exists() and instance.paths.db.exists()
    assert client.get("/api/shell").status_code == 200  # a session for alex
    assert client.get("/setup").status_code == 404
    assert token(fresh.client(), "ANY").status_code == 404
    assert not fresh.setup.pending()


@pytest.mark.spec("CTR-008.d")
def test_wrong_tokens_lock_setup(fresh: Site) -> None:
    right = fresh.setup.issue()
    client = fresh.client()
    for attempt in range(5):
        wrong = token(client, f"WRONG-{attempt}")
        assert wrong.status_code == 401, attempt
        assert wrong.json() == {"error": {"code": "wrong_token"}}
    locked = token(client, right)
    assert locked.status_code == 429 and locked.json() == {"error": {"code": "locked"}}
    assert {p.name for p in fresh.state.iterdir() if p.is_file()} <= {"setup.json"}
    restarted = SetupToken(fresh.state, fresh.clock)  # a restart issues a new token
    new = restarted.issue()
    fresh.setup = restarted
    assert token(fresh.client(), new).status_code == 429
    fresh.clock.advance(minutes=14)
    assert token(fresh.client(), new).status_code == 429
    fresh.clock.advance(minutes=2)
    assert token(fresh.client(), new).status_code == 200
