"""Setting up, logging in and First run through the API (CFG-020 to CFG-030). Synthetic only:
the test IMAP server, fake drives, a fake model runtime and a recording release feed."""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.llm.fake import FakeFactory
from autodo.adapters.mail.imap import ImapSource
from autodo.core.jobs import JobStatus
from autodo.instance import Instance
from autodo.ports.llm import ModelInfo
from tests.fixtures.cloud import fake_google
from tests.fixtures.imap_server import ImapTestServer, running
from tests.fixtures.instance import PASSWORD, Clock, new_instance
from tests.fixtures.llm import stored_service
from tests.fixtures.mail import PASS, USER, tls
from tests.fixtures.releases import Network, feed, releases_json
from tests.fixtures.scopes import line
from tests.fixtures.sharing import Pair, drivers, pair
from tests.fixtures.site import ORIGIN, Site, make_site
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web_api.conftest import app_client

HEADERS = {"Origin": ORIGIN}
NEW_PASSWORD = "a new synthetic passphrase"  # noqa: S105 - synthetic


def call(client: TestClient, method: str, path: str, body: object = None) -> Any:
    return client.request(method, f"/api{path}", json=body, headers=HEADERS)


def to_sheet(site: Site, client: TestClient, user: str = "alex") -> None:
    assert call(client, "POST", "/firstrun/setup/token", {"token": site.setup.issue()}).is_success
    assert call(client, "POST", "/firstrun/setup/start", {"existing": False}).is_success
    machine = {"computer": "alex-laptop", "language": "en"}
    assert call(client, "PUT", "/firstrun/setup/machine", machine).is_success
    made = {"user": user, "password": PASSWORD, "password2": PASSWORD}
    assert call(client, "PUT", "/firstrun/setup/user", made).is_success


def set_up(site: Site, built: Path) -> TestClient:
    """A fresh instance, set up; ``alex`` is logged in, on First run."""
    client = app_client(site, built)
    to_sheet(site, client)
    sheet = call(client, "GET", "/firstrun/setup").json()["sheet"]
    done = call(client, "POST", "/firstrun/setup/confirm", {"last_group": sheet["groups"][-1]})
    assert done.status_code == 200, done.text
    assert done.json() == {"to": "/firstrun"}
    return client


def state(client: TestClient) -> dict[str, Any]:
    found = call(client, "GET", "/firstrun")
    assert found.status_code == 200, found.text
    return found.json()


def login(site: Site, built: Path, user: str = "alex", next: str = "") -> tuple[TestClient, Any]:
    client = app_client(site, built)
    body = {"user": user, "password": PASSWORD, "next": next}
    return client, call(client, "POST", "/firstrun/login", body)


@pytest.fixture
def started(fresh: Site, built: Path) -> Iterator[tuple[Site, TestClient]]:
    yield fresh, set_up(fresh, built)


# ── setting up this computer (CFG-020) ───────────────────────────────────────
@pytest.mark.spec("CFG-020.a")
def test_a_fresh_instance(fresh: Site, built: Path) -> None:
    unclaimed = app_client(fresh, built)
    assert unclaimed.get("/").headers["location"] == "/setup"
    assert unclaimed.get("/setup").status_code == 200
    client = set_up(fresh, built)
    instance = fresh.instance
    assert instance.claimed()
    assert [a.name for a in instance.scopes.areas()] == ["Household"]
    found = state(client)
    assert found["for_you"] and found["next"] == "hello"
    assert client.get("/setup").status_code == 404
    assert call(client, "GET", "/firstrun/setup").status_code == 404


