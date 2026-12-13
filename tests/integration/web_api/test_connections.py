"""Model and mail connections, in the service and in Connections (platform/connections).

Synthetic only: example.com hosts, test servers on loopback, keys and passwords made at runtime.
"""

from __future__ import annotations

import dataclasses
import logging
import secrets
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.llm.fake import FakeFactory
from autodo.adapters.mail.imap import ImapSource
from autodo.adapters.state import save_settings
from autodo.core.llm.connections import check_connection
from autodo.core.llm.router import Answered
from autodo.instance import Instance
from autodo.llm import ActionRefused
from autodo.mail import ActionRefused as MailRefused
from autodo.ports.llm import ModelAnswer
from autodo.ports.mail import MailSource
from autodo.ports.store import Attribution
from tests.fixtures.imap_server import ImapTestServer, running
from tests.fixtures.instance import claim
from tests.fixtures.llm import SUMMARY, make_rig, summary
from tests.fixtures.llm_servers import Received, Reply, api_server
from tests.fixtures.mail import PASS, USER, Tls, tls
from tests.fixtures.ports import closed_port
from tests.fixtures.site import ORIGIN, Site, make_site
from tests.fixtures.synthetic.mail import numbered
from tests.fixtures.triage import Triaged, triaged

KEY = "sk-test-" + secrets.token_hex(8)
BACK_OFFICE = (
    "/api/office",
    "/api/office/did",
    "/api/office/may",
    "/api/office/know",
    "/api/office/connections",
    "/api/office/privacy",
    "/api/office/computer",
    "/api/office/computer/changes",
)


def _site(tmp_path: Path, factory: FakeFactory | None) -> Site:
    claimed = claim(tmp_path / "state", llm_factory=factory)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    return make_site(instance, claimed.clock, claimed.recovery_key)


@pytest.fixture
def fakes() -> FakeFactory:
    return FakeFactory()


@pytest.fixture
def llm_site(tmp_path: Path, fakes: FakeFactory) -> Iterator[Site]:
    site = _site(tmp_path, fakes)
    site.logged_in()  # unlocks the instance
    yield site
    site.instance.close()


@pytest.fixture
def sdk_site(tmp_path: Path) -> Iterator[Site]:
    """Real provider clients, talking to a test server."""
    site = _site(tmp_path, None)
    site.logged_in()  # unlocks the instance
    yield site
    site.instance.close()


def cloud(name: str = "cloud-small", **extra: str) -> dict[str, str]:
    return {
        "name": name,
        "kind": "openai_compatible",
        "base_url": "https://llm.example.com/v1",
        "model": "small-1",
        "model_class": "cloud_small",
        "api_key": "",
        "price_in": "",
        "price_out": "",
    } | extra


def local(
    name: str = "laptop-ollama", url: str = "http://host.containers.internal:11434/v1", **extra: str
) -> dict[str, str]:
    return cloud(name, base_url=url, model="small-local", model_class="local") | extra


def add(site: Site, fields: dict[str, Any]) -> int:
    return site.instance.llm.add_connection("alex", **fields).id


def add_in_app(app: TestClient, fields: dict[str, str]) -> Any:
    body = {k: fields[k] for k in ("name", "kind", "base_url", "model", "model_class", "api_key")}
    return app.post("/api/office/connections/models", json=body, headers={"Origin": ORIGIN})


def check(app: TestClient, connection: str) -> str:
    answer = app.post(f"/api/office/connections/{connection}/check", headers={"Origin": ORIGIN})
    assert answer.status_code == 200, answer.text
    return answer.json()["state"]


def shown(app: TestClient, kind: str, name: str) -> dict[str, Any]:
    listed = app.get("/api/office/connections").json()[kind]
    (found,) = [c for c in listed if c["name"] == name]
    return found


def events(site: Site) -> list[str]:
    with site.instance.store.session() as session:
        return [e.summary for e in session.list_events(0, 500)]


def answered_by(site: Site, workload: str, data: dict[str, str]) -> str:
    outcome = site.instance.llm.gateway.call(workload, data, "user:alex")
    assert isinstance(outcome, Answered), outcome
    return outcome.connection


# ── adding a model (CON-001) ─────────────────────────────────────────────────────
@pytest.mark.spec("CON-001.a")
def test_adding_a_cloud_model(llm_site: Site) -> None:
    made = add(llm_site, cloud(api_key=KEY, price_in="0.15", price_out="0.60"))
    c = llm_site.instance.llm.connection(made)
    assert (c.model_class.value, c.host, c.tied_instance_id) == (
        "cloud_small",
        "llm.example.com",
        None,
    )
    assert (c.price_in_micro, c.price_out_micro) == (150_000, 600_000)
    (added,) = [e for e in events(llm_site) if "added the model connection" in e]
    assert "cloud-small" in added and KEY not in added


