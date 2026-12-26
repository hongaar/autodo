"""Passkeys and the profile through the API (USR-004, USR-010, USR-011, VLT-001, VLT-002, CFG-032).

A software authenticator with PRF stands in for the browser (``tests/fixtures/passkey.py``). The
page is opened at ``autodo.example.com``, a host name on the certificate. Synthetic only.
"""

from __future__ import annotations

import dataclasses
import io
import secrets
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from autodo.adapters.web import cookies
from autodo.adapters.web.app import create_web_app
from autodo.calendar_feed import Published
from autodo.core import android_app
from autodo.core.objects import PREFIX
from autodo.core.vault import Header
from tests.fixtures.instance import PASSWORD
from tests.fixtures.passkey import Authenticator
from tests.fixtures.site import Site

HOST = "autodo.example.com"
ORIGIN = f"https://{HOST}"
OTHER = "autodo-home.local"
NEW_PASSWORD = PASSWORD + "-2"


def client_at(site: Site, address: str = ORIGIN) -> TestClient:
    return TestClient(
        create_web_app(site.context()),
        base_url=address,
        client=("127.0.0.1", 50000),
        follow_redirects=False,
        headers={"Origin": address},
    )


def password_login(client: TestClient, name: str = "alex", password: str = PASSWORD) -> int:
    answer = client.post(
        "/api/firstrun/login", json={"user": name, "password": password, "next": ""}
    )
    return answer.status_code


def logged_in(site: Site, name: str = "alex", address: str = ORIGIN) -> TestClient:
    client = client_at(site, address)
    assert password_login(client, name) == 200
    return client


@pytest.fixture
def named(site: Site) -> Site:
    """The site with ``autodo.example.com`` and ``autodo-home.local`` on the certificate."""
    client = logged_in(site, address="https://localhost")
    site.instance.set_web("alex", True, f"{HOST}\n{OTHER}")
    client.close()
    return site


def add_passkey(
    client: TestClient, key: Authenticator, label: str = "Laptop", origin: str = ORIGIN
) -> Any:
    options = client.post("/api/office/profile/passkeys/options").json()["options"]
    credential, prf = key.create(options, origin)
    return client.post(
        "/api/office/profile/passkeys", json={"credential": credential, "prf": prf, "label": label}
    )


def passkey_login(
    site: Site,
    key: Authenticator,
    which: int = 0,
    tamper: bool = False,
    address: str = ORIGIN,
    origin: str = ORIGIN,
) -> tuple[TestClient, Any]:
    client = client_at(site, address)
    options = client.post("/api/firstrun/passkey/options").json()["options"]
    credential, prf = key.get(options, origin, which)
    if tamper:
        signature = bytearray(credential["response"]["signature"].encode())
        signature[-3] = ord("A") if signature[-3] != ord("A") else ord("B")
        credential["response"]["signature"] = signature.decode()
    answer = client.post("/api/firstrun/passkey", json={"credential": credential, "prf": prf})
    return client, answer


def restart(site: Site) -> None:
    """Lock the vault again, as after a restart."""
    site.instance.close()


def header(site: Site) -> Header:
    return site.instance.vault.header()


def events(site: Site) -> list[tuple[str, str]]:
    with site.instance.store.session() as session:
        return [(e.actor, e.kind) for e in session.list_events(0, 50)]


def jpeg(width: int, height: int) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (width, height), (40, 120, 200)).save(out, "JPEG")
    return out.getvalue()


# ── adding, listing, removing (USR-010) ──────────────────────────────────────
@pytest.mark.spec("USR-010.a")
def test_adding_a_passkey(named: Site) -> None:
    client = logged_in(named)
    answer = add_passkey(client, Authenticator())
    assert answer.status_code == 200, answer.text
    assert answer.json()["label"] == "Laptop"
    slots = header(named).passkeys_of("alex")
    assert [(s.host, s.label) for s in slots] == [(HOST, "Laptop")]
    profile = client.get("/api/office/profile").json()
    assert profile["passkey_here"] is True
    [listed] = profile["passkeys"]
    assert (listed["label"], listed["host"], listed["in_use"]) == ("Laptop", HOST, True)
    assert listed["added"].startswith(named.clock().date().isoformat())
    assert ("user:alex", "passkey-added") in events(named)


@pytest.mark.spec("USR-010.a", "USR-004.d")
def test_adding_a_passkey_through_a_proxy(site: Site) -> None:
    """The frontend's dev server presents the instance's host; the browser signs its own page."""
    client = logged_in(site, address="https://localhost:8444")
    key = Authenticator()
    answer = add_passkey(client, key, origin="http://localhost:5173")
    assert answer.status_code == 200, answer.text
    assert [s.host for s in header(site).passkeys_of("alex")] == ["localhost"]
    restart(site)
    _, login = passkey_login(
        site, key, address="https://localhost:8444", origin="http://localhost:5173"
    )
    assert login.status_code == 200, login.text