@pytest.mark.spec("CFG-020.b")
def test_nothing_before_the_recovery_sheet(fresh: Site, built: Path) -> None:
    client = app_client(fresh, built)
    to_sheet(fresh, client)
    assert call(client, "GET", "/firstrun/setup").json()["step"] == "sheet"
    paths = fresh.instance.paths
    fresh.instance.close()
    restarted = make_site(Instance(paths.root, fresh.clock, fresh.instance.options), fresh.clock)
    assert not paths.instance_file.exists() and not paths.db.exists()
    assert not (paths.default_storage / "vault.json").exists()
    again = app_client(restarted, built)
    assert call(again, "GET", "/firstrun/setup").json()["step"] == "token"
    restarted.instance.close()


@pytest.mark.spec("CFG-020.d")
def test_steps_cannot_be_skipped(fresh: Site, built: Path) -> None:
    stranger = app_client(fresh, built)
    machine = {"computer": "alex-laptop", "language": "en"}
    refused = call(stranger, "PUT", "/firstrun/setup/machine", machine)
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "start_again"
    client = app_client(fresh, built)
    assert call(client, "POST", "/firstrun/setup/token", {"token": fresh.setup.issue()}).is_success
    assert call(client, "PUT", "/firstrun/setup/machine", machine).status_code == 409
    made = {"user": "alex", "password": PASSWORD, "password2": PASSWORD}
    assert call(client, "POST", "/firstrun/setup/start", {"existing": False}).is_success
    skipped = call(client, "PUT", "/firstrun/setup/user", made)
    assert skipped.status_code == 409 and skipped.json()["error"]["code"] == "wrong_step"
    assert call(client, "POST", "/firstrun/setup/confirm", {"last_group": "x"}).status_code == 409
    paths = fresh.instance.paths
    assert not fresh.instance.claimed()
    assert not paths.instance_file.exists() and not paths.db.exists()


@pytest.mark.spec("CFG-020.e")
def test_choosing_dutch(fresh: Site, built: Path) -> None:
    client = app_client(fresh, built)
    client.headers["Accept-Language"] = "en-GB,en;q=0.9"
    assert call(client, "POST", "/firstrun/setup/token", {"token": fresh.setup.issue()}).is_success
    assert call(client, "GET", "/firstrun/setup").json()["language"] == "en"
    assert call(client, "POST", "/firstrun/setup/start", {"existing": False}).is_success
    machine = {"computer": "alex-laptop", "language": "nl"}
    assert call(client, "PUT", "/firstrun/setup/machine", machine).is_success
    assert call(client, "GET", "/firstrun/setup").json()["language"] == "nl"
    made = {"user": "alex", "password": PASSWORD, "password2": PASSWORD}
    assert call(client, "PUT", "/firstrun/setup/user", made).is_success
    found = call(client, "GET", "/firstrun/setup").json()
    assert found["step"] == "sheet" and found["language"] == "nl"
    done = call(
        client, "POST", "/firstrun/setup/confirm", {"last_group": found["sheet"]["groups"][-1]}
    )
    assert done.status_code == 200, done.text
    assert call(client, "GET", "/settings").json()["settings"]
    values = {s["key"]: s["value"] for s in call(client, "GET", "/settings").json()["settings"]}
    assert values["region.language"] == "nl"


@pytest.mark.spec("CFG-020.c")
def test_existing_data(tmp_path: Path, built: Path) -> None:
    p: Pair = pair(tmp_path)
    try:
        p.alex.run_job("sync")
        p.clock.advance(minutes=11)
        instance = new_instance(
            tmp_path / "fresh", p.clock, cloud_drivers=drivers(p.google, tmp_path / "fresh-p")
        )
        site = make_site(instance, p.clock)
        client = app_client(site, built)
        token = {"token": site.setup.issue()}
        assert call(client, "POST", "/firstrun/setup/token", token).is_success
        assert call(client, "POST", "/firstrun/setup/start", {"existing": True}).is_success
        assert call(client, "POST", "/firstrun/setup/cloud", {"driver": "google_drive"}).is_success
        found: dict[str, Any] = {}
        for _ in range(400):
            found = call(client, "GET", "/firstrun/setup").json()
            if found["step"] == "folder":
                break
            time.sleep(0.025)
        assert found["step"] == "folder" and p.vault_id in found["vaults"]
        assert call(client, "PUT", "/firstrun/setup/vault", {"vault": p.vault_id}).is_success
        machine = {"computer": "alex-new-laptop", "language": "en"}
        assert call(client, "PUT", "/firstrun/setup/machine", machine).is_success
        unlock = {
            "user": "alex",
            "recovery_key": p.alex_claimed.recovery_key,
            "new_password": NEW_PASSWORD,
            "new_password2": NEW_PASSWORD,
            "take_over": True,
        }
        done = call(client, "POST", "/firstrun/setup/unlock", unlock)
        assert done.status_code == 200, done.text
        assert done.json() == {"to": "/"}
        found = state(client)
        assert not found["for_you"] and found["done"]
        instance.close()
    finally:
        p.close()