@pytest.mark.spec("CON-001.b")
def test_adding_a_local_model_on_the_host(llm_site: Site) -> None:
    app = llm_site.logged_in()
    assert add_in_app(app, local()).status_code == 200
    (c,) = llm_site.instance.llm.connections()
    assert c.tied_instance_id == llm_site.instance.instance_id and c.api_key is None
    assert shown(app, "models", "laptop-ollama")["here"] is True


@pytest.mark.spec("CON-001.c")
@pytest.mark.parametrize(
    ("fields", "problem"),
    [
        (cloud(base_url="http://llm.example.com/v1"), "must use https"),
        (cloud(base_url="https://192.168.1.20/v1"), "local or LAN address"),
        (local(url="http://llm.example.com:11434/v1"), "must be on this machine or the LAN"),
        (cloud(model=""), "model id is required"),
        (cloud(price_in="-1"), "price must be a number"),
        (cloud(price_out="cheap"), "price must be a number"),
        (cloud(name="first"), "already exists"),
    ],
)
def test_invalid_connections_are_refused(
    llm_site: Site, fields: dict[str, str], problem: str
) -> None:
    if fields["name"] == "first":
        add(llm_site, cloud("first"))
    before = len(llm_site.instance.llm.connections())
    with pytest.raises(ActionRefused, match=problem):
        add(llm_site, fields)
    assert len(llm_site.instance.llm.connections()) == before
    if "price" not in problem:  # Connections sets no prices
        assert add_in_app(llm_site.logged_in(), fields).status_code == 422


# ── hosts and bindings (CON-002.c, CON-004.a) ───────────────────────────────────
@pytest.mark.spec("CON-002.c")
def test_declared_hosts_are_listed(llm_site: Site) -> None:
    add(llm_site, cloud())
    add(llm_site, local())
    hosts = {c.name: c.host for c in llm_site.instance.llm.connections()}
    assert hosts == {"cloud-small": "llm.example.com", "laptop-ollama": "host.containers.internal"}


@pytest.mark.spec("CON-004.a")
def test_tied_connection_on_another_instance(llm_site: Site, fakes: FakeFactory) -> None:
    fields = check_connection(
        "sam-ollama", "openai_compatible", "http://192.168.1.30:11434/v1", "m", "local", "", ""
    )
    with llm_site.instance.store.session() as session:
        foreign = session.add_connection(
            fields,
            None,
            "instance-elsewhere",
            Attribution("user:sam", "instance-elsewhere", llm_site.clock()),
        )
    other = fakes.model("sam-ollama", summary())
    app = llm_site.logged_in()
    assert shown(app, "models", "sam-ollama")["state"] == "needs_you"
    refused = app.post(f"/api/office/connections/model:{foreign}/check", headers={"Origin": ORIGIN})
    assert refused.status_code == 404
    outcome = llm_site.instance.llm.gateway.call(
        "redact.entities", {"texts": ["Synthetic."]}, "user:alex"
    )
    assert outcome.__class__.__name__ == "Waiting"
    assert other.received == []
    removed = app.delete(f"/api/office/connections/model:{foreign}", headers={"Origin": ORIGIN})
    assert removed.status_code == 200
    assert llm_site.instance.llm.connections() == []


# ── keys (CON-003.a/b) ───────────────────────────────────────────────────────────
def _echo(request: Received) -> Reply:
    return Reply(401, {"error": {"message": "bad credentials", "headers": request.headers}})