@pytest.mark.spec("USR-010.a")
def test_a_passkey_signed_for_another_page_is_refused(named: Site) -> None:
    client = logged_in(named)
    for origin in ("https://elsewhere.example.org", f"http://{HOST}"):
        answer = add_passkey(client, Authenticator(), origin=origin)
        assert answer.status_code == 422
        assert answer.json()["error"]["code"] == "refused"
    assert header(named).passkeys == ()


@pytest.mark.spec("WEB-008.c")
@pytest.mark.parametrize("fingerprint", android_app.FINGERPRINTS)
def test_a_passkey_signed_by_the_autodo_app(named: Site, fingerprint: str) -> None:
    """Android signs for the app, not for the page: the origin is the hash of its certificate."""
    app = android_app.origin(fingerprint)
    client = logged_in(named)
    key = Authenticator()
    answer = add_passkey(client, key, "Phone", origin=app)
    assert answer.status_code == 200, answer.text
    assert [s.host for s in header(named).passkeys_of("alex")] == [HOST]
    restart(named)
    _, login = passkey_login(named, key, origin=app)
    assert login.status_code == 200, login.text

    other = android_app.origin(secrets.token_hex(32))
    refused = add_passkey(logged_in(named), Authenticator(), "Other", origin=other)
    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "refused"
    _, login = passkey_login(named, key, origin=other)
    assert login.status_code == 401


@pytest.mark.spec("USR-010.b")
def test_a_passkey_without_prf_is_refused(named: Site) -> None:
    client = logged_in(named)
    answer = add_passkey(client, Authenticator(prf=False))
    assert answer.status_code == 422
    assert answer.json()["error"]["code"] == "no_prf"
    assert header(named).passkeys == ()


@pytest.mark.spec("USR-010.c")
def test_no_passkey_on_an_ip_address(named: Site) -> None:
    address = "https://192.168.1.20:8443"
    client = logged_in(named, address=address)
    answer = client.post("/api/office/profile/passkeys/options")
    assert answer.status_code == 422
    assert answer.json()["error"]["code"] == "no_host_name"
    assert client.get("/api/office/profile").json()["passkey_here"] is False
    possible = client_at(named, address).get("/api/firstrun/passkey/possible").json()
    assert possible == {"possible": False, "any": False, "elsewhere": False}


@pytest.mark.spec("USR-010.d")
def test_removing_a_passkey(named: Site) -> None:
    client = logged_in(named)
    key = Authenticator()
    add_passkey(client, key, "Laptop")
    second = add_passkey(client, key, "Phone").json()
    first = header(named).passkeys_of("alex")[0]
    assert client.delete(f"/api/office/profile/passkeys/{first.id}").status_code == 200
    assert [s.label for s in header(named).passkeys_of("alex")] == [second["label"]]
    assert ("user:alex", "passkey-removed") in events(named)
    restart(named)
    _, gone = passkey_login(named, key, which=0)
    assert gone.status_code == 401
    assert gone.json()["error"]["code"] == "wrong_login"
    _, kept = passkey_login(named, key, which=1)
    assert kept.status_code == 200, kept.text


@pytest.mark.spec("USR-010.e")
def test_removing_a_user_removes_their_passkeys(named: Site) -> None:
    sam = logged_in(named, "sam")
    key = Authenticator()
    assert add_passkey(sam, key, "Sam's phone").status_code == 200
    alex = logged_in(named)
    assert alex.delete("/api/office/installation/logins/sam").status_code == 200
    assert header(named).passkeys_of("sam") == ()
    _, answer = passkey_login(named, key)
    assert answer.status_code == 401


@pytest.mark.spec("USR-010.f")
def test_a_new_password_keeps_the_passkeys(named: Site) -> None:
    client = logged_in(named)
    key = Authenticator()
    add_passkey(client, key)
    answer = client.put(
        "/api/office/profile/password",
        json={"password": NEW_PASSWORD, "password2": NEW_PASSWORD},
    )
    assert answer.status_code == 200, answer.text
    restart(named)
    _, login = passkey_login(named, key)
    assert login.status_code == 200, login.text