# ── logging in (CFG-021) ─────────────────────────────────────────────────────
@pytest.mark.spec("CFG-021.a")
def test_back_where_you_were(site: Site, built: Path) -> None:
    client = app_client(site, built)
    first = client.get("/money")
    assert first.status_code == 303
    assert first.headers["location"] == "/login?next=/money"
    assert client.get("/login").status_code == 200
    _, done = login(site, built, next="/money")
    assert done.status_code == 200 and done.json() == {"to": "/money"}
    assert "autodo_session" in done.headers["set-cookie"]
    _, elsewhere = login(site, built, next="https://elsewhere.example/")
    assert elsewhere.json() == {"to": "/"}
    _, again = login(site, built, next="/login?next=/login")
    assert again.json() == {"to": "/"}
    wrong = {"user": "sam", "password": "not the password", "next": ""}
    answers = [call(client, "POST", "/firstrun/login", wrong).status_code for _ in range(5)]
    assert answers == [401] * 5
    _, locked = login(site, built, user="sam")
    assert locked.status_code == 429


# ── First run comes once (CFG-022) ───────────────────────────────────────────
@pytest.mark.spec("CFG-022.a")
def test_coming_back_halfway(started: tuple[Site, TestClient], built: Path) -> None:
    site, client = started
    assert call(client, "PUT", "/firstrun/you", {"name": "Alex"}).is_success
    assert call(client, "POST", "/firstrun/mail/skip").is_success
    again, done = login(site, built)
    assert done.json() == {"to": "/firstrun"}
    found = state(again)
    assert found["next"] == "ai" and found["name"] == "Alex"
    assert found["answered"] == ["you"] and found["skipped"] == ["mail"]


@pytest.mark.spec("CFG-022.b")
def test_only_once(started: tuple[Site, TestClient], built: Path) -> None:
    site, client = started
    call(client, "PUT", "/firstrun/you", {"name": "Alex"})
    for question in ("mail", "ai", "backup", "papers"):
        assert call(client, "POST", f"/firstrun/{question}/skip").is_success
    call(client, "PUT", "/firstrun/trust", {"trust": "when_sure"})
    call(client, "PUT", "/firstrun/updates", {"check": False})
    assert state(client)["next"] == "report"
    assert call(client, "POST", "/firstrun/report").is_success
    site.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    for user in ("alex", "sam"):
        again, done = login(site, built, user=user)
        assert done.json() == {"to": "/"}, user
        assert state(again)["done"]
        assert not state(again)["for_you"]


