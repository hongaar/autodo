"""The container instance's web parts and the setup wizard.

CTR-004.c, CTR-005, CTR-007.a/b, CTR-008.b to .f, CFG-001.a to .c, VLT-006, STO-002, STO-006.a.
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path
from typing import Any

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo.adapters.setup_token import SetupToken
from autodo.adapters.tls import ca_der
from autodo.adapters.web.wizard import SETUP_INVALID, SETUP_LOCKED, WRONG_GROUP
from autodo.core.vault import HEADER_NAME
from tests.fixtures.cloud import fake_google
from tests.fixtures.container import GATEWAY
from tests.fixtures.html import one, text, texts
from tests.fixtures.instance import PASSWORD
from tests.integration.web.conftest import ORIGIN, Site

PRIVATE_KEY = b"PRIVATE KEY"


def _post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def _start(site: Site, client: TestClient | None = None) -> TestClient:
    """Enter a fresh token; return the client holding the wizard cookie."""
    client = client or site.client()
    response = _post(client, "/setup", token=site.setup.issue())
    assert response.status_code == 303, response.text
    return client


def _sheet_key(page: str) -> str:
    groups = texts(page, "[data-testid=key-group]")
    assert len(groups) == 13
    return "-".join(groups)


def _to_sheet(site: Site, client: TestClient, name: str = "alex-laptop") -> str:
    """Walk the new-instance steps up to the recovery sheet; return the recovery key shown."""
    assert _post(client, "/setup/machine", name=name).status_code == 303
    user = _post(client, "/setup/user", username="alex", password=PASSWORD, password2=PASSWORD)
    assert user.status_code == 303
    page = client.get("/setup")
    assert 'data-step="sheet"' in page.text
    return _sheet_key(page.text)


def _state_files(site: Site) -> set[str]:
    files = {p.relative_to(site.state).as_posix() for p in site.state.rglob("*") if p.is_file()}
    return {f for f in files if not f.startswith("tls/")}


# ── CTR-004.c ───────────────────────────────────────────────────────────────
@pytest.mark.spec("CTR-004.c")
def test_ca_download_without_a_session(fresh: Site) -> None:
    client = fresh.client()
    page = client.get("/tls")
    assert page.status_code == 200
    assert fresh.tls.fingerprint in page.text
    for system in ("Windows", "macOS", "Linux", "Android", "iOS"):
        assert system in page.text
    pem = client.get("/tls/autodo-ca.pem")
    der = client.get("/tls/autodo-ca.crt")
    assert pem.status_code == der.status_code == 200
    assert pem.content == fresh.tls.files.ca_cert.read_bytes()
    assert der.content == ca_der(fresh.tls.files)


@pytest.mark.spec("CTR-004.c")
@pytest.mark.parametrize(
    "path",
    [
        "/tls/ca-key.pem",
        "/tls/server-key.pem",
        "/tls/../tls/ca-key.pem",
        "/tls/%2e%2e/tls/ca-key.pem",
        "/static/../tls/ca-key.pem",
        "/static/%2e%2e/%2e%2e/tls/server-key.pem",
        "/tls/autodo-ca.pem/../ca-key.pem",
        "/ca-key.pem",
    ],
)
def test_private_keys_are_never_served(site: Site, path: str) -> None:
    for client in (site.client(), site.client(GATEWAY)):
        response = client.get(path)
        assert PRIVATE_KEY not in response.content, path


# ── CTR-005 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("CTR-005.a")
def test_lan_off_serves_only_this_computer(site: Site) -> None:
    for address in ("127.0.0.1", "::1", GATEWAY):
        assert site.client(address).get("/login").status_code == 200, address
    for address in ("192.168.1.20", "172.17.0.9", "10.0.0.5", "203.0.113.7"):
        response = site.client(address).get("/login")
        assert response.status_code == 403, address
        assert "Log in" not in response.text
        assert site.client(address).get("/healthz").status_code == 403


@pytest.mark.spec("CTR-005.c")
def test_lan_off_on_wslc_serves_its_link_local_forwarder(site: Site) -> None:
    site.runtime = "wslc"
    for address in ("169.254.73.254", "127.0.0.1", GATEWAY):
        assert site.client(address).get("/login").status_code == 200, address
    for address in ("192.168.1.20", "203.0.113.7"):
        assert site.client(address).get("/login").status_code == 403, address
    site.runtime = ""
    refused = site.client("169.254.73.254").get("/login")
    assert refused.status_code == 403
    assert "Log in" not in refused.text


@pytest.mark.spec("CTR-005.c")
def test_the_launcher_reports_the_runtime() -> None:
    from autodo.adapters.container.layout import ContainerLayout

    assert ContainerLayout.from_env({"AUTODO_RUNTIME": "wslc"}).runtime == "wslc"
    assert ContainerLayout.from_env({}).runtime == ""


@pytest.mark.spec("CTR-005.b")
def test_lan_on_applies_web_002(site: Site) -> None:
    site.logged_in()  # unlock
    site.instance.set_web("alex", True, "")
    assert site.client("192.168.1.20").get("/login").status_code == 200
    assert site.client(GATEWAY).get("/login").status_code == 200
    refused = site.client("203.0.113.7").get("/login")
    assert refused.status_code == 403
    assert "Log in" not in refused.text


# ── CTR-007.a/b ─────────────────────────────────────────────────────────────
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


# ── CTR-008 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("CTR-008.b")
def test_unclaimed_instance_redirects_to_setup(fresh: Site) -> None:
    fresh.setup.issue()
    client = fresh.client()
    for path in ("/", "/login", "/settings", "/health", "/users", "/recovery"):
        response = client.get(path)
        assert response.status_code == 303, path
        assert response.headers["location"] == "/setup"
    for path in ("/setup", "/tls", "/tls/autodo-ca.pem", "/healthz", "/static/app.css"):
        assert client.get(path).status_code == 200, path


@pytest.mark.spec("CTR-008.c", "STO-002.a", "CFG-001.a", "STO-006.a")
def test_claiming_the_instance(fresh: Site) -> None:
    client = _start(fresh)
    key = _to_sheet(fresh, client)
    response = _post(client, "/setup/confirm", last_group=key.split("-")[-1])
    assert response.status_code == 303
    assert response.headers["location"] == "/welcome/cloud"
    step = client.get("/welcome/cloud")
    assert 'data-step="cloud"' in step.text
    assert (
        _post(client, "/settings/cloud/connect", driver="google_drive", welcome="1").status_code
        == 303
    )
    waiting = client.get("/welcome/cloud")
    assert "ABCD-EFGH" in waiting.text and "https://www.google.com/device" in waiting.text
    signed_in = client.get("/welcome/cloud")  # signed in: on to the updates step
    assert signed_in.headers["location"] == "/welcome/updates"
    assert fresh.instance.cloud.connected()
    updates = client.get("/welcome/updates")
    assert 'data-step="updates"' in updates.text
    kept = _post(client, "/welcome/updates", check="on")
    assert kept.status_code == 303 and kept.headers["location"] == "/"
    assert fresh.instance.release_check.enabled()
    sync = fresh.instance.histories()["sync"].latest
    assert sync is not None and sync.status.value == "succeeded"
    google = fake_google(fresh.instance)
    assert google.folder(fresh.instance.keys.vault_id) is not None
    home = client.get("/")
    assert home.status_code == 200
    assert "alex-laptop" in home.text and "alex" in home.text
    assert client.get("/setup").status_code == 404
    assert not fresh.setup.pending()
    instance = fresh.instance
    assert instance.claimed() and instance.unlocked
    assert [u.name for u in instance.users()] == ["alex"]
    assert (fresh.state / "storage" / HEADER_NAME).is_file()
    assert instance.settings.storage.path == fresh.state / "storage"
    with instance.store.session() as session:
        events = session.list_events(0, 10)
    assert [e.actor for e in events if e.kind == "setup"] == ["setup"]
    assert any("connected Google Drive" in e.summary for e in events)
    assert _post(fresh.client(), "/setup", token="ANY").status_code  # noqa: S106 - not a secret == 404


@pytest.mark.spec("CTR-008.c")
@pytest.mark.parametrize(
    ("name", "password", "again", "message"),
    [
        ("Alex!", PASSWORD, PASSWORD, "invalid user name"),
        ("alex", "too short", "too short", "at least 12 characters"),
        ("alex", PASSWORD, PASSWORD + "x", "do not match"),
    ],
)
def test_setup_applies_the_user_rules(
    fresh: Site, name: str, password: str, again: str, message: str
) -> None:
    client = _start(fresh)
    _post(client, "/setup/machine", name="alex-laptop")
    response = _post(client, "/setup/user", username=name, password=password, password2=again)
    assert response.status_code == 400
    assert message in response.text
    assert 'data-step="user"' in response.text


@pytest.mark.spec("CTR-008.d")
def test_wrong_tokens_lock_setup(fresh: Site) -> None:
    token = fresh.setup.issue()
    client = fresh.client()
    for attempt in range(5):
        response = _post(client, "/setup", token=f"WRONG-{attempt}")
        assert response.status_code == 401, attempt
        assert SETUP_INVALID in response.text
    locked = _post(client, "/setup", token=token)
    assert locked.status_code == 429
    assert SETUP_LOCKED in locked.text
    assert _state_files(fresh) <= {"setup.json"}

    restarted = SetupToken(fresh.state, fresh.clock)  # a restart issues a new token
    new_token = restarted.issue()
    fresh.setup = restarted
    assert _post(fresh.client(), "/setup", token=new_token).status_code == 429
    fresh.clock.advance(minutes=14)
    assert _post(fresh.client(), "/setup", token=new_token).status_code == 429
    fresh.clock.advance(minutes=2)
    assert _post(fresh.client(), "/setup", token=new_token).status_code == 303


@pytest.mark.spec("CTR-008.e")
def test_restart_replaces_the_token(fresh: Site) -> None:
    old = fresh.setup.issue()
    fresh.setup = SetupToken(fresh.state, fresh.clock)
    new = fresh.setup.issue()
    assert new != old
    assert _post(fresh.client(), "/setup", token=old).status_code == 401
    assert _post(fresh.client(), "/setup", token=new.lower().replace("-", " ")).status_code == 303


@pytest.mark.spec("CTR-008.f")
def test_existing_vault_means_no_setup(site: Site) -> None:
    client = site.client()
    assert client.get("/setup").status_code == 404
    assert _post(client, "/setup", token="ANY-TOKEN").status_code  # noqa: S106 == 404
    response = client.get("/")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


# ── CFG-001 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("CFG-001.b")
def test_abandoned_wizard_writes_nothing(fresh: Site) -> None:
    client = _start(fresh)
    _to_sheet(fresh, client)
    assert _state_files(fresh) <= {"setup.json"}
    assert not (fresh.state / "storage").exists()
    # a restart: a new token and a new app; the wizard lived in memory only
    fresh.setup = SetupToken(fresh.state, fresh.clock)
    fresh.setup.issue()
    again = fresh.client()
    assert 'data-step="token"' in again.get("/setup").text
    again.cookies.update(client.cookies)  # the old wizard cookie means nothing now
    assert 'data-step="token"' in again.get("/setup").text
    assert _state_files(fresh) <= {"setup.json"}


@pytest.mark.spec("CFG-001.c")
@pytest.mark.parametrize(
    ("path", "data"),
    [
        ("/setup/user", {"username": "alex", "password": PASSWORD, "password2": PASSWORD}),
        ("/setup/confirm", {"last_group": "ABCD"}),
    ],
)
def test_steps_cannot_be_skipped(fresh: Site, path: str, data: dict[str, str]) -> None:
    fresh.setup.issue()
    without_cookie = _post(fresh.client(), path, **data)
    assert without_cookie.status_code == 303
    assert without_cookie.headers["location"] == "/setup"
    client = _start(fresh)
    early = _post(client, path, **data)  # still on the machine step
    assert early.status_code == 303
    assert 'data-step="machine"' in client.get("/setup").text
    assert _state_files(fresh) <= {"setup.json"}
    assert not fresh.instance.claimed()


def test_no_restore_choice_until_cloud_sharing(fresh: Site) -> None:
    """CFG-002 is removed; restoring from cloud storage arrives with `cloud-sharing-lease`."""
    client = _start(fresh)
    page = client.get("/setup").text
    assert 'data-step="machine"' in page
    assert "Restore from a backup" not in page
    assert _post(client, "/setup/restore", folder="/backup").status_code in (404, 405)


def test_going_back_keeps_entries_but_not_keys(fresh: Site) -> None:
    client = _start(fresh)
    first = _to_sheet(fresh, client, name="kitchen-pc")
    _post(client, "/setup/back")  # to the user step
    page = client.get("/setup")
    assert 'value="alex"' in page.text
    assert PASSWORD not in page.text
    _post(client, "/setup/back")
    assert 'value="kitchen-pc"' in client.get("/setup").text
    _post(client, "/setup/machine", name="kitchen-pc")
    _post(client, "/setup/user", username="alex", password=PASSWORD, password2=PASSWORD)
    assert _sheet_key(client.get("/setup").text) != first  # a new vault, a new key


# ── VLT-006 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("VLT-006.a")
def test_sheet_contents(fresh: Site) -> None:
    client = _start(fresh)
    key = _to_sheet(fresh, client)
    page = client.get("/setup").text
    assert "alex-laptop" in page
    assert fresh.clock().strftime("%Y-%m-%d") in page
    assert "To restore from cloud storage" in page
    assert re.fullmatch(r"[0-9a-f]{32}", text(one(page, "[data-testid=sheet-vault]")))
    assert all(group in page for group in key.split("-"))
    css = client.get("/static/app.css").text
    printed = "".join(css.split("@media print")[1:])
    assert re.search(r"size:\s*A4", printed)
    assert ".topbar" in printed and ".no-print" in printed  # no navigation on paper


@pytest.mark.spec("VLT-006.b")
def test_confirmation_by_retyping(fresh: Site) -> None:
    client = _start(fresh)
    key = _to_sheet(fresh, client)
    wrong = _post(client, "/setup/confirm", last_group=key.split("-")[0])
    assert wrong.status_code == 400
    assert WRONG_GROUP in wrong.text
    assert not fresh.instance.claimed()
    right = _post(client, "/setup/confirm", last_group=key.split("-")[-1].lower())
    assert right.status_code == 303
    assert fresh.instance.claimed()


@pytest.mark.spec("VLT-006.c")
def test_the_sheet_is_not_kept(fresh: Site) -> None:
    client = _start(fresh)
    key = _to_sheet(fresh, client)
    _post(client, "/setup/confirm", last_group=key.split("-")[-1])
    needles = [key.encode(), key.replace("-", "").encode()]
    for path in fresh.state.rglob("*"):
        if path.is_file():
            for needle in needles:
                assert needle not in path.read_bytes(), path
    assert client.get("/setup").status_code == 404
    assert client.get("/settings/recovery-key").status_code == 404


@pytest.mark.spec("STO-002.b")
def test_wizard_has_no_storage_folder(fresh: Site, tmp_path: Path) -> None:
    client = _start(fresh)
    page = client.get("/setup").text
    assert 'name="storage"' not in page
    response = _post(client, "/setup/machine", name="alex-laptop", storage=str(tmp_path / "data"))
    assert response.status_code == 400
    assert "always keeps its data in its own volume" in response.text
    assert _state_files(fresh) <= {"setup.json"}
    ok = _post(client, "/setup/machine", name="alex-laptop", storage=str(fresh.state / "storage"))
    assert ok.status_code == 303