@pytest.mark.spec("USR-010.g", "CFG-021.d")
def test_a_passkey_for_an_address_no_longer_used(named: Site) -> None:
    home = logged_in(named, address=f"https://{OTHER}")
    add_passkey(home, Authenticator(), "Old laptop", origin=f"https://{OTHER}")
    named.instance.set_web("alex", True, HOST)
    possible = client_at(named).get("/api/firstrun/passkey/possible").json()
    assert possible == {"possible": True, "any": False, "elsewhere": True}
    client = logged_in(named)
    [listed] = client.get("/api/office/profile").json()["passkeys"]
    assert (listed["host"], listed["in_use"]) == (OTHER, False)
    assert client.delete(f"/api/office/profile/passkeys/{listed['id']}").status_code == 200
    restart(named)
    assert password_login(client_at(named)) == 200


@pytest.mark.spec("USR-010.h")
def test_a_passkey_on_the_tailnet_name(site: Site) -> None:
    tailnet = "autodo.example-tailnet.ts.net"
    logged_in(site, address="https://localhost").close()
    site.instance.calendar.set_tailscale_key("alex", "tskey-" + "auth-test-0123456789")
    site.instance.calendar.published = lambda: Published(tailnet_host=tailnet)
    site.instance.setting_store.set("alex", "computer.tailnet", True)
    client = logged_in(site, address=f"https://{tailnet}")
    answer = add_passkey(client, Authenticator(), "Phone", origin=f"https://{tailnet}")
    assert answer.status_code == 200, answer.text
    assert [s.host for s in header(site).passkeys_of("alex")] == [tailnet]
    site.instance.setting_store.set("alex", "computer.tailnet", False)
    refused = client.post("/api/office/profile/passkeys/options")
    assert refused.status_code == 422 and refused.json()["error"]["code"] == "no_host_name"


# ── logging in (USR-004.d, USR-004.e, VLT-002.d) ─────────────────────────────
@pytest.mark.spec("USR-004.d", "VLT-002.d")
def test_a_passkey_logs_in_after_a_restart(named: Site) -> None:
    key = Authenticator()
    add_passkey(logged_in(named), key)
    restart(named)
    assert not named.instance.unlocked
    possible = client_at(named).get("/api/firstrun/passkey/possible").json()
    assert possible == {"possible": True, "any": True, "elsewhere": False}
    client, answer = passkey_login(named, key)
    assert answer.status_code == 200, answer.text
    assert answer.json()["to"] == "/"
    assert f"{cookies.SESSION}_443" in client.cookies
    assert named.instance.unlocked
    assert client.get("/api/office/profile").json()["user"] == "alex"
    assert header(named).passkeys_of("alex")[0].last_used is not None


@pytest.mark.spec("USR-004.d")
def test_a_passkey_login_answers_before_noting_the_use(named: Site) -> None:
    """Noting the use waits for the lease, a network trip with cloud storage: it runs after the
    answer, not in it."""
    key = Authenticator()
    add_passkey(logged_in(named), key)
    restart(named)
    later: list[Callable[[], object]] = []
    context = dataclasses.replace(named.context(), start_job=later.append)
    client = TestClient(
        create_web_app(context),
        base_url=ORIGIN,
        client=("127.0.0.1", 50000),
        follow_redirects=False,
        headers={"Origin": ORIGIN},
    )
    options = client.post("/api/firstrun/passkey/options").json()["options"]
    credential, prf = key.get(options, ORIGIN, 0)
    answer = client.post("/api/firstrun/passkey", json={"credential": credential, "prf": prf})
    assert answer.status_code == 200, answer.text
    assert header(named).passkeys_of("alex")[0].last_used is None
    for job in list(later):
        job()
    assert header(named).passkeys_of("alex")[0].last_used is not None


@pytest.mark.spec("USR-004.e")
def test_a_failed_passkey_login(named: Site) -> None:
    key = Authenticator()
    add_passkey(logged_in(named), key)
    restart(named)
    _, tampered = passkey_login(named, key, tamper=True)
    wrong = client_at(named).post(
        "/api/firstrun/login", json={"user": "alex", "password": "wrong", "next": ""}
    )
    assert tampered.status_code == wrong.status_code == 401
    assert tampered.json() == wrong.json()
    assert not named.instance.unlocked
    stranger = Authenticator()
    stranger.create(
        {"rp": {"id": HOST}, "user": {"id": "AA"}, "challenge": "AA", "extensions": {}}, ORIGIN
    )
    _, unknown = passkey_login(named, stranger)
    assert unknown.status_code == 401
    assert unknown.json() == wrong.json()