@pytest.mark.spec("CFG-022.c")
def test_back_keeps_the_answers(started: tuple[Site, TestClient], tmp_path: Path) -> None:
    site, client = started
    cert = tls("imap.example.com")
    source = ImapSource(cafile=cert.cafile(tmp_path), resolve=lambda _host: "127.0.0.1")
    site.instance.mail.source = source
    with running(ImapTestServer(context=cert.context, implicit_tls=True)) as server:
        call(client, "PUT", "/firstrun/you", {"name": "Alex"})
        mailbox = {"preset": "gmail", "address": USER, "password": PASS}
        mailbox |= {"host": "imap.example.com", "port": server.port}
        assert call(client, "POST", "/firstrun/mail", mailbox).is_success
        call(client, "POST", "/firstrun/ai/skip")
        before = state(client)
        # Back twice shows what is stored; Next twice sends the same answers again
        call(client, "PUT", "/firstrun/you", {"name": "Alex"})
        again = call(client, "POST", "/firstrun/mail", mailbox)
        assert again.status_code == 409
        after = state(client)
        assert after["name"] == before["name"] == "Alex" and after["language"] == "en"
        assert after["mailbox"] == before["mailbox"]
        assert after["mailbox"] == {"address": USER, "connected": True, "certificate": None}
        assert len(site.instance.mail.connections()) == 1
        assert after["next"] == "backup"


# ── the questions (CFG-023 to CFG-028, CFG-030) ──────────────────────────────
@pytest.mark.spec("CFG-023.a")
def test_a_name_is_needed(started: tuple[Site, TestClient]) -> None:
    site, client = started
    site.instance.set_language("alex", "nl")
    asked = call(client, "PUT", "/firstrun/you", {"name": "Alex", "language": "en"})
    assert asked.status_code == 422, "the first question takes no language"
    empty = call(client, "PUT", "/firstrun/you", {"name": "  "})
    assert empty.status_code == 422 and empty.json()["error"]["fields"] == {"name": "missing"}
    assert state(client)["next"] == "hello"
    assert call(client, "PUT", "/firstrun/you", {"name": "Alex"}).is_success
    found = state(client)
    assert found["name"] == "Alex" and found["language"] == "nl" and found["next"] == "mail"
    assert site.instance.language() == "nl"
    assert site.instance.setting_store.get("alex", "you.name") == "Alex"


@pytest.mark.spec("CFG-024.a")
def test_connecting_a_mailbox(started: tuple[Site, TestClient], tmp_path: Path) -> None:
    site, client = started
    cert = tls("imap.example.com")
    source = ImapSource(cafile=cert.cafile(tmp_path), resolve=lambda _host: "127.0.0.1")
    site.instance.mail.source = source
    with running(ImapTestServer(context=cert.context, implicit_tls=True)) as server:
        call(client, "PUT", "/firstrun/you", {"name": "Alex"})
        wrong = {"preset": "gmail", "address": USER, "password": "not-the-app-password"}
        wrong |= {"host": "imap.example.com", "port": server.port}
        refused = call(client, "POST", "/firstrun/mail", wrong)
        assert refused.status_code == 422 and site.instance.mail.connections() == []
        right = wrong | {"password": PASS}
        done = call(client, "POST", "/firstrun/mail", right)
        assert done.status_code == 200, done.text
        assert "LOGIN" in server.names()
    (saved,) = site.instance.mail.connections()
    assert saved.user == USER and saved.last_test_ok
    found = call(client, "GET", "/firstrun")
    assert found.json()["mailbox"] == {"address": USER, "connected": True, "certificate": None}
    assert PASS not in found.text
    assert "mail" in found.json()["answered"]


@pytest.mark.spec("CFG-024.c")
def test_a_certificate_to_trust(started: tuple[Site, TestClient]) -> None:
    site, client = started
    site.instance.mail.source = ImapSource()
    with running(ImapTestServer(context=tls().context)) as server:
        call(client, "PUT", "/firstrun/you", {"name": "Alex"})
        body = {"preset": "proton-bridge", "address": USER, "password": PASS}
        body |= {"host": "127.0.0.1", "port": server.port}
        shown = call(client, "POST", "/firstrun/mail", body)
        assert shown.status_code == 422
        assert shown.json()["error"]["fields"] == {"password": "certificate_not_trusted"}
        found = state(client)
        mailbox = found["mailbox"]
        assert mailbox["connected"] is False and "mail" not in found["answered"]
        assert re.fullmatch(r"[0-9a-f]{64}", mailbox["certificate"])
        wrong = call(client, "POST", "/firstrun/mail/certificate", {"fingerprint": "0" * 64})
        assert wrong.status_code == 409
        trusted = call(
            client, "POST", "/firstrun/mail/certificate", {"fingerprint": mailbox["certificate"]}
        )
        assert trusted.status_code == 200, trusted.text
    found = state(client)
    assert found["mailbox"] == {"address": USER, "connected": True, "certificate": None}
    assert "mail" in found["answered"] and len(site.instance.mail.connections()) == 1


