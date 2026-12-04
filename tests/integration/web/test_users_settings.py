"""Users, login, sessions, recovery, settings and the audit log in the browser-facing app.

USR-001 to USR-005, USR-007, VLT-005, CFG-003, CFG-004 (page), STO-003, STO-004.b, BAK-001.c.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.tls import certificate_names, ensure_tls, load_cert
from autodo.adapters.web.admin import WRONG_GROUP
from autodo.adapters.web.app import COOKIE
from autodo.adapters.web.auth import (
    INVALID_LOGIN,
    INVALID_RECOVERY,
    LOCKED_LOGIN,
    LOCKED_RECOVERY,
)
from autodo.instance import Instance
from autodo.ports.lease import SINGLE_INSTANCE_TEXT
from tests.fixtures.container import GATEWAY
from tests.fixtures.html import attr, one, select, text, texts
from tests.fixtures.instance import PASSWORD
from tests.integration.web.conftest import ORIGIN, Site

NEW_PASSWORD = "a brand new passphrase"  # noqa: S105 - synthetic


def _post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def _events(site: Site) -> list[Any]:
    with site.instance.store.session() as session:
        return session.list_events(0, 500)


def _restart(site: Site) -> None:
    """Locked again with empty sessions, as after a container restart."""
    site.instance.close()
    site.instance = Instance(site.state, site.clock, site.instance.options)


# ── USR-004, USR-005 ────────────────────────────────────────────────────────
@pytest.mark.spec("USR-004.a")
def test_successful_login(site: Site) -> None:
    client = site.client()
    response = site.login(client)
    assert response.status_code == 303  # type: ignore[attr-defined]
    cookie = response.headers["set-cookie"]  # type: ignore[attr-defined]
    assert cookie.startswith(f"{COOKIE}=")
    for flag in ("HttpOnly", "Secure", "SameSite=strict"):
        assert flag.lower() in cookie.lower()
    home = client.get("/")
    assert home.status_code == 200
    assert text(one(home.text, "[data-testid=user-name]")) == "alex"
    login = _events(site)[0]
    assert (login.kind, login.actor) == ("login", "user:alex")


@pytest.mark.spec("USR-004.b")
@pytest.mark.parametrize(("name", "password"), [("alex", "wrong password"), ("nobody", PASSWORD)])
def test_failed_login(site: Site, name: str, password: str) -> None:
    client = site.client()
    response = site.login(client, name, password)
    assert response.status_code == 401  # type: ignore[attr-defined]
    assert INVALID_LOGIN in response.text  # type: ignore[attr-defined]
    assert COOKIE not in response.headers.get("set-cookie", "")  # type: ignore[attr-defined]
    assert client.get("/").status_code == 303


@pytest.mark.spec("USR-004.c")
def test_lockout_after_repeated_failures(site: Site) -> None:
    for _ in range(5):
        assert site.login(site.client(), "alex", "wrong password").status_code == 401  # type: ignore[attr-defined]
    locked = site.login(site.client())
    assert locked.status_code == 429  # type: ignore[attr-defined]
    assert LOCKED_LOGIN in locked.text  # type: ignore[attr-defined]
    assert site.login(site.client(), "sam").status_code == 303  # type: ignore[attr-defined]
    _restart(site)
    assert site.login(site.client()).status_code == 429  # type: ignore[attr-defined]
    stored = (site.state / "lockout.json").read_text()
    assert PASSWORD not in stored and "wrong password" not in stored
    site.clock.advance(minutes=16)
    assert site.login(site.client()).status_code == 303  # type: ignore[attr-defined]


@pytest.mark.spec("USR-005.a")
def test_pages_require_a_session(site: Site) -> None:
    client = site.client()
    for path in ("/", "/settings", "/users", "/audit", "/health", "/settings/recovery-key"):
        response = client.get(path)
        assert response.status_code == 303, path
        assert response.headers["location"] == "/login"
        assert "alex-laptop" not in response.text
    for path in ("/login", "/recovery", "/tls", "/healthz", "/static/app.css"):
        assert client.get(path).status_code == 200, path


@pytest.mark.spec("USR-005.b")
def test_logout_ends_the_session(site: Site) -> None:
    client = site.logged_in()
    stolen = dict(client.cookies)
    assert _post(client, "/logout").status_code == 303
    thief = site.client()
    thief.cookies.update(stolen)
    assert thief.get("/").status_code == 303
    assert _events(site)[0].kind == "logout"


@pytest.mark.spec("USR-005.c")
def test_expiry_and_restart(site: Site) -> None:
    client = site.logged_in()
    site.clock.advance(hours=12)
    assert client.get("/").status_code == 303  # idle
    client = site.logged_in()
    for _ in range(8):  # active every 23 hours, but 7 days pass
        site.clock.advance(hours=23)
        client.get("/")
    assert client.get("/").status_code == 303
    client = site.logged_in()
    cookies = dict(client.cookies)
    _restart(site)
    after = site.client()
    after.cookies.update(cookies)
    assert after.get("/").status_code == 303


# ── USR-001 to USR-003 ──────────────────────────────────────────────────────
@pytest.mark.spec("USR-001.a")
def test_adding_a_user(site: Site) -> None:
    client = site.logged_in()
    response = _post(client, "/users", username="kim", password=PASSWORD, password2=PASSWORD)
    assert response.status_code == 200
    row = text(one(response.text, "[data-user=kim]"))
    assert "user:alex" in row
    assert site.clock().strftime("%Y-%m-%d %H:%M") in row
    assert "kim" in site.instance.vault.header().users
    assert site.login(site.client(), "kim").status_code == 303  # type: ignore[attr-defined]


@pytest.mark.spec("USR-001.b")
@pytest.mark.parametrize(
    ("name", "password", "again", "message"),
    [
        ("Kim!", PASSWORD, PASSWORD, "lowercase letters, digits or hyphens"),
        ("sam", PASSWORD, PASSWORD, "already exists"),
        ("kim", "too short", "too short", "at least 12 characters"),
        ("kim", PASSWORD, PASSWORD + "x", "do not match"),
    ],
)
def test_invalid_users_are_rejected(
    site: Site, name: str, password: str, again: str, message: str
) -> None:
    client = site.logged_in()
    header = site.instance.vault.header_bytes()
    response = _post(client, "/users", username=name, password=password, password2=again)
    assert response.status_code == 400
    assert message in response.text
    assert site.instance.vault.header_bytes() == header
    assert [u.name for u in site.instance.users()] == ["alex", "sam"]


@pytest.mark.spec("USR-002.a")
def test_changing_a_password_ends_that_users_sessions(site: Site) -> None:
    sam = site.logged_in("sam")
    alex = site.logged_in("alex")
    response = _post(alex, "/users/sam/password", password=NEW_PASSWORD, password2=NEW_PASSWORD)
    assert response.status_code == 200
    assert sam.get("/").status_code == 303
    assert alex.get("/").status_code == 200
    assert site.login(site.client(), "sam", PASSWORD).status_code == 401  # type: ignore[attr-defined]
    assert site.login(site.client(), "sam", NEW_PASSWORD).status_code == 303  # type: ignore[attr-defined]
    event = next(e for e in _events(site) if e.kind == "password-set")
    assert (event.actor, event.subject) == ("user:alex", "sam")
    assert NEW_PASSWORD not in event.summary


@pytest.mark.spec("USR-002.b")
def test_changing_your_own_password(site: Site) -> None:
    alex = site.logged_in("alex")
    _post(alex, "/users/alex/password", password=NEW_PASSWORD, password2=NEW_PASSWORD)
    assert alex.get("/").status_code == 200
    assert site.login(site.client(), "alex", PASSWORD).status_code == 401  # type: ignore[attr-defined]
    assert site.login(site.client(), "alex", NEW_PASSWORD).status_code == 303  # type: ignore[attr-defined]


@pytest.mark.spec("USR-003.a")
def test_removing_a_user(site: Site) -> None:
    sam = site.logged_in("sam")
    _post(sam, "/settings/instance", name="sams-name", lan="", hostnames="")
    alex = site.logged_in("alex")
    page = alex.get("/users").text
    assert "data key is not rotated" in page
    not_confirmed = _post(alex, "/users/sam/remove")
    assert not_confirmed.status_code == 200 and "Remove sam?" in not_confirmed.text
    assert "sam" in site.instance.vault.header().users
    response = _post(alex, "/users/sam/remove", confirm="yes")
    assert response.status_code == 200
    assert 'data-user="sam"' not in response.text
    assert "sam" not in site.instance.vault.header().users
    assert sam.get("/").status_code == 303
    assert site.login(site.client(), "sam").status_code == 401  # type: ignore[attr-defined]
    assert any(e.actor == "user:sam" for e in _events(site))


@pytest.mark.spec("USR-003.b")
def test_the_last_user_stays(site: Site) -> None:
    alex = site.logged_in("alex")
    _post(alex, "/users/sam/remove", confirm="yes")
    response = _post(alex, "/users/alex/remove", confirm="yes")
    assert response.status_code == 400
    assert "at least one user" in response.text
    assert site.instance.vault.header().users == ("alex",)
    assert alex.get("/").status_code == 200


# ── VLT-005 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("VLT-005.a")
def test_recovering_access(site: Site) -> None:
    response = _post(
        site.client(),
        "/recovery",
        recovery_key=site.recovery_key.lower(),
        username="alex",
        password=NEW_PASSWORD,
        password2=NEW_PASSWORD,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/login?done=recovered"
    assert site.login(site.client(), "alex", PASSWORD).status_code == 401  # type: ignore[attr-defined]
    assert site.login(site.client(), "alex", NEW_PASSWORD).status_code == 303  # type: ignore[attr-defined]
    event = next(e for e in _events(site) if e.kind == "recovery")
    assert (event.actor, event.subject) == ("recovery", "alex")


@pytest.mark.spec("VLT-005.b")
def test_wrong_recovery_keys_lock_recovery(site: Site) -> None:
    wrong = "0000-" * 12 + "0000"
    for _ in range(5):
        response = _post(
            site.client(), "/recovery", recovery_key=wrong, username="alex",
            password=NEW_PASSWORD, password2=NEW_PASSWORD,
        )  # fmt: skip
        assert response.status_code == 401
        assert INVALID_RECOVERY in response.text
    right = {"recovery_key": site.recovery_key, "username": "alex"}
    locked = _post(
        site.client(), "/recovery", password=NEW_PASSWORD, password2=NEW_PASSWORD, **right
    )
    assert locked.status_code == 429
    assert LOCKED_RECOVERY in locked.text
    _restart(site)
    again = _post(
        site.client(), "/recovery", password=NEW_PASSWORD, password2=NEW_PASSWORD, **right
    )
    assert again.status_code == 429
    assert site.login(site.client(), "alex", PASSWORD).status_code == 303  # type: ignore[attr-defined]


@pytest.mark.spec("VLT-005.c")
def test_replacing_the_recovery_key(site: Site, tmp_path: Path) -> None:
    if shutil.which("restic") is None:
        pytest.fail("`restic` is required for this test")
    alex = site.logged_in()
    site.instance.backups.set_target("alex", str(tmp_path / "backup"))
    assert _post(alex, "/settings/recovery-key").status_code == 303
    sheet = alex.get("/settings/recovery-key")
    assert sheet.status_code == 200
    groups = texts(sheet.text, "[data-testid=key-group]")
    new_key = "-".join(groups)
    assert len(groups) == 13 and new_key != site.recovery_key
    assert site.instance.vault.unlock_recovery(site.recovery_key)  # not yet replaced
    wrong = _post(alex, "/settings/recovery-key/confirm", last_group=groups[0])
    assert wrong.status_code == 400 and WRONG_GROUP in wrong.text
    done = _post(alex, "/settings/recovery-key/confirm", last_group=groups[-1])
    assert done.status_code == 303
    from autodo.core.vault import Header, WrongSecret, decode_recovery_key, unwrap

    assert site.instance.vault.unlock_recovery(new_key).data_key == site.instance.keys.data_key
    with pytest.raises(WrongSecret):
        site.instance.vault.unlock_recovery(site.recovery_key)
    copy = Header.from_bytes((tmp_path / "backup" / "vault-header.json").read_bytes())
    slot = copy.recovery_slot
    assert slot is not None
    assert unwrap(copy.vault_id, slot, decode_recovery_key(new_key)) == site.instance.keys.data_key
    assert any(e.kind == "recovery-key-replaced" for e in _events(site))
    assert alex.get("/settings/recovery-key").status_code == 404


# ── CFG-003 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("CFG-003.a")
def test_lan_access_from_the_ui(site: Site) -> None:
    assert site.client("192.168.1.20").get("/login").status_code == 403
    alex = site.logged_in()
    response = _post(alex, "/settings/instance", name="alex-laptop", lan="on", hostnames="")
    assert response.status_code == 303
    assert site.client("192.168.1.20").get("/login").status_code == 200
    assert any(e.summary == "alex turned LAN access on" for e in _events(site))
    assert site.client(GATEWAY).get("/login").status_code == 200


@pytest.mark.spec("CFG-003.b")
def test_host_names_from_the_ui(site: Site) -> None:
    alex = site.logged_in()
    response = _post(
        alex, "/settings/instance", name="alex-laptop", lan="",
        hostnames="autodo.example.com\n192.168.1.20",
    )  # fmt: skip
    assert response.headers["location"] == "/settings/computer?saved=restart"
    assert "after a restart" in alex.get("/settings/computer?saved=restart").text
    assert site.instance.settings.hostnames == ("autodo.example.com", "192.168.1.20")
    ensure_tls(site.state / "tls", list(site.instance.settings.hostnames), site.clock)  # a restart
    names = certificate_names(load_cert(site.tls.files.server_cert))
    assert {"autodo.example.com", "192.168.1.20"} <= names


@pytest.mark.spec("CFG-003.c")
@pytest.mark.parametrize(
    ("name", "hostnames", "message"),
    [
        ("", "", "may not be empty"),
        ("x" * 65, "", "at most 64"),
        ("alex-laptop", "bad_host!", "neither a valid DNS name nor an IP address"),
    ],
)
def test_invalid_values_are_refused(site: Site, name: str, hostnames: str, message: str) -> None:
    alex = site.logged_in()
    before = (site.state / "instance.json").read_bytes()
    assert "<title>Name and home network · autodo</title>" in alex.get("/settings/computer").text
    response = _post(alex, "/settings/instance", name=name, lan="on", hostnames=hostnames)
    assert response.status_code == 400
    assert message in response.text
    assert "<title>Name and home network · autodo</title>" in response.text
    assert (site.state / "instance.json").read_bytes() == before
    assert site.instance.instance_name() == "alex-laptop"


# ── CFG-004 (page), BAK-001.c ───────────────────────────────────────────────
@pytest.mark.spec("CFG-004.a")
def test_setting_the_target_on_the_page(site: Site, tmp_path: Path) -> None:
    if shutil.which("restic") is None:
        pytest.fail("`restic` is required for this test")
    alex = site.logged_in()
    target = tmp_path / "backup"
    response = _post(alex, "/settings/backup", target=str(target))
    assert response.status_code == 200
    assert "created an encrypted backup repository" in response.text
    assert (target / "restic" / "config").is_file()
    page = alex.get("/settings/backups").text
    assert text(one(page, "[data-testid=backup-target]")) == str(target)
    health = alex.get("/health").text
    assert "no backup has ever succeeded" in health


@pytest.mark.spec("CFG-004.b")
def test_unsafe_target_on_the_page(site: Site) -> None:
    alex = site.logged_in()
    response = _post(alex, "/settings/backup", target=str(site.state / "backups"))
    assert response.status_code == 400
    assert "overlaps /state" in response.text
    assert site.instance.backups.target() is None


@pytest.mark.spec("BAK-001.c")
def test_mounted_backup_folder_is_suggested(site: Site, tmp_path: Path) -> None:
    from dataclasses import replace

    mount = tmp_path / "mnt" / "backup"
    mount.mkdir(parents=True)
    site.instance.options = replace(site.instance.options, backup_mount=mount)
    alex = site.logged_in()
    page = alex.get("/settings/backups").text
    assert f"Suggested: <code>{mount}</code>" in page
    assert f'value="{mount}"' in page
    assert site.instance.backups.target() is None
    assert not (mount / "restic").exists()


# ── STO-003, STO-004.b ──────────────────────────────────────────────────────
@pytest.mark.spec("STO-003.a", "STO-004.b")
def test_settings_show_the_backend_and_the_lease(site: Site) -> None:
    alex = site.logged_in()
    page = alex.get("/settings/computer").text
    assert text(one(page, "[data-testid=storage-driver]")) == "local_dir"
    assert f"<code>{site.state / 'storage'}</code>" in page
    assert SINGLE_INSTANCE_TEXT in page
    storage = page.split('id="storage"', 1)[1].split("</section>", 1)[0]
    assert "<form" not in storage and "<input" not in storage
    assert site.instance.ready()  # jobs may start: the lease is held


# ── USR-007 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("USR-007.a")
def test_listing_events(site: Site) -> None:
    alex = site.logged_in()
    _post(alex, "/users", username="kim", password=PASSWORD, password2=PASSWORD)
    site.clock.advance(minutes=1)
    _post(alex, "/settings/instance", name="alex-laptop", lan="on", hostnames="")
    page = alex.get("/audit").text
    rows = [(attr(e, "data-kind"), text(e)) for e in select(page, "[data-event]")]
    kinds = [k for k, _ in rows]
    assert kinds[:3] == ["setting", "user-added", "login"]
    for _, row in rows[:3]:
        assert "user:alex" in row and "alex-laptop" in row
    assert site.clock().strftime("%Y-%m-%d %H:%M") in rows[0][1]
    assert PASSWORD not in page


@pytest.mark.spec("USR-007.b")
def test_pagination(site: Site) -> None:
    alex = site.logged_in()
    instance = site.instance
    existing = len(_events(site))
    for i in range(120 - existing):
        site.clock.advance(seconds=1)
        instance.record("user:alex", "test", f"event {i:03d}")
    seen: list[str] = []
    page = 1
    sizes: list[int] = []
    while page:
        html = alex.get(f"/audit?page={page}").text
        rows = [str(e) for e in select(html, "[data-event]")]
        sizes.append(len(rows))
        seen += rows
        found = re.search(r'href="/audit\?page=(\d+)" rel="next"', html)
        page = int(found.group(1)) if found else 0
    assert sizes == [50, 50, 20]
    assert len(set(seen)) == 120