@pytest.mark.spec("USR-004.e")
def test_a_challenge_counts_once(named: Site) -> None:
    key = Authenticator()
    add_passkey(logged_in(named), key)
    restart(named)
    client = client_at(named)
    options = client.post("/api/firstrun/passkey/options").json()["options"]
    credential, prf = key.get(options, ORIGIN)
    body = {"credential": credential, "prf": prf}
    assert client.post("/api/firstrun/passkey", json=body).status_code == 200
    assert client_at(named).post("/api/firstrun/passkey", json=body).status_code == 401


# ── the profile (USR-011, CFG-032) ───────────────────────────────────────────
@pytest.mark.spec("USR-011.a")
def test_adding_a_picture(named: Site) -> None:
    client = logged_in(named)
    answer = client.put(
        "/api/office/profile/picture",
        content=jpeg(1200, 800),
        headers={"Content-Type": "image/jpeg"},
    )
    assert answer.status_code == 200, answer.text
    served = client.get("/api/office/installation/logins/alex/picture")
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/webp"
    with Image.open(io.BytesIO(served.content)) as picture:
        assert (picture.format, picture.size) == ("WEBP", (256, 256))
    stored = [n for n in named.instance.backend.list(PREFIX)]
    assert stored
    assert all(not named.instance.backend.get(n).startswith(b"RIFF") for n in stored)
    assert client.get("/api/office/profile").json()["picture"] is True
    assert client.get("/api/shell").json()["picture"] is True
    logins = {x["name"]: x for x in client.get("/api/office/installation").json()["logins"]}
    assert logins["alex"]["picture"] is True
    assert ("user:alex", "picture-set") in events(named)
    anonymous = client_at(named).get("/api/office/installation/logins/alex/picture")
    assert anonymous.status_code == 401


@pytest.mark.spec("USR-011.b")
def test_a_picture_that_is_refused(named: Site) -> None:
    client = logged_in(named)
    client.put("/api/office/profile/picture", content=jpeg(300, 300))
    before = client.get("/api/office/installation/logins/alex/picture").content
    gif = io.BytesIO()
    Image.new("RGB", (10, 10)).save(gif, "GIF")
    big = b"\xff\xd8\xff" + bytes(5 * 1024 * 1024)
    for data in (b"not a picture", gif.getvalue(), big):
        answer = client.put("/api/office/profile/picture", content=data)
        assert answer.status_code == 422
        assert answer.json()["error"]["code"] == "bad_picture"
    assert client.get("/api/office/installation/logins/alex/picture").content == before


@pytest.mark.spec("USR-011.c", "CFG-013.d")
def test_without_a_picture(named: Site) -> None:
    sam = logged_in(named, "sam")
    assert sam.put("/api/office/profile/name", json={"name": "Sam"}).status_code == 200
    client = logged_in(named)
    add_passkey(client, Authenticator(), "Laptop")
    add_passkey(client, Authenticator(), "Phone")
    logins = {x["name"]: x for x in client.get("/api/office/installation").json()["logins"]}
    assert (logins["sam"]["called"], logins["sam"]["picture"]) == ("Sam", False)
    assert (logins["sam"]["passkeys"], logins["alex"]["passkeys"]) == (0, 2)
    assert logins["alex"]["you"] is True
    assert client.get("/api/office/installation/logins/sam/picture").status_code == 404


@pytest.mark.spec("CFG-032.b")
def test_changing_name_and_password_in_my_profile(named: Site) -> None:
    client = logged_in(named)
    other = logged_in(named)
    assert client.put("/api/office/profile/name", json={"name": "Alexandra"}).status_code == 200
    assert client.get("/api/office/profile").json()["called"] == "Alexandra"
    short = client.put("/api/office/profile/password", json={"password": "x", "password2": "x"})
    assert short.status_code == 422
    mismatch = client.put(
        "/api/office/profile/password",
        json={"password": NEW_PASSWORD, "password2": NEW_PASSWORD + "x"},
    )
    assert mismatch.status_code == 422
    answer = client.put(
        "/api/office/profile/password",
        json={"password": NEW_PASSWORD, "password2": NEW_PASSWORD},
    )
    assert answer.status_code == 200
    assert client.get("/api/office/profile").status_code == 200
    assert other.get("/api/office/profile").status_code == 401
    assert password_login(client_at(named), "alex", NEW_PASSWORD) == 200
    assert password_login(client_at(named), "alex", PASSWORD) == 401


@pytest.mark.spec("USR-004.c")
def test_failed_passkey_logins_count_for_the_lockout(named: Site) -> None:
    key = Authenticator()
    add_passkey(logged_in(named), key)
    restart(named)
    for _ in range(5):
        _, failed = passkey_login(named, key, tamper=True)
        assert failed.status_code == 401
    assert password_login(client_at(named)) == 429
    _, locked = passkey_login(named, key)
    assert locked.status_code == 429
