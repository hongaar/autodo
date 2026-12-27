"""Logins, sessions, recovery and who may reach the app (platform/users-and-audit, platform/vault,
platform/web-access), through the app and its API. Synthetic only."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from starlette.requests import Request

from autodo.adapters.state import save_settings
from autodo.adapters.web import cookies
from autodo.adapters.web.app import create_web_app
from autodo.instance import Instance
from tests.fixtures.instance import PASSWORD
from tests.fixtures.site import ORIGIN, Site
from tests.integration.web_api.conftest import app_client
from tests.integration.web_api.test_firstrun import call, to_sheet

ROOT = Path(__file__).resolve().parents[3]

NEW_PASSWORD = "a brand new passphrase"  # noqa: S105 - synthetic
HEADERS = {"Origin": ORIGIN}


def _events(site: Site) -> list[Any]:
    with site.instance.store.session() as session:
        return session.list_events(0, 500)


def _restart(site: Site) -> None:
    """Locked again with empty sessions, as after a container restart."""
    site.instance.close()
    site.instance = Instance(site.state, site.clock, site.instance.options)


def _shell(client: TestClient) -> int:
    return client.get("/api/shell").status_code


def logins(client: TestClient) -> list[str]:
    return [login["name"] for login in client.get("/api/office/installation").json()["logins"]]


# ── logging in (USR-004) ─────────────────────────────────────────────────────────
@pytest.mark.spec("USR-004.a")
def test_successful_login(site: Site) -> None:
    client = site.client()
    response = site.login(client)
    assert response.status_code == 200
    assert response.json() == {"to": "/"}
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{cookies.SESSION}_443=")
    for flag in ("HttpOnly", "Secure", "SameSite=strict"):
        assert flag.lower() in cookie.lower()
    assert client.get("/api/shell").json()["user"] == "alex"
    login = _events(site)[0]
    assert (login.kind, login.actor) == ("login", "user:alex")


@pytest.mark.spec("USR-004.b")
def test_failed_login(site: Site) -> None:
    answers = []
    for name, password in (("alex", "wrong password"), ("nobody", PASSWORD)):
        client = site.client()
        response = site.login(client, name, password)
        assert response.status_code == 401
        assert cookies.SESSION not in response.headers.get("set-cookie", "")
        assert _shell(client) == 401
        answers.append(response.json())
    assert answers[0] == answers[1] == {"error": {"code": "wrong_login"}}


@pytest.mark.spec("USR-004.c")
def test_lockout_after_repeated_failures(site: Site) -> None:
    for _ in range(5):
        assert site.login(site.client(), "alex", "wrong password").status_code == 401
    locked = site.login(site.client())
    assert locked.status_code == 429 and locked.json()["error"]["code"] == "locked"
    assert site.login(site.client(), "sam").status_code == 200
    _restart(site)
    assert site.login(site.client()).status_code == 429
    stored = (site.state / "lockout.json").read_text()
    assert PASSWORD not in stored and "wrong password" not in stored
    site.clock.advance(minutes=16)
    assert site.login(site.client()).status_code == 200


# ── sessions (USR-005) ───────────────────────────────────────────────────────────
@pytest.mark.spec("USR-005.a")
def test_screens_and_the_api_require_a_session(site: Site) -> None:
    client = site.client()
    for path in ("/", "/mail", "/office/installation"):
        response = client.get(path)
        assert response.status_code == 303, path
        assert response.headers["location"].startswith("/login?next=")
        assert "alex-laptop" not in response.text
    for path in (
        "/api/shell",
        "/api/today",
        "/api/office/installation",
        "/api/office/logbook",
    ):
        response = client.get(path)
        assert response.status_code == 401, path
        assert "alex-laptop" not in response.text
    for path in ("/login", "/recovery", "/tls", "/healthz", "/assets/app.css", "/api/tls"):
        assert client.get(path).status_code == 200, path


@pytest.mark.spec("USR-005.b")
def test_logout_ends_the_session(site: Site) -> None:
    client = site.logged_in()
    stolen = dict(client.cookies)
    assert client.post("/api/shell/logout", headers=HEADERS).status_code == 200
    thief = site.client()
    thief.cookies.update(stolen)
    assert _shell(thief) == 401
    assert _events(site)[0].kind == "logout"


@pytest.mark.spec("USR-005.c")
def test_expiry_and_restart(site: Site) -> None:
    client = site.logged_in()
    site.clock.advance(hours=12)
    assert _shell(client) == 401  # idle
    client = site.logged_in()
    for _ in range(8):  # active every 23 hours, but 7 days pass
        site.clock.advance(hours=23)
        client.get("/api/shell")
    assert _shell(client) == 401
    client = site.logged_in()
    kept = dict(client.cookies)
    _restart(site)
    after = site.client()
    after.cookies.update(kept)
    assert _shell(after) == 401


class Browser:
    """One browser: every address it opens shares its cookies, whatever the port."""

    def __init__(self) -> None:
        self.tabs: list[TestClient] = []

    def open(self, site: Site, address: str) -> TestClient:
        tab = TestClient(
            create_web_app(site.context()),
            base_url=address,
            client=("127.0.0.1", 50000),
            follow_redirects=False,
            headers={"Origin": address},
        )
        if self.tabs:
            tab.cookies.jar = self.tabs[0].cookies.jar
        self.tabs.append(tab)
        return tab

    def cookie_names(self) -> set[str]:
        return {cookie.name for cookie in self.tabs[0].cookies.jar}


def _log_in(tab: TestClient) -> None:
    login = {"user": "alex", "password": PASSWORD, "next": ""}
    assert tab.post("/api/firstrun/login", json=login).status_code == 200


@pytest.mark.spec("USR-013.a")
def test_two_instances_on_one_host_name(site: Site, fresh: Site) -> None:
    browser = Browser()
    first = browser.open(site, "https://localhost:8443")
    second = browser.open(fresh, "https://localhost:8444")
    _log_in(first)

    def step(method: str, path: str, body: dict[str, object]) -> None:
        answer = second.request(method, f"/api/firstrun/setup{path}", json=body)
        assert answer.status_code == 200, answer.text

    step("POST", "/token", {"token": fresh.setup.issue()})
    step("POST", "/start", {"existing": False})
    step("PUT", "/machine", {"computer": "alex-laptop", "language": "en"})
    step("PUT", "/user", {"user": "alex", "password": PASSWORD, "password2": PASSWORD})
    sheet = second.get("/api/firstrun/setup").json()["sheet"]
    step("POST", "/confirm", {"last_group": sheet["groups"][-1]})
    assert (_shell(first), _shell(second)) == (200, 200)

    assert second.post("/api/shell/logout").status_code == 200
    assert (_shell(first), _shell(second)) == (200, 401)
    _log_in(second)
    assert (_shell(first), _shell(second)) == (200, 200)
    assert browser.cookie_names() == {f"{cookies.SESSION}_8443", f"{cookies.SESSION}_8444"}


@pytest.mark.parametrize(
    ("host", "port"),
    [
        ("localhost:8443", "8443"),
        ("autodo.example.com", "443"),
        ("[::1]:8443", "8443"),
        ("[::1]", "443"),
        ("localhost:8443; Path=/", "443"),
        ("", "443"),
    ],
)
def test_the_port_in_a_cookie_name(host: str, port: str) -> None:
    request = Request({"type": "http", "headers": [(b"host", host.encode())]})
    assert cookies.name(request, cookies.SESSION) == f"{cookies.SESSION}_{port}"


# ── logins in This installation (USR-001 to USR-003) ───────────────────────
def add_login(client: TestClient, name: str, password: str, again: str) -> Any:
    body = {"name": name, "password": password, "password2": again}
    return client.post("/api/office/installation/logins", json=body, headers=HEADERS)


def set_password(client: TestClient, name: str, password: str) -> Any:
    body = {"password": password, "password2": password}
    return client.put(f"/api/office/installation/logins/{name}", json=body, headers=HEADERS)


def remove_login(client: TestClient, name: str) -> Any:
    return client.delete(f"/api/office/installation/logins/{name}", headers=HEADERS)


@pytest.mark.spec("USR-001.a")
def test_adding_a_user(site: Site) -> None:
    alex = site.logged_in()
    assert add_login(alex, "kim", PASSWORD, PASSWORD).status_code == 200
    assert "kim" in logins(alex)
    added = next(e for e in _events(site) if e.subject == "kim")
    assert added.actor == "user:alex"
    assert "kim" in site.instance.vault.header().users
    assert site.login(site.client(), "kim").status_code == 200


@pytest.mark.spec("USR-001.b")
@pytest.mark.parametrize(
    ("name", "password", "again"),
    [
        ("Kim!", PASSWORD, PASSWORD),
        ("sam", PASSWORD, PASSWORD),
        ("kim", "too short", "too short"),
        ("kim", PASSWORD, PASSWORD + "x"),
    ],
)
def test_invalid_users_are_rejected(site: Site, name: str, password: str, again: str) -> None:
    alex = site.logged_in()
    header = site.instance.vault.header_bytes()
    assert add_login(alex, name, password, again).status_code == 422
    assert site.instance.vault.header_bytes() == header
    assert [u.name for u in site.instance.users()] == ["alex", "sam"]


@pytest.mark.spec("USR-002.a")
def test_changing_a_password_ends_that_users_sessions(site: Site) -> None:
    sam = site.logged_in("sam")
    alex = site.logged_in("alex")
    assert set_password(alex, "sam", NEW_PASSWORD).status_code == 200
    assert _shell(sam) == 401
    assert _shell(alex) == 200
    assert site.login(site.client(), "sam", PASSWORD).status_code == 401
    assert site.login(site.client(), "sam", NEW_PASSWORD).status_code == 200
    event = next(e for e in _events(site) if e.kind == "password-set")
    assert (event.actor, event.subject) == ("user:alex", "sam")
    assert NEW_PASSWORD not in str(event.facts)


@pytest.mark.spec("USR-002.b")
def test_changing_your_own_password(site: Site) -> None:
    alex = site.logged_in("alex")
    assert set_password(alex, "alex", NEW_PASSWORD).status_code == 200
    assert _shell(alex) == 200
    assert site.login(site.client(), "alex", PASSWORD).status_code == 401
    assert site.login(site.client(), "alex", NEW_PASSWORD).status_code == 200


@pytest.mark.spec("USR-003.a")
def test_removing_a_user(site: Site) -> None:
    sam = site.logged_in("sam")
    sam.put("/api/settings/you.name", json={"value": "Sam"}, headers=HEADERS)
    alex = site.logged_in("alex")
    assert remove_login(alex, "sam").status_code == 200
    assert "sam" not in logins(alex)
    assert "sam" not in site.instance.vault.header().users
    assert _shell(sam) == 401
    assert site.login(site.client(), "sam").status_code == 401
    assert any(e.actor == "user:sam" for e in _events(site))


@pytest.mark.spec("USR-003.b")
def test_the_last_user_stays(site: Site) -> None:
    alex = site.logged_in("alex")
    assert remove_login(alex, "sam").status_code == 200
    assert remove_login(alex, "alex").status_code == 422
    assert site.instance.vault.header().users == ("alex",)
    assert _shell(alex) == 200


@pytest.mark.spec("USR-015.a")
def test_listing_events(site: Site) -> None:
    alex = site.logged_in("alex")
    add_login(alex, "kim", PASSWORD, PASSWORD)
    site.clock.advance(minutes=1)
    alex.put(
        "/api/office/installation/network", json={"lan": True, "hostnames": []}, headers=HEADERS
    )
    changes = alex.get("/api/office/logbook").json()["days"][0]["lines"]
    codes = [c["code"] for c in changes[:3]]
    assert codes == ["lan.on", "user.added", "login"]
    assert changes[1]["facts"] == {"name": "kim"}
    assert {c["actor"] for c in changes[:3]} == {"user:alex"}
    assert [c["kind"] for c in changes[:3]] == ["settings", "logins", "logins"]
    assert [c["at"] for c in changes] == sorted((c["at"] for c in changes), reverse=True)
    assert PASSWORD not in str(changes)


# ── recovery (VLT-005.a/b) ───────────────────────────────────────────────────────
def recover(site: Site, key: str, password: str = NEW_PASSWORD) -> Any:
    body = {"recovery_key": key, "user": "alex", "password": password, "password2": password}
    return site.client().post("/api/firstrun/recovery", json=body, headers=HEADERS)


@pytest.mark.spec("VLT-005.a")
def test_recovering_access(site: Site) -> None:
    assert site.client().get("/recovery").status_code == 200
    assert recover(site, site.recovery_key.lower()).status_code == 200
    assert site.login(site.client(), "alex", PASSWORD).status_code == 401
    assert site.login(site.client(), "alex", NEW_PASSWORD).status_code == 200
    event = next(e for e in _events(site) if e.kind == "recovery")
    assert (event.actor, event.subject) == ("recovery", "alex")


@pytest.mark.spec("VLT-005.b")
def test_wrong_recovery_keys_lock_recovery(site: Site) -> None:
    wrong = "0000-" * 12 + "0000"
    answers = [recover(site, wrong) for _ in range(5)]
    assert {a.status_code for a in answers} == {401}
    assert {str(a.json()) for a in answers} == {"{'error': {'code': 'wrong_key'}}"}
    locked = recover(site, site.recovery_key)
    assert locked.status_code == 429 and locked.json()["error"]["code"] == "locked"
    _restart(site)
    assert recover(site, site.recovery_key).status_code == 429
    assert site.login(site.client(), "alex", PASSWORD).status_code == 200


# ── the recovery sheet when setting up (VLT-006.a/b) ────────────────────────────
@pytest.mark.spec("VLT-006.a")
def test_sheet_contents(fresh: Site, tmp_path: Path) -> None:
    client = app_client(fresh)
    to_sheet(fresh, client)
    setup = call(client, "GET", "/firstrun/setup").json()
    sheet = setup["sheet"]
    assert setup["step"] == "sheet"
    assert len(sheet["groups"]) == 13 and all(len(g) == 4 for g in sheet["groups"])
    assert sheet["computer"] == "alex-laptop"
    assert sheet["vault_id"] and sheet["created"]


@pytest.mark.spec("VLT-006.b")
def test_confirmation_by_retyping(fresh: Site) -> None:
    client = app_client(fresh)
    to_sheet(fresh, client)
    groups = call(client, "GET", "/firstrun/setup").json()["sheet"]["groups"]
    wrong = call(client, "POST", "/firstrun/setup/confirm", {"last_group": groups[0]})
    assert wrong.status_code == 422
    assert wrong.json()["error"]["fields"] == {"last_group": "wrong"}
    assert not fresh.instance.claimed()
    right = call(client, "POST", "/firstrun/setup/confirm", {"last_group": groups[-1]})
    assert right.status_code == 200 and fresh.instance.claimed()


# ── who may reach the app (WEB-002 to WEB-004) ──────────────────────────────────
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
    assert lan.login(client).status_code == 200
    assert _shell(client) == 200


@pytest.mark.spec("WEB-002.b")
@pytest.mark.parametrize("address", ["203.0.113.7", "2001:db8::1"])
@pytest.mark.parametrize("path", ["/login", "/api/shell", "/assets/app.css"])
def test_other_clients_are_refused(lan: Site, address: str, path: str) -> None:
    response = lan.client(address).get(path)
    assert response.status_code == 403
    assert response.text == "Forbidden"


@pytest.mark.spec("WEB-002.b")
def test_refused_clients_cannot_log_in(lan: Site) -> None:
    assert lan.login(lan.client("203.0.113.7")).status_code == 403
    assert not lan.instance.unlocked


@pytest.mark.spec("WEB-003.a")
def test_security_headers(site: Site, fresh: Site) -> None:
    fresh.setup.issue()
    setting_up = fresh.client()
    for path in ("/setup", "/tls", "/api/firstrun/setup"):
        response = setting_up.get(path)
        assert response.headers["cache-control"] == "no-store", path
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    client = site.logged_in()
    for path in ("/login", "/", "/mail", "/assets/app.js", "/api/shell", "/api/today", "/nope"):
        response = client.get(path)
        csp = response.headers["content-security-policy"]
        assert "default-src 'self'" in csp, path
        assert "frame-ancestors 'none'" in csp
        assert "unsafe-inline" not in csp
        assert response.headers["referrer-policy"] == "same-origin"
        assert response.headers["x-content-type-options"] == "nosniff"
        if path.startswith("/assets/"):
            assert "no-store" not in response.headers.get("cache-control", "")
        else:
            assert response.headers["cache-control"] == "no-store", path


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
def test_cross_site_requests_are_refused(site: Site, headers: dict[str, str]) -> None:
    fresh = site.client()
    body = {"user": "alex", "password": PASSWORD, "next": ""}
    login = fresh.post("/api/firstrun/login", json=body, headers=headers)
    assert login.status_code == 403
    assert "set-cookie" not in login.headers
    client = site.logged_in()
    changes = [
        ("POST", "/api/shell/logout", None),
        (
            "POST",
            "/api/office/installation/logins",
            {"name": "evil", "password": PASSWORD, "password2": PASSWORD},
        ),
        ("PUT", "/api/office/installation/name", {"name": "evil"}),
        ("PUT", "/api/office/installation/network", {"lan": True, "hostnames": []}),
        ("DELETE", "/api/office/installation/logins/sam", None),
    ]
    for method, path, payload in changes:
        response = client.request(method, path, json=payload, headers=headers)
        assert response.status_code == 403, path
    assert _shell(client) == 200
    assert site.instance.instance_name() == "alex-laptop"
    assert not site.instance.settings.lan
    assert [u.name for u in site.instance.users()] == ["alex", "sam"]


# ── installable as an app (WEB-005) ──────────────────────────────────────────────
APP_FILES = ("/manifest.webmanifest", "/icon.svg", "/icon-192.png", "/icon-512.png")


@pytest.mark.spec("WEB-005.a")
def test_manifest_names_autodo(site: Site) -> None:
    client = site.client()
    manifest = client.get("/manifest.webmanifest")
    assert manifest.headers["content-type"].startswith("application/manifest+json")
    found = manifest.json()
    assert (found["name"], found["start_url"], found["display"]) == ("autodo", "/", "standalone")
    sizes = {icon["sizes"] for icon in found["icons"]}
    assert {"any", "192x192", "512x512"} <= sizes
    for icon in found["icons"]:
        assert client.get(icon["src"]).headers["content-type"] == icon["type"]


@pytest.mark.parametrize("name", ["icon-192.png", "icon-512.png"])
def test_app_icon_has_no_clear_pixel(name: str) -> None:
    """Shrunk for the Windows taskbar, clear pixels blend in as black: a dark edge at the corners."""
    with Image.open(ROOT / "frontend" / "public" / name) as icon:
        lowest, highest = icon.getchannel("A").getextrema()
    assert 0 < lowest < 6, "the corners look clear, but are not"
    assert highest == 255


@pytest.mark.spec("WEB-005.b")
def test_manifest_without_a_login(site: Site, fresh: Site) -> None:
    for instance in (site, fresh):
        client = instance.client()
        for path in APP_FILES:
            response = client.get(path, follow_redirects=False)
            assert response.status_code == 200, path
            csp = response.headers["content-security-policy"]
            assert "default-src 'self'" in csp
            assert "frame-ancestors 'none'" in csp
            assert response.headers["x-content-type-options"] == "nosniff"