@pytest.mark.spec("CFG-024.b")
def test_mail_not_now(started: tuple[Site, TestClient]) -> None:
    site, client = started
    call(client, "PUT", "/firstrun/you", {"name": "Alex"})
    assert call(client, "POST", "/firstrun/mail/skip").is_success
    found = state(client)
    assert site.instance.mail.connections() == []
    assert found["skipped"] == ["mail"] and found["next"] == "ai"


@pytest.mark.spec("CFG-025.a")
def test_a_runtime_on_this_computer(
    started: tuple[Site, TestClient], monkeypatch: pytest.MonkeyPatch
) -> None:
    site, client = started
    site.host_probe.names["host.docker.internal"] = ["192.168.65.254"]
    site.host_probe.open.add(("192.168.65.254", 11434))
    factory = FakeFactory()
    factory.lists["Ollama"] = [ModelInfo("small-local", "small-local")]
    factory.model("small-local", {"ok": True, "confidence": 0.9})
    monkeypatch.setattr(site.instance.llm, "factory", factory)
    monkeypatch.setattr(site.instance.llm.gateway, "factory", factory)
    found = state(client)
    assert "ai" in found["questions"] and not found["model_reachable"]
    runtime = call(client, "GET", "/firstrun/model").json()
    assert runtime["url"] == "http://host.docker.internal:11434/v1"
    added = call(client, "POST", "/office/connections/ai", {"service": runtime["service"]})
    chosen = {"service": added.json()["id"], "model": "small-local"}
    assert call(client, "POST", "/firstrun/model", chosen).is_success
    (saved,) = site.instance.llm.services()
    assert saved.base_url == "http://host.docker.internal:11434/v1"
    assert site.instance.llm.settings().model == f"{saved.id}/small-local"
    after = state(client)
    assert after["model"] == {"name": "small-local", "connected": True}
    assert "ai" in after["answered"] and "ai" in after["questions"]


@pytest.mark.spec("CFG-025.b")
def test_not_asked_when_there_is_one(started: tuple[Site, TestClient]) -> None:
    site, client = started
    service = stored_service(site.instance, "local-a", "http://127.0.0.1:9/v1")
    site.instance.llm.choose_model("alex", service.id, "m")
    call(client, "PUT", "/firstrun/you", {"name": "Alex"})
    call(client, "POST", "/firstrun/mail/skip")
    found = state(client)
    assert found["next"] == "backup"
    assert found["questions"] == ["you", "mail", "backup", "papers", "trust", "updates"]


@pytest.mark.spec("CFG-026.a")
def test_google_drive(started: tuple[Site, TestClient]) -> None:
    site, client = started
    assert call(client, "POST", "/firstrun/backup", {"driver": "google_drive"}).is_success
    waiting = state(client)
    assert waiting["backup_pending"]["code"] == "ABCD-EFGH"
    found = waiting
    for _ in range(400):  # connecting runs in the background (STO-020)
        found = state(client)
        if found["backup"] is not None and "backup" in found["answered"]:
            break
        time.sleep(0.025)
    assert found["backup"] == {
        "driver": "google_drive",
        "label": "Google Drive",
        "account": "alex@example.com",
    }
    assert "backup" in found["answered"]
    history = site.instance.histories().get("sync")
    assert history is not None and history.last_success is not None
    google = fake_google(site.instance)
    assert google.folder(site.instance.keys.vault_id) is not None