@pytest.mark.spec("CON-003.a")
def test_the_key_is_never_shown_again(sdk_site: Site, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    app = sdk_site.logged_in()
    with api_server() as server:
        server.reply = lambda request: server.received.append(request) or _echo(request)  # type: ignore[method-assign]
        added = add_in_app(app, local(url=f"{server.url}/v1", api_key=KEY))
    assert server.received[0].headers["authorization"] == f"Bearer {KEY}"
    assert added.json()["state"] == "needs_you"
    answers = [added.text] + [app.get(path).text for path in BACK_OFFICE]
    for answer in answers:
        assert KEY not in answer
    assert KEY not in " ".join(events(sdk_site))
    assert KEY not in caplog.text
    (c,) = sdk_site.instance.llm.connections()
    assert "HTTP 401" in c.last_test_message and KEY not in c.last_test_message


@pytest.mark.spec("CON-003.b")
def test_an_empty_key_field_keeps_the_key(sdk_site: Site) -> None:
    llm = sdk_site.instance.llm
    with api_server(Reply(200, {})) as server:
        made = add(sdk_site, local(url=f"{server.url}/v1", api_key=KEY))
        fields: dict[str, Any] = local(url=f"{server.url}/v1", price_in="0.20") | {"api_key": ""}
        llm.update_connection("alex", made, **fields)
        llm.test_connection("alex", made)
    assert server.received[-1].headers["authorization"] == f"Bearer {KEY}"
    assert llm.connection(made).price_in_micro == 200_000


# ── checking a model (CON-005) ───────────────────────────────────────────────────
@pytest.mark.spec("CON-005.a")
def test_a_reachable_model(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("laptop-ollama", {"ok": True, "confidence": 1}, latency_ms=42)
    app = llm_site.logged_in()
    made = add(llm_site, local())
    assert check(app, f"model:{made}") == "fine"
    c = llm_site.instance.llm.connection(made)
    assert c.last_test_ok and "answered in 42 ms" in c.last_test_message
    assert c.last_test_at == llm_site.clock()
    assert shown(app, "models", "laptop-ollama")["state"] == "fine"


@pytest.mark.spec("CON-005.b")
def test_an_unreachable_model(sdk_site: Site) -> None:
    app = sdk_site.logged_in()
    with closed_port() as port:
        made = add(sdk_site, local(url=f"http://127.0.0.1:{port}/v1", api_key=KEY))
        assert check(app, f"model:{made}") == "needs_you"
    c = sdk_site.instance.llm.connection(made)
    assert "could not connect" in c.last_test_message and KEY not in c.last_test_message
    assert shown(app, "models", "laptop-ollama")["state"] == "needs_you"


@pytest.mark.spec("CON-005.c")
def test_a_wrong_address_that_answers(sdk_site: Site) -> None:
    app = sdk_site.logged_in()
    with api_server(Reply(200, {"error": "Unexpected endpoint or method."})) as server:
        made = add(sdk_site, local(url=server.url))
        assert check(app, f"model:{made}") == "needs_you"
    message = sdk_site.instance.llm.connection(made).last_test_message
    assert "/v1" in message and "Unexpected" not in message


@pytest.mark.spec("CON-005.d")
def test_an_answer_that_is_not_usable(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("laptop-ollama", ModelAnswer('{"ok": tr', 20, 1024, 30, b"", truncated=True))
    made = add(llm_site, local())
    assert check(llm_site.logged_in(), f"model:{made}") == "needs_you"
    assert "cut off at the output limit" in llm_site.instance.llm.connection(made).last_test_message


# ── removing and switching off (CON-006.b, CON-007) ─────────────────────────────
@pytest.mark.spec("CON-006.b")
def test_removing_keeps_the_history(llm_site: Site, fakes: FakeFactory) -> None:
    llm = llm_site.instance.llm
    llm.registry.register(SUMMARY)
    cloud_model = fakes.model("cloud-small", summary())
    made = add(llm_site, cloud())
    llm.set_policy("alex", "*", "local_first", "", "0.8", "send", "", "0", "off")
    llm.set_policy("alex", "test.summary", "cloud_only")
    llm.gateway.call("test.summary", {"subject": "s", "body": "b"}, "user:alex")
    app = llm_site.logged_in()
    assert app.delete(
        f"/api/office/connections/model:{made}", headers={"Origin": ORIGIN}
    ).is_success
    assert "alex removed the model connection cloud-small" in events(llm_site)
    outcome = llm.gateway.call("test.summary", {"subject": "s", "body": "b"}, "user:alex")
    assert outcome.__class__.__name__ == "Waiting"
    assert len(cloud_model.received) == 1
    (gone,) = llm.all_connections()
    assert gone.name == "cloud-small" and gone.removed_at is not None
    entries, _total = llm.egress(None, made, 0, 10)
    assert len(entries) == 1


@pytest.mark.spec("CON-007.a", "CON-007.b")
def test_a_model_that_is_off_is_not_used(llm_site: Site, fakes: FakeFactory) -> None:
    llm = llm_site.instance.llm
    llm.registry.register(SUMMARY)
    llm.set_policy("alex", "*", "local_first", "", "0.8", "send", "", "0", "off")
    on_laptop = fakes.model("local-test", summary("local"))
    fakes.model("cloud-small", summary("cloud"))
    first = add(llm_site, local("local-test"))
    add(llm_site, cloud("cloud-small"))
    app = llm_site.logged_in()
    data = {"subject": "s", "body": "b"}
    switch = f"/api/office/connections/model:{first}/enabled"
    assert app.put(switch, json={"on": False}, headers={"Origin": ORIGIN}).is_success
    assert answered_by(llm_site, "test.summary", data) == "cloud-small"
    assert on_laptop.received == []
    assert shown(app, "models", "local-test")["enabled"] is False
    assert "alex switched the model connection local-test off" in events(llm_site)
    assert app.put(switch, json={"on": True}, headers={"Origin": ORIGIN}).is_success
    assert answered_by(llm_site, "test.summary", data) == "local-test"
    back = llm.connection(first)
    assert (back.enabled, back.model) == (True, "small-local")


# ── embedding models (CON-015) ───────────────────────────────────────────────────
@pytest.mark.spec("CON-015.a")
def test_adding_a_local_embedding_model(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("laptop-embed").embedder = lambda _text: [0.01] * 768
    llm = llm_site.instance.llm
    made = llm.add_connection("alex", **local("laptop-embed", model="embed-local"), embedding=True)
    assert made.embedding and made.tied_instance_id == llm_site.instance.instance_id
    ok, message = llm.test_connection("alex", made.id)
    assert ok and "vector length 768" in message
    assert any("embedding model" in e for e in events(llm_site))


@pytest.mark.spec("CON-015.c")
def test_an_embedding_model_is_not_offered_in_chat(tmp_path: Path) -> None:
    rig = make_rig(tmp_path / "state")
    try:
        rig.add("local-chat", "local")
        rig.add("laptop-embed", "local", embedding=True)
        rig.policy("chat.respond", "local_first")
        assert [c.name for c in rig.instance.chat.models()] == ["local-chat"]
    finally:
        rig.instance.close()


# ── mail connections (CON-003.c, CON-008, CON-010 to CON-013) ───────────────────
@dataclass
class MailSite:
    site: Site
    app: TestClient
    server: ImapTestServer
    cert: Tls

    def add(self, name: str = "home-mail", **fields: object) -> Any:
        body = {
            "name": name,
            "host": "127.0.0.1",
            "port": self.server.port,
            "security": "starttls",
            "username": USER,
            "password": PASS,
        } | fields
        return self.app.post(
            "/api/office/connections/mailboxes", json=body, headers={"Origin": ORIGIN}
        )

    def connection_id(self, name: str = "home-mail") -> int:
        return next(c.id for c in self.site.instance.mail.connections() if c.name == name)


def _use(site: Site, source: MailSource) -> None:
    site.instance.options = dataclasses.replace(site.instance.options, mail_source=source)


@pytest.fixture
def mail_site(tmp_path: Path) -> Iterator[MailSite]:
    cert = tls()
    site = _site(tmp_path, FakeFactory())
    _use(site, ImapSource(cafile=cert.cafile(tmp_path)))
    try:
        with running(ImapTestServer(context=cert.context)) as server:
            yield MailSite(site, site.logged_in(), server, cert)
    finally:
        site.instance.close()


@pytest.mark.spec("CON-008.a")
def test_adding_a_mail_connection(mail_site: MailSite) -> None:
    added = mail_site.add()
    assert added.status_code == 200, added.text
    assert added.json()["state"] == "fine"
    box = shown(mail_site.app, "mailboxes", "home-mail")
    assert box["area"] == mail_site.site.instance.scopes.default_area().id
    (c,) = mail_site.site.instance.mail.connections()
    assert c.tied_instance_id == mail_site.site.instance.instance_id
    (event,) = [e for e in events(mail_site.site) if "added the mailbox home-mail" in e]
    assert PASS not in event


@pytest.mark.spec("CON-008.b")
@pytest.mark.parametrize(
    "fields",
    [
        {"host": ""},
        {"host": "imaps://imap.example.com/"},
        {"port": 0},
        {"port": 70000},
        {"username": ""},
        {"password": ""},
    ],
)
def test_invalid_mail_connections_are_refused(mail_site: MailSite, fields: dict[str, Any]) -> None:
    assert mail_site.add(**fields).status_code == 422
    assert mail_site.site.instance.mail.connections() == []


@pytest.mark.spec("CON-008.b")
def test_a_duplicate_name_is_refused(mail_site: MailSite) -> None:
    assert mail_site.add().status_code == 200
    assert mail_site.add().status_code == 422
    assert len(mail_site.site.instance.mail.connections()) == 1


@pytest.mark.spec("CON-008.c")
def test_removing_keeps_the_mail(mail_site: MailSite) -> None:
    mail_site.add()
    mail_site.site.instance.run_job("mail-sweep")  # the first sweep marks where new mail starts
    for raw in numbered(3):
        mail_site.server.deliver(raw)
    mail_site.site.instance.run_job("mail-sweep")
    cid = mail_site.connection_id()
    gone = mail_site.app.delete(f"/api/office/connections/mail:{cid}", headers={"Origin": ORIGIN})
    assert gone.status_code == 200
    assert mail_site.site.instance.mail.connections() == []
    mail_site.server.deliver(numbered(4)[-1])
    mail_site.site.instance.run_job("mail-sweep")
    _rows, total = mail_site.site.instance.mail.mails(None, None, 0)
    assert total == 3


@pytest.mark.spec("CON-010.a")
def test_a_working_connection(mail_site: MailSite) -> None:
    mail_site.server.add_folder("Sent", "\\Sent")
    for raw in numbered(4):
        mail_site.server.deliver(raw)
    mail_site.add()
    cid = mail_site.connection_id()
    assert check(mail_site.app, f"mail:{cid}") == "fine"
    result = mail_site.site.instance.mail.test_connection("alex", cid)
    assert result.state == "reachable"
    assert "4 messages in INBOX" in result.message
    assert "sent mailbox Sent" in result.message and "moves supported" in result.message


@pytest.mark.spec("CON-010.b")
def test_nothing_listening(mail_site: MailSite) -> None:
    with closed_port() as port:
        assert mail_site.add(port=port).json()["state"] == "needs_you"
        cid = mail_site.connection_id()
        assert mail_site.site.instance.mail.test_connection("alex", cid).state == "not reachable"
    assert shown(mail_site.app, "mailboxes", "home-mail")["state"] == "needs_you"


@pytest.mark.spec("CON-010.c")
def test_a_wrong_password(mail_site: MailSite) -> None:
    mail_site.server.refuse_login = True
    mail_site.add()
    cid = mail_site.connection_id()
    assert mail_site.site.instance.mail.test_connection("alex", cid).state == "login failed"
    box = shown(mail_site.app, "mailboxes", "home-mail")
    assert (box["state"], box["action"]) == ("needs_you", "sign_in")


@pytest.mark.spec("CON-003.c")
def test_a_mail_password_is_never_shown_again(
    mail_site: MailSite, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    mail_site.server.refuse_login = True  # its NO echoes the command, password included
    answers = [mail_site.add().text]
    cid = mail_site.connection_id()
    answers.append(
        mail_site.app.post(
            f"/api/office/connections/mail:{cid}/check", headers={"Origin": ORIGIN}
        ).text
    )
    mail_site.site.instance.run_job("mail-sweep")
    answers += [mail_site.app.get(path).text for path in (*BACK_OFFICE, "/api/today")]
    for answer in answers:
        assert PASS not in answer
    assert PASS not in " ".join(events(mail_site.site))
    history = mail_site.site.instance.histories()["mail-sweep"].latest
    assert history is not None and PASS not in history.message
    assert PASS not in caplog.text


def presets(app: TestClient) -> dict[str, dict[str, Any]]:
    found = app.get("/api/office/connections/presets").json()
    return {p["id"]: p for p in found["mailboxes"] + found["models"]}


@pytest.mark.spec("CON-011.a")
def test_the_proton_bridge_preset(mail_site: MailSite) -> None:
    mail_site.site.host_probe.open.add(("127.0.0.1", 1143))
    bridge = presets(mail_site.app)["proton-bridge"]
    assert (bridge["host"], bridge["port"], bridge["security"]) == ("127.0.0.1", 1143, "starttls")


def test_each_preset_is_offered_once(mail_site: MailSite) -> None:
    found = mail_site.app.get("/api/office/connections/presets").json()
    for kind in ("mailboxes", "models"):
        ids = [p["id"] for p in found[kind]]
        assert len(ids) == len(set(ids)), (kind, ids)


@pytest.mark.spec("CON-011.e")
def test_bridge_not_answering(mail_site: MailSite) -> None:
    assert presets(mail_site.app)["proton-bridge"]["host"] == ""


@pytest.mark.spec("CON-011.b")
def test_the_gmail_preset(mail_site: MailSite) -> None:
    gmail = presets(mail_site.app)["gmail"]
    assert (gmail["host"], gmail["port"], gmail["security"]) == ("imap.gmail.com", 993, "tls")


@pytest.mark.spec("CON-011.d")
@pytest.mark.parametrize(
    ("preset", "expected"),
    [
        ("proton-bridge", ("label mailboxes", "Labels/", "\\Archive", "Folders/")),
        ("gmail", ("label mailboxes", "", "\\All", "")),
        ("other", ("keywords", "", "\\Archive", "")),
    ],
)
def test_presets_fill_in_the_tidy_settings(
    mail_site: MailSite, preset: str, expected: tuple[str, str, str, str]
) -> None:
    assert mail_site.add("preset-mail", preset=preset).status_code == 200
    (c,) = mail_site.site.instance.mail.connections()
    assert (c.label_mode, c.label_prefix, c.completed_folder, c.folder_prefix) == expected
    assert not c.tidy


@pytest.mark.spec("CON-016.a")
@pytest.mark.parametrize(
    ("preset", "webmail"), [("proton-bridge", "proton"), ("gmail", "gmail"), ("other", "")]
)
def test_presets_fill_in_the_web_mail(mail_site: MailSite, preset: str, webmail: str) -> None:
    assert mail_site.add("preset-mail", preset=preset).status_code == 200
    (c,) = mail_site.site.instance.mail.connections()
    assert c.webmail == webmail


@pytest.mark.spec("CON-016.b")
def test_changing_the_web_mail(mail_site: MailSite) -> None:
    assert mail_site.add("other-mail", preset="other").status_code == 200
    instance = mail_site.site.instance
    (c,) = instance.mail.connections()
    instance.mail.update_connection(
        "alex", c.id, c.name, c.host, str(c.port), c.security.value, c.user, "",
        str(c.scope_id), c.sweep_sent, "proton",
    )  # fmt: skip
    assert instance.mail.connection(c.id).webmail == "proton"
    (event,) = [e for e in events(mail_site.site) if "changed the mailbox" in e]
    assert "web mail none → proton" in event


@pytest.mark.spec("CON-013.a")
def test_the_address_the_app_is_reached_from(mail_site: MailSite) -> None:
    site = mail_site.site
    save_settings(site.instance.paths, site.instance.settings.with_web(True, ()))
    site.instance.reload()
    site.host_probe.open.add(("169.254.73.254", 1143))
    app = site.logged_in(address="169.254.73.254")
    assert presets(app)["proton-bridge"]["host"] == "169.254.73.254"


# ── mailbox action settings (CON-012) ───────────────────────────────────────────
@pytest.fixture
def bare(tmp_path: Path) -> Iterator[Triaged]:
    """The test server without an ``\\Archive`` mailbox and without new keywords."""
    cert = tls()
    with triaged(tmp_path, ImapTestServer(context=cert.context), cert) as t:
        yield t


TIDY = ("keywords", "", "\\Archive", "", "Noise")


@pytest.mark.spec("CON-012.a")
def test_tidying_is_off_until_turned_on(tmp_path: Path) -> None:
    with triaged(tmp_path) as t:
        added = t.add(tidy=False)
        t.deliver("Weekly deals")
        t.sweep()
        assert t.actions("Weekly deals") == []
        assert t.writes() == []
        assert not t.instance.mail.connection(added.id).tidy


@pytest.mark.spec("CON-012.b")
def test_turning_tidying_on_checks_the_server(bare: Triaged) -> None:
    added = bare.add(tidy=False)
    mail = bare.instance.mail
    with pytest.raises(MailRefused, match=r"\\Archive"):
        mail.set_tidy("alex", added.id, True, *TIDY)
    assert not mail.connection(added.id).tidy
    bare.server.add_folder("Archive", "\\Archive")
    mail.set_tidy("alex", added.id, True, *TIDY)
    assert mail.connection(added.id).tidy
    with bare.instance.store.session() as session:
        assert any("tidying" in e.summary.lower() for e in session.list_events(0, 100))


@pytest.mark.spec("CON-012.c")
def test_the_check_reports_what_the_server_can_do(bare: Triaged) -> None:
    bare.server.add_folder("Archive", "\\Archive")
    bare.server.permanent_flags = ("\\Seen", "\\Deleted")
    added = bare.add()
    result = bare.instance.mail.test_connection("alex", added.id)
    assert "moves supported" in result.message and "completed folder: Archive" in result.message
    assert "this server can't keep labels as keywords" in result.message