@pytest.mark.spec("CFG-026.b")
def test_backup_not_now(started: tuple[Site, TestClient]) -> None:
    site, client = started
    assert call(client, "POST", "/firstrun/backup/skip").is_success
    assert not site.instance.cloud.connected()
    assert "backup" in state(client)["skipped"]
    with site.instance.store.session() as session:
        codes = [e.code for e in session.list_events(0, 20)]
    assert "cloud.skipped" in codes


@pytest.mark.spec("CFG-030.a")
def test_papers_in_the_drive(started: tuple[Site, TestClient]) -> None:
    site, client = started
    call(client, "POST", "/firstrun/backup", {"driver": "google_drive"})
    for _ in range(400):
        found = state(client)
        if found["backup"] is not None and "backup" in found["answered"]:
            break
        time.sleep(0.025)
    unconfirmed = call(client, "PUT", "/firstrun/papers", {"copy_to": "drive"})
    assert unconfirmed.status_code == 422 and state(client)["papers"] == "nowhere"
    done = call(client, "PUT", "/firstrun/papers", {"copy_to": "drive", "confirm": True})
    assert done.is_success
    found = state(client)
    assert found["papers"] == "drive" and "papers" in found["answered"]
    assert site.instance.paper_copy.place() == "google_drive"
    assert found["next"] != "papers"
    with site.instance.store.session() as session:
        codes = [e.code for e in session.list_events(0, 20)]
    assert "paper_copy.service" in codes


@pytest.mark.spec("CFG-030.b")
def test_no_folder_mounted(
    started: tuple[Site, TestClient], monkeypatch: pytest.MonkeyPatch
) -> None:
    _, client = started
    monkeypatch.delenv("AUTODO_PAPERS_HOST_PATH", raising=False)
    assert state(client)["papers_folder"] is None
    body = {"copy_to": "this_computer", "confirm": True}
    refused = call(client, "PUT", "/firstrun/papers", body)
    assert refused.status_code == 422
    assert refused.json()["error"]["fields"] == {"answer": "no_folder"}
    assert state(client)["papers"] == "nowhere"


@pytest.mark.spec("CFG-030.c")
def test_papers_not_now(started: tuple[Site, TestClient]) -> None:
    _, client = started
    call(client, "POST", "/firstrun/backup/skip")
    drive = call(client, "PUT", "/firstrun/papers", {"copy_to": "drive", "confirm": True})
    assert drive.status_code == 422
    assert drive.json()["error"]["fields"] == {"answer": "no_drive"}
    assert call(client, "POST", "/firstrun/papers/skip").is_success
    found = state(client)
    assert found["papers"] == "nowhere" and "papers" in found["skipped"]


@pytest.mark.spec("CFG-027.a")
def test_the_trust_default(started: tuple[Site, TestClient]) -> None:
    site, client = started
    assert state(client)["trust"] == "when_sure"
    assert call(client, "PUT", "/firstrun/trust", {"trust": "when_sure"}).is_success
    assert state(client)["trust"] == "when_sure"
    assert site.instance.assistant.trust().value == "when_sure"
    assert call(client, "PUT", "/firstrun/trust", {"trust": "ask_first"}).is_success
    assert site.instance.assistant.trust().value == "ask_first"
    with site.instance.store.session() as session:
        events = session.list_events(0, 20)
    assert any(
        e.actor == "user:alex" and line(e) == "first_run.trust trust=when_sure" for e in events
    )


@pytest.fixture
def network() -> Network:
    return Network().serve(releases_json("1.2.0"))


@pytest.fixture
def recorded(tmp_path: Path, network: Network, built: Path) -> Iterator[tuple[Site, TestClient]]:
    clock = Clock()
    instance = new_instance(tmp_path / "fresh", clock, release_feed=feed(network))
    site = make_site(instance, clock)
    yield site, set_up(site, built)
    instance.close()


@pytest.mark.spec("CFG-028.a", "REL-017.a", "REL-017.b")
def test_keep_on(recorded: tuple[Site, TestClient], network: Network) -> None:
    site, client = recorded
    call(client, "PUT", "/firstrun/you", {"name": "Alex"})
    assert state(client)["updates"] is None
    assert network.requests == []
    assert call(client, "PUT", "/firstrun/updates", {"check": True}).is_success
    assert site.instance.release_check.enabled()
    assert len(network.requests) == 1
    with site.instance.store.session() as session:
        summaries = [line(e) for e in session.list_events(0, 30)]
    assert "release_check.on setup=yes" in summaries


@pytest.mark.spec("CFG-028.b", "REL-017.c")
def test_turn_off(recorded: tuple[Site, TestClient], network: Network) -> None:
    site, client = recorded
    assert call(client, "PUT", "/firstrun/updates", {"check": False}).is_success
    assert not site.instance.release_check.enabled()
    assert site.instance.release_check.answered()
    assert state(client)["updates"] is False
    on = call(client, "PUT", "/settings/updates.release_check", {"value": True})
    assert on.status_code == 200, on.text
    network.requests.clear()
    assert call(client, "PUT", "/settings/updates.release_check", {"value": False}).is_success
    with site.instance.store.session() as session:
        summaries = " ".join(line(e) for e in session.list_events(0, 30))
    assert "release_check.off setup=yes" in summaries
    assert "key=updates.release_check" in summaries
    assert network.requests == []


# ── the first report (CFG-029) ───────────────────────────────────────────────
@pytest.fixture
def mailbox(tmp_path: Path, built: Path) -> Iterator[tuple[Triaged, TestClient]]:
    with triaged(tmp_path) as t:
        site = make_site(t.instance, t.instance.clock)  # type: ignore[arg-type]
        t.add(tidy=False)
        from autodo.firstrun import FirstRun

        def inline(job: Callable[[], object]) -> None:
            job()

        FirstRun(t.instance, inline).begin("alex")
        client, done = login(site, built)
        assert done.json() == {"to": "/firstrun"}
        client.cookies.update(done.cookies)
        yield t, client


@pytest.mark.spec("CFG-029.a")
def test_the_first_report(mailbox: tuple[Triaged, TestClient]) -> None:
    t, client = mailbox
    for n in range(9):
        t.deliver(f"Synthetic newsletter {n}")
    for n in range(3):
        subject = f"Synthetic question {n}"
        t.decisions[subject] = ("action", 0.95, "someone must reply")
        t.deliver(subject)
    for question in ("you", "mail", "backup", "papers", "trust", "updates"):
        if question == "you":
            call(client, "PUT", "/firstrun/you", {"name": "Alex"})
        elif question == "trust":
            call(client, "PUT", "/firstrun/trust", {"trust": "when_sure"})
        elif question == "updates":
            call(client, "PUT", "/firstrun/updates", {"check": False})
        elif question != "mail":
            call(client, "POST", f"/firstrun/{question}/skip")
    assert call(client, "GET", "/firstrun/report").json()["started"] is False
    assert call(client, "POST", "/firstrun/report").is_success
    report = call(client, "GET", "/firstrun/report").json()
    assert report["finished"] and report["mailbox"]
    assert (report["read"], report["put_away"], report["need_you"]) == (12, 9, 3)
    assert report["weather"] == call(client, "GET", "/today").json()["weather"]
    history = t.instance.histories()["mail-sweep"]
    assert history.last_success is not None
    assert history.last_success.status is JobStatus.SUCCEEDED


@pytest.mark.spec("CFG-029.b")
def test_the_report_without_a_mailbox(started: tuple[Site, TestClient]) -> None:
    _, client = started
    call(client, "POST", "/firstrun/mail/skip")
    assert call(client, "POST", "/firstrun/report").is_success
    report = call(client, "GET", "/firstrun/report").json()
    assert not report["mailbox"] and not report["started"]
    assert report["weather"] == "fog"
