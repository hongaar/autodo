"""Model and mail connections, in the service and in Connections (platform/connections).

Synthetic only: example.com hosts, test servers on loopback, keys and passwords made at runtime.
"""

from __future__ import annotations

import dataclasses
import logging
import re
import secrets
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.llm.fake import FakeFactory
from autodo.adapters.mail.imap import ImapSource
from autodo.adapters.state import save_settings
from autodo.core.llm.connections import check_service
from autodo.core.llm.gateway import Answered, Waiting
from autodo.core.llm.prices import parse_price_list, priced
from autodo.instance import Instance
from autodo.llm import ActionRefused, challenge
from autodo.mail import ActionRefused as MailRefused
from autodo.ports.llm import ModelAnswer, ModelInfo, ProviderError, Service
from autodo.ports.mail import MailSource
from autodo.ports.store import Attribution
from tests.fixtures.imap_server import ImapTestServer, running
from tests.fixtures.instance import claim
from tests.fixtures.llm import SUMMARY, make_rig, stored_service, summary
from tests.fixtures.llm_servers import (
    ApiServer,
    Received,
    Reply,
    api_server,
    models_reply,
    openai_reply,
)
from tests.fixtures.mail import PASS, USER, Tls, tls
from tests.fixtures.ports import closed_port
from tests.fixtures.scopes import line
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
    "/api/office/installation",
    "/api/office/installation/changes",
)


def _site(tmp_path: Path, factory: FakeFactory | None, **options: Any) -> Site:
    claimed = claim(tmp_path / "state", llm_factory=factory, **options)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    site = make_site(instance, claimed.clock, claimed.recovery_key)
    if options:
        site.logged_in()
    return site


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


def events(site: Site) -> list[str]:
    with site.instance.store.session() as session:
        return [line(e) for e in session.list_events(0, 500)]


def shown(app: TestClient, name: str) -> dict[str, Any]:
    (found,) = [
        c for c in app.get("/api/office/connections").json()["services"] if c["name"] == name
    ]
    return found


def check(app: TestClient, service: Service) -> str:
    answer = app.post(
        f"/api/office/connections/ai/ai:{service.id}/check", headers={"Origin": ORIGIN}
    )
    assert answer.status_code == 200, answer.text
    return answer.json()["state"]


def shown_mailbox(app: TestClient, name: str) -> dict[str, Any]:
    listed = app.get("/api/office/connections").json()["mailboxes"]
    (found,) = [c for c in listed if c["name"] == name]
    return found


def check_mailbox(app: TestClient, connection: int) -> str:
    answer = app.post(
        f"/api/office/connections/mail:{connection}/check", headers={"Origin": ORIGIN}
    )
    assert answer.status_code == 200, answer.text
    return answer.json()["state"]


def listing(fakes: FakeFactory, name: str, *models: str) -> None:
    fakes.lists[name] = [ModelInfo(m, m, embedding="embed" in m) for m in models]


def online(site: Site, fakes: FakeFactory, name: str = "online", *models: str) -> Service:
    listing(fakes, name, *(models or ("small-1",)))
    return site.instance.llm.add_service(
        "alex", name, "openai_compatible", "https://llm.example.com/v1", KEY
    )


def laptop(site: Site, fakes: FakeFactory, name: str = "laptop-ollama", *models: str) -> Service:
    listing(fakes, name, *(models or ("small-local",)))
    return site.instance.llm.add_service(
        "alex", name, "openai_compatible", "http://host.containers.internal:11434/v1"
    )


def summarise(site: Site) -> Any:
    llm = site.instance.llm
    if llm.registry.get(SUMMARY.name) is None:
        llm.registry.register(SUMMARY)
    return llm.gateway.call(SUMMARY.name, {"subject": "s", "body": "b"}, "user:alex")


# ── adding a service (CON-001, CON-002.c, CON-018.b) ────────────────────────────
@pytest.mark.spec("CON-001.a")
def test_adding_a_cloud_service(llm_site: Site, fakes: FakeFactory) -> None:
    made = online(llm_site, fakes)
    assert (made.host, made.tied_instance_id, made.local) == ("llm.example.com", None, False)
    assert [m.id for m in made.models] == ["small-1"]
    (added,) = [e for e in events(llm_site) if e.startswith("ai.added")]
    assert "name=online" in added and "here=no" in added and KEY not in added


@pytest.mark.spec("CON-001.b")
def test_adding_a_local_service_on_the_host(llm_site: Site, fakes: FakeFactory) -> None:
    made = laptop(llm_site, fakes)
    assert made.tied_instance_id == llm_site.instance.instance_id and made.api_key is None
    assert shown(llm_site.logged_in(), "laptop-ollama")["how"] == "this_computer"


@pytest.mark.spec("CON-001.c")
@pytest.mark.parametrize(
    ("url", "problem"),
    [
        ("http://llm.example.com/v1", "must use https"),
        ("https://llm.example.com/v1", "already exists"),
    ],
)
def test_invalid_services_are_refused(
    llm_site: Site, fakes: FakeFactory, url: str, problem: str
) -> None:
    online(llm_site, fakes)
    listing(fakes, "other", "m")
    name = "online" if problem == "already exists" else "other"
    with pytest.raises(ActionRefused, match=problem):
        llm_site.instance.llm.add_service("alex", name, "openai_compatible", url, KEY)
    assert len(llm_site.instance.llm.services()) == 1


@pytest.mark.spec("CON-001.c")
@pytest.mark.parametrize("price", ["-1", "cheap"])
def test_invalid_prices_are_refused(llm_site: Site, fakes: FakeFactory, price: str) -> None:
    made = online(llm_site, fakes)
    with pytest.raises(ActionRefused, match="price must be a number"):
        llm_site.instance.llm.set_price("alex", made.id, "small-1", price, "1.00")
    assert llm_site.instance.llm.service(made.id).models == made.models


@pytest.mark.spec("CON-002.c")
def test_declared_hosts_are_listed(llm_site: Site, fakes: FakeFactory) -> None:
    online(llm_site, fakes)
    laptop(llm_site, fakes)
    hosts = {c.name: c.host for c in llm_site.instance.llm.services()}
    assert hosts == {"online": "llm.example.com", "laptop-ollama": "host.containers.internal"}


@pytest.mark.spec("CON-018.b")
def test_a_key_that_works(llm_site: Site, fakes: FakeFactory) -> None:
    listing(fakes, "Anthropic", "model-a")
    app = llm_site.logged_in()
    body = {"service": "anthropic", "api_key": "sk-ant-test-0123"}
    added = app.post("/api/office/connections/ai", json=body, headers={"Origin": ORIGIN})
    assert added.status_code == 200, added.text
    (made,) = llm_site.instance.llm.services()
    assert (made.kind, made.api_key, [m.id for m in made.models]) == (
        "anthropic", "sk-ant-test-0123", ["model-a"],
    )  # fmt: skip
    sheet = app.get(f"/api/office/connections/ai/{added.json()['id']}").json()
    assert [m["id"] for m in sheet["work"]] == ["model-a"]


@pytest.mark.spec("CON-013.d", "CON-001.d")
def test_an_ollama_container_next_to_autodo(llm_site: Site, fakes: FakeFactory) -> None:
    listing(fakes, "Ollama", "embeddinggemma:latest")
    probe = llm_site.host_probe
    probe.names["ollama"] = ["172.19.0.3"]
    probe.open.add(("172.19.0.3", 11434))
    app = llm_site.logged_in()
    body = {"service": "ollama"}
    added = app.post("/api/office/connections/ai", json=body, headers={"Origin": ORIGIN})
    assert added.status_code == 200, added.text
    (made,) = llm_site.instance.llm.services()
    assert made.base_url == "http://ollama:11434/v1"
    assert made.local and made.tied_instance_id == llm_site.instance.instance_id
    assert shown(app, "Ollama")["how"] == "this_computer"


@pytest.mark.spec("CON-021.d")
def test_a_refused_list(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.lists["Anthropic"] = ProviderError("the service refused the key (HTTP 401)", status=401)
    app = llm_site.logged_in()
    body = {"service": "anthropic", "api_key": "sk-ant-wrong"}
    refused = app.post("/api/office/connections/ai", json=body, headers={"Origin": ORIGIN})
    assert refused.status_code == 422
    assert refused.json()["error"]["fields"] == {"key": "refused"}
    assert llm_site.instance.llm.services() == []


# ── bindings (CON-004.a) ─────────────────────────────────────────────────────────
@pytest.mark.spec("CON-004.a")
def test_tied_service_on_another_instance(llm_site: Site, fakes: FakeFactory) -> None:
    fields = check_service("sam-ollama", "openai_compatible", "http://192.168.1.30:11434/v1")
    by = Attribution("user:sam", "instance-elsewhere", llm_site.clock())
    with llm_site.instance.store.session() as session:
        foreign = session.add_service(fields, None, "instance-elsewhere", by)
        session.set_models(foreign, [ModelInfo("m", "m")], by.at)
        session.set_setting("ai.model", f"{foreign}/m", by)
    other = fakes.model("sam-ollama", summary())
    app = llm_site.logged_in()
    row = shown(app, "sam-ollama")
    assert (row["state"], row["action"]) == ("needs_you", "choose_model")
    refused = app.post(f"/api/office/connections/ai/ai:{foreign}/check", headers={"Origin": ORIGIN})
    assert refused.json()["state"] == "needs_you"
    outcome = summarise(llm_site)
    assert isinstance(outcome, Waiting) and outcome.reason == "no model reachable"
    assert other.received == []
    removed = app.delete(f"/api/office/connections/ai/ai:{foreign}", headers={"Origin": ORIGIN})
    assert removed.status_code == 200
    assert llm_site.instance.llm.services() == []


# ── keys (CON-003.a/b) ───────────────────────────────────────────────────────────
def _echo(request: Received) -> Reply:
    return Reply(401, {"error": {"message": "bad credentials", "headers": request.headers}})


@pytest.mark.spec("CON-003.a")
def test_the_key_is_never_shown_again(sdk_site: Site, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    app = sdk_site.logged_in()
    llm = sdk_site.instance.llm
    with api_server() as server:
        server.gets["/v1/models"] = models_reply("small-local")
        server.reply = lambda request: server.received.append(request) or _echo(request)  # type: ignore[method-assign]
        made = llm.add_service("alex", "laptop", "openai_compatible", f"{server.url}/v1", KEY)
        llm.choose_model("alex", made.id, "small-local")
        assert check(app, made) == "needs_you"
    posted = [r for r in server.received if r.method == "POST"]
    assert posted[0].headers["authorization"] == f"Bearer {KEY}"
    answers = [app.get(path).text for path in BACK_OFFICE]
    answers.append(app.get(f"/api/office/connections/ai/ai:{made.id}").text)
    for answer in answers:
        assert KEY not in answer
    assert KEY not in " ".join(events(sdk_site))
    assert KEY not in caplog.text
    stored = llm.service(made.id)
    assert "HTTP 401" in stored.last_test_message and KEY not in stored.last_test_message


@pytest.mark.spec("CON-003.b")
def test_an_empty_key_field_keeps_the_key(sdk_site: Site) -> None:
    llm = sdk_site.instance.llm
    with api_server(openai_reply('{"ok": true, "confidence": 1}')) as server:
        server.gets["/v1/models"] = models_reply("small-local")
        made = llm.add_service("alex", "laptop", "openai_compatible", f"{server.url}/v1", KEY)
        llm.choose_model("alex", made.id, "small-local")
        llm.update_service("alex", made.id, "laptop-renamed", made.base_url, "")
        ok, _message = llm.check_service("alex", made.id)
    assert ok
    assert server.received[-1].headers["authorization"] == f"Bearer {KEY}"
    assert llm.service(made.id).name == "laptop-renamed"


# ── checking a service (CON-005) ─────────────────────────────────────────────────
@pytest.mark.spec("CON-005.a")
def test_a_reachable_model(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("small-local", {"ok": True, "confidence": 1}, latency_ms=42)
    app = llm_site.logged_in()
    made = laptop(llm_site, fakes)
    llm_site.instance.llm.choose_model("alex", made.id, "small-local")
    assert check(app, made) == "fine"
    stored = llm_site.instance.llm.service(made.id)
    assert stored.last_test_ok and "answered in 42 ms" in stored.last_test_message
    assert stored.last_test_at == llm_site.clock()
    assert shown(app, "laptop-ollama")["state"] == "fine"


@pytest.mark.spec("CON-005.b")
def test_an_unreachable_model(sdk_site: Site) -> None:
    app = sdk_site.logged_in()
    with closed_port() as port:
        made = stored_service(sdk_site.instance, "laptop", f"http://127.0.0.1:{port}/v1", KEY)
        assert check(app, made) == "needs_you"
    stored = sdk_site.instance.llm.service(made.id)
    assert "could not reach" in stored.last_test_message and KEY not in stored.last_test_message
    assert shown(app, "laptop")["state"] == "needs_you"


@pytest.mark.spec("CON-005.c")
def test_a_wrong_address_that_answers(sdk_site: Site) -> None:
    app = sdk_site.logged_in()
    with api_server(Reply(200, {"error": "Unexpected endpoint or method."})) as server:
        server.gets["/v1/models"] = models_reply("m")
        made = stored_service(sdk_site.instance, "laptop", server.url)
        sdk_site.instance.llm.choose_model("alex", made.id, "m")
        assert check(app, made) == "needs_you"
    message = sdk_site.instance.llm.service(made.id).last_test_message
    assert "/v1" in message and "Unexpected" not in message


@pytest.mark.spec("CON-005.d")
def test_an_answer_that_is_not_usable(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("small-local", ModelAnswer('{"ok": tr', 20, 1024, 30, b"", truncated=True))
    made = laptop(llm_site, fakes)
    llm_site.instance.llm.choose_model("alex", made.id, "small-local")
    assert check(llm_site.logged_in(), made) == "needs_you"
    stored = llm_site.instance.llm.service(made.id)
    assert "cut off at the output limit" in stored.last_test_message


# ── embedding models (CON-015) ───────────────────────────────────────────────────
@pytest.mark.spec("CON-015.a")
def test_adding_a_local_embedding_model(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("embed-local").embedder = lambda _text: [0.01] * 768
    llm = llm_site.instance.llm
    fakes.lists["laptop"] = [ModelInfo("embed-local", "embed-local")]
    made = llm.add_service(
        "alex", "laptop", "openai_compatible", "http://host.containers.internal:11434/v1"
    )
    app = llm_site.logged_in()
    body = {"model": "embed-local"}
    marked = app.put(
        f"/api/office/connections/ai/ai:{made.id}/embedding", json=body, headers={"Origin": ORIGIN}
    )
    assert marked.status_code == 200, marked.text
    llm.choose_embedding("alex", made.id, "embed-local")
    ok, message = llm.check_service("alex", made.id)
    assert ok and "vector length 768" in message
    stored = llm.service(made.id).model("embed-local")
    assert stored is not None and stored.embedding
    assert llm.service(made.id).tied_instance_id == llm_site.instance.instance_id
    assert any(e.startswith("ai.embedding") for e in events(llm_site))


@pytest.mark.spec("CON-015.b")
def test_anthropic_cannot_embed(llm_site: Site, fakes: FakeFactory) -> None:
    listing(fakes, "Anthropic", "model-a")
    llm = llm_site.instance.llm
    made = llm.add_service("alex", "Anthropic", "anthropic", "https://api.anthropic.com", KEY)
    with pytest.raises(ActionRefused):
        llm.mark_embedding("alex", made.id, "model-a")
    assert llm.service(made.id).models == made.models


@pytest.mark.spec("CON-015.c")
def test_an_embedding_model_is_not_offered_in_chat(tmp_path: Path) -> None:
    rig = make_rig(tmp_path / "state")
    try:
        chat = rig.model("local-chat", summary())
        embed = rig.model("laptop-embed")
        rig.add("local-chat", "local")
        rig.add("laptop-embed", "local", embedding=True)
        outcome = rig.call("test.summary", {"subject": "s", "body": "b"})
        assert isinstance(outcome, Answered) and outcome.model == "local-chat"
        assert len(chat.received) == 1 and embed.received == []
    finally:
        rig.instance.close()


# ── model lists (CON-021) ────────────────────────────────────────────────────────
@pytest.mark.spec("CON-021.a")
def test_the_list_comes_from_the_service(sdk_site: Site) -> None:
    llm = sdk_site.instance.llm
    with api_server() as server:
        server.gets["/v1/models"] = Reply(
            body={"data": [{"id": "model-a", "display_name": "Model A"}, {"id": "model-b"}]}
        )
        made = llm.add_service("alex", "Claude", "anthropic", server.url, KEY)
    assert [r.headers.get("x-api-key") for r in server.received] == [KEY]
    app = sdk_site.logged_in()
    sheet = app.get("/api/office/connections/ai/models").json()["services"]
    assert [m["id"] for s in sheet for m in s["work"]] == ["model-a", "model-b"]
    assert made.model("model-a") is not None


@pytest.mark.spec("CON-021.b")
def test_lm_studio_tells_chat_and_embedding_models_apart(sdk_site: Site) -> None:
    llm = sdk_site.instance.llm
    with api_server() as server:
        server.gets["/api/v1/models"] = Reply(
            body={
                "models": [
                    {"key": "chat-7b", "type": "llm", "display_name": "Chat 7B"},
                    {"key": "embed-small", "type": "embedding"},
                ]
            }
        )
        made = llm.add_service("alex", "LM Studio", "openai_compatible", f"{server.url}/v1")
    sheet = sdk_site.logged_in().get(f"/api/office/connections/ai/ai:{made.id}").json()
    assert [m["id"] for m in sheet["work"]] == ["chat-7b"]
    assert [m["id"] for m in sheet["search"]] == ["embed-small"]
    assert sheet["here"] is True


@pytest.mark.spec("CON-021.c")
def test_a_chosen_model_that_went_away(llm_site: Site, fakes: FakeFactory) -> None:
    made = online(llm_site, fakes, "online", "model-a", "model-b")
    llm_site.instance.llm.choose_model("alex", made.id, "model-b")
    listing(fakes, "online", "model-a")
    app = llm_site.logged_in()
    assert check(app, made) == "needs_you"
    row = shown(app, "online")
    assert (row["state"], row["action"]) == ("needs_you", "choose_model")
    outcome = summarise(llm_site)
    assert isinstance(outcome, Waiting) and outcome.reason == "no model reachable"


# ── signing in with OpenRouter (CON-017, CON-019.b) ──────────────────────────────
def _openrouter(server: ApiServer, key: str) -> None:
    server.replies = [Reply(body={"key": key, "user_id": "user-test"})]
    server.gets["/api/v1/models"] = Reply(
        body={
            "data": [
                {
                    "id": "vendor/model-x",
                    "name": "Model X",
                    "pricing": {"prompt": "0.0000002", "completion": "0.0000008"},
                    "architecture": {"output_modalities": ["text"]},
                }
            ]
        }
    )


def _started(app: TestClient) -> dict[str, str]:
    answer = app.post("/api/office/connections/ai/openrouter", headers={"Origin": ORIGIN})
    assert answer.status_code == 200, answer.text
    query = parse_qs(urlsplit(answer.json()["url"]).query)
    callback = urlsplit(query["callback_url"][0])
    return {
        "challenge": query["code_challenge"][0],
        "method": query["code_challenge_method"][0],
        "state": parse_qs(callback.query)["state"][0],
        "path": callback.path,
    }


def _verifier_matches(server: ApiServer, challenge_: str, code: str) -> bool:
    (sent,) = [r.json for r in server.received if r.method == "POST"]
    return sent["code"] == code and challenge(sent["code_verifier"]) == challenge_


@pytest.mark.spec("CON-017.a", "CON-019.b")
def test_signing_in(tmp_path: Path) -> None:
    key = "sk-or-test-" + secrets.token_hex(6)
    with api_server() as server:
        _openrouter(server, key)
        site = _site(tmp_path, None, openrouter_url=f"{server.url}/api/v1")
        try:
            app = site.logged_in()
            started = _started(app)
            assert started["method"] == "S256"
            back = app.get(
                f"{started['path']}?state={started['state']}&code=code-1", follow_redirects=False
            )
            assert back.status_code == 303 and "signed_in=ai:" in back.headers["location"]
            assert _verifier_matches(server, started["challenge"], "code-1")
            (made,) = site.instance.llm.services()
            assert (made.kind, made.api_key) == ("openrouter", key)
            (model,) = made.models
            assert (model.price_in_micro, model.price_out_micro) == (200_000, 800_000)
            assert model.price_source.value == "service"
        finally:
            site.instance.close()


@pytest.mark.spec("CON-017.b")
def test_pasting_the_code(tmp_path: Path) -> None:
    with api_server() as server:
        _openrouter(server, "sk-or-test-" + secrets.token_hex(6))
        site = _site(tmp_path, None, openrouter_url=f"{server.url}/api/v1")
        try:
            app = site.logged_in()
            started = _started(app)
            pasted = app.post(
                "/api/office/connections/ai/openrouter/code",
                json={"code": "code-2"},
                headers={"Origin": ORIGIN},
            )
            assert pasted.status_code == 200, pasted.text
            assert _verifier_matches(server, started["challenge"], "code-2")
            assert [s.kind for s in site.instance.llm.services()] == ["openrouter"]
        finally:
            site.instance.close()


@pytest.mark.spec("CON-017.c")
def test_a_callback_autodo_did_not_ask_for(tmp_path: Path) -> None:
    with api_server() as server:
        _openrouter(server, "sk-or-test-" + secrets.token_hex(6))
        site = _site(tmp_path, None, openrouter_url=f"{server.url}/api/v1")
        try:
            app = site.logged_in()
            started = _started(app)
            back = app.get(f"{started['path']}?state=forged&code=code-3", follow_redirects=False)
            assert back.status_code == 303 and "sign_in=again" in back.headers["location"]
            assert [r for r in server.received if r.method == "POST"] == []
            assert site.instance.llm.services() == []
        finally:
            site.instance.close()


@pytest.mark.spec("CON-017.d")
def test_the_signed_in_key_stays_hidden(
    llm_site: Site, fakes: FakeFactory, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    key = "sk-or-test-0123456789"
    app = llm_site.logged_in()
    llm = llm_site.instance.llm
    llm.start_sign_in("alex", "http://localhost/cb")
    (pending,) = llm._sign_ins.values()  # pyright: ignore[reportPrivateUsage]
    fakes.keys[("code-4", pending.verifier)] = key
    listing(fakes, "OpenRouter", "vendor/model-x")
    made = llm.finish_sign_in("alex", "code-4")
    answers = [app.get(path).text for path in BACK_OFFICE]
    answers.append(app.get(f"/api/office/connections/ai/ai:{made.id}").text)
    for answer in answers:
        assert key not in answer
    assert key not in " ".join(events(llm_site)) and key not in caplog.text


# ── prices (CON-019) ─────────────────────────────────────────────────────────────
@pytest.mark.spec("CON-019.a")
def test_the_shipped_price_list() -> None:
    table = parse_price_list(
        '[anthropic."model-a"]\ninput = "1.00"\noutput = "5.00"\nchecked = "2026-12-01"\n'
    )
    (model,) = priced("anthropic", False, [ModelInfo("model-a", "Model A")], prices=table)
    assert (model.price_in_micro, model.price_out_micro) == (1_000_000, 5_000_000)
    assert (model.price_source.value, model.price_checked) == ("list", "2026-12-01")


@pytest.mark.spec("CON-019.c")
def test_a_typed_price_wins(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("small-1", summary(), tokens_in=1_000_000, tokens_out=1_000_000)
    made = online(llm_site, fakes)
    llm = llm_site.instance.llm
    llm.choose_model("alex", made.id, "small-1")
    llm.set_price("alex", made.id, "small-1", "1.10", "5.50")
    summarise(llm_site)
    (entry,) = llm.egress(None, None, 0, 10)[0]
    assert entry.cost_micro == 6_600_000
    assert any(e.startswith("ai.price ") and "model=small-1" in e for e in events(llm_site))
    llm.refresh_models("alex", made.id)
    assert llm.service(made.id).model("small-1").price_source.value == "typed"  # type: ignore[union-attr]


@pytest.mark.spec("CON-019.d")
def test_on_this_computer_is_free(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("small-local", summary())
    made = laptop(llm_site, fakes)
    (model,) = made.models
    assert (model.price_in_micro, model.price_out_micro, model.price_source.value) == (0, 0, "free")
    summarise(llm_site)
    (attempt,) = [a for a in llm_site.instance.llm.egress(None, None, 0, 10)[0]] or [None]
    assert attempt is None
    with llm_site.instance.store.session() as session:
        assert session.cost_since(datetime(2000, 1, 1, tzinfo=UTC)) == 0


# ── editing and removing (CON-020) ───────────────────────────────────────────────
@pytest.mark.spec("CON-020.a")
def test_changing_the_key(sdk_site: Site) -> None:
    llm = sdk_site.instance.llm
    new_key = KEY[::-1]
    answer = openai_reply('{"ok": true, "summary": "s", "confidence": 1}')
    with api_server(answer) as server:
        server.gets["/v1/models"] = models_reply("small-local")
        made = llm.add_service("alex", "laptop", "openai_compatible", f"{server.url}/v1", KEY)
        llm.choose_model("alex", made.id, "small-local")
        with sdk_site.instance.store.session() as session:
            session.record_test(made.id, sdk_site.clock(), False, "the service refused this key")
        app = sdk_site.logged_in()
        assert (
            shown(app, "laptop")["action"] == "change_key"
            or shown(app, "laptop")["state"] == "needs_you"
        )
        changed = app.put(
            f"/api/office/connections/ai/ai:{made.id}/key",
            json={"api_key": new_key},
            headers={"Origin": ORIGIN},
        )
        assert changed.status_code == 200, changed.text
        summarise(sdk_site)
    assert server.received[-1].headers["authorization"] == f"Bearer {new_key}"
    assert shown(app, "laptop")["state"] == "fine"
    audit = " ".join(events(sdk_site))
    assert "key=new" in audit and KEY not in audit and new_key not in audit


@pytest.mark.spec("CON-020.b")
def test_removing_keeps_the_history(llm_site: Site, fakes: FakeFactory) -> None:
    llm = llm_site.instance.llm
    fakes.model("small-1", summary())
    made = online(llm_site, fakes)
    llm.choose_model("alex", made.id, "small-1")
    summarise(llm_site)
    app = llm_site.logged_in()
    assert app.delete(
        f"/api/office/connections/ai/ai:{made.id}", headers={"Origin": ORIGIN}
    ).is_success
    assert "ai.removed name=online" in events(llm_site)
    assert llm.settings().model is None
    outcome = summarise(llm_site)
    assert isinstance(outcome, Waiting) and outcome.reason == "no model chosen"
    (gone,) = llm.all_services()
    assert gone.name == "online" and gone.removed_at is not None
    entries, _total = llm.egress(None, made.id, 0, 10)
    assert [e.service_name for e in entries] == ["online"]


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
    box = shown_mailbox(mail_site.app, "home-mail")
    assert box["area"] == mail_site.site.instance.scopes.default_area().id
    (c,) = mail_site.site.instance.mail.connections()
    assert c.tied_instance_id == mail_site.site.instance.instance_id
    (event,) = [e for e in events(mail_site.site) if e.startswith("mailbox.added name=home-mail")]
    assert PASS not in event


@pytest.mark.spec("CON-008.d")
def test_sent_is_swept_by_default(mail_site: MailSite) -> None:
    mail_site.server.add_folder("Sent", "\\Sent")
    assert mail_site.add().status_code == 200
    (c,) = mail_site.site.instance.mail.connections()
    assert c.sweep_sent
    mail_site.site.instance.run_job("mail-sweep")
    examined = {
        c.args.split()[0].strip('"') for c in mail_site.server.commands if c.name == "EXAMINE"
    }
    assert examined == {"INBOX", "Sent"}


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
    assert check_mailbox(mail_site.app, cid) == "fine"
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
    assert shown_mailbox(mail_site.app, "home-mail")["state"] == "needs_you"


@pytest.mark.spec("CON-010.d")
def test_a_host_name_that_is_not_found(mail_site: MailSite) -> None:
    mail_site.add(host="bridge.invalid")
    cid = mail_site.connection_id()
    result = mail_site.site.instance.mail.test_connection("alex", cid)
    assert result.state == "not reachable"
    assert "no host named bridge.invalid was found" in result.message
    assert "gaierror" not in result.message


@pytest.mark.spec("CON-010.c")
def test_a_wrong_password(mail_site: MailSite) -> None:
    mail_site.server.refuse_login = True
    mail_site.add()
    cid = mail_site.connection_id()
    assert mail_site.site.instance.mail.test_connection("alex", cid).state == "login failed"
    box = shown_mailbox(mail_site.app, "home-mail")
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
    return {p["id"]: p for p in found["mailboxes"]}


@pytest.mark.spec("CON-011.a")
def test_the_proton_bridge_preset(mail_site: MailSite) -> None:
    mail_site.site.host_probe.open.add(("127.0.0.1", 1143))
    bridge = presets(mail_site.app)["proton-bridge"]
    assert (bridge["host"], bridge["port"], bridge["security"]) == ("127.0.0.1", 1143, "starttls")


def test_each_preset_is_offered_once(mail_site: MailSite) -> None:
    found = mail_site.app.get("/api/office/connections/presets").json()
    for kind in ("mailboxes",):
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


@pytest.mark.spec("CON-022.a")
@pytest.mark.parametrize(
    ("preset", "webmail"), [("proton-bridge", "proton"), ("gmail", "gmail"), ("other", "")]
)
def test_presets_fill_in_the_web_mail(mail_site: MailSite, preset: str, webmail: str) -> None:
    assert mail_site.add("preset-mail", preset=preset).status_code == 200
    (c,) = mail_site.site.instance.mail.connections()
    assert c.webmail == webmail


@pytest.mark.spec("CON-022.b")
def test_changing_a_mailbox_keeps_its_web_mail(mail_site: MailSite) -> None:
    assert mail_site.add("bridge-mail", preset="proton-bridge", webmail="gmail").status_code == 422
    assert mail_site.add("bridge-mail", preset="proton-bridge").status_code == 200
    cid = mail_site.connection_id("bridge-mail")
    changed = mail_site.app.put(
        f"/api/office/connections/mail:{cid}",
        json={"name": "bridge-mail", "host": "127.0.0.1", "port": mail_site.server.port,
              "username": "home@example.com", "password": ""},
        headers={"Origin": ORIGIN},
    )  # fmt: skip
    assert changed.status_code == 200, changed.text
    record_ = mail_site.site.instance.mail.connection(cid)
    assert (record_.user, record_.webmail) == ("home@example.com", "proton")
    details = mail_site.app.get(f"/api/office/connections/mail:{cid}").json()
    assert "webmail" not in details


@pytest.mark.spec("CON-013.a")
def test_the_address_the_app_is_reached_from(mail_site: MailSite) -> None:
    site = mail_site.site
    save_settings(site.instance.paths, site.instance.settings.with_web(True, ()))
    site.instance.reload()
    site.host_probe.open.add(("169.254.73.254", 1143))
    app = site.logged_in(address="169.254.73.254")
    assert presets(app)["proton-bridge"]["host"] == "169.254.73.254"


@pytest.mark.spec("CON-013.c")
def test_a_bridge_container_next_to_autodo(mail_site: MailSite) -> None:
    probe = mail_site.site.host_probe
    probe.names["bridge"] = ["172.19.0.2"]
    probe.open.add(("172.19.0.2", 143))
    bridge = presets(mail_site.app)["proton-bridge"]
    assert (bridge["host"], bridge["port"], bridge["security"]) == ("bridge", 143, "starttls")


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
        assert any(e.code.startswith("mailbox.tidy") for e in session.list_events(0, 100))


@pytest.mark.spec("CON-012.c")
def test_the_check_reports_what_the_server_can_do(bare: Triaged) -> None:
    bare.server.add_folder("Archive", "\\Archive")
    bare.server.permanent_flags = ("\\Seen", "\\Deleted")
    added = bare.add()
    result = bare.instance.mail.test_connection("alex", added.id)
    assert "moves supported" in result.message and "completed folder: Archive" in result.message
    assert "this server can't keep labels as keywords" in result.message


# ── a mailbox's details sheet (CFG-034) ──────────────────────────────────────────
@pytest.fixture
def self_signed(tmp_path: Path) -> Iterator[MailSite]:
    """A server whose certificate no CA the instance trusts has signed, like Proton Bridge."""
    cert = tls()
    site = _site(tmp_path, FakeFactory())
    _use(site, ImapSource())
    try:
        with running(ImapTestServer(context=cert.context)) as server:
            yield MailSite(site, site.logged_in(), server, cert)
    finally:
        site.instance.close()


def details(m: MailSite, cid: int) -> dict[str, Any]:
    found = m.app.get(f"/api/office/connections/mail:{cid}")
    assert found.status_code == 200, found.text
    return found.json()


@pytest.mark.spec("CFG-034.a")
def test_a_certificate_to_trust(self_signed: MailSite) -> None:
    m = self_signed
    assert m.add("home@example.com", preset="proton-bridge").json()["state"] == "needs_you"
    box = shown_mailbox(m.app, "home@example.com")
    assert (box["state"], box["action"]) == ("needs_you", "check_certificate")
    cid = m.connection_id("home@example.com")
    shown = details(m, cid)["certificate"]
    assert shown["state"] == "not_trusted"
    assert re.fullmatch(r"[0-9a-f]{64}", shown["fingerprint"])
    wrong = m.app.post(
        f"/api/office/connections/mail:{cid}/certificate",
        json={"fingerprint": "0" * 64},
        headers={"Origin": ORIGIN},
    )
    assert wrong.status_code == 409
    trusted = m.app.post(
        f"/api/office/connections/mail:{cid}/certificate",
        json={"fingerprint": shown["fingerprint"]},
        headers={"Origin": ORIGIN},
    )
    assert trusted.status_code == 200, trusted.text
    assert trusted.json()["state"] == "fine"
    assert shown_mailbox(m.app, "home@example.com")["state"] == "fine"
    assert details(m, cid)["certificate"] == {
        "state": "trusted",
        "fingerprint": shown["fingerprint"],
    }
    with m.site.instance.store.session() as session:
        (event,) = [e for e in session.list_events(0, 500) if e.code == "mailbox.certificate"]
    assert event.actor == "user:alex" and event.facts["fingerprint"] == shown["fingerprint"]


@pytest.mark.spec("CFG-034.b")
def test_tidying_a_mailbox(mail_site: MailSite) -> None:
    m = mail_site
    m.add()
    cid = m.connection_id()
    assert details(m, cid)["tidy"]["on"] is False
    turn_on = {"on": True, "label_mode": "keywords", "completed_folder": "\\Archive"}
    refused = m.app.put(
        f"/api/office/connections/mail:{cid}/tidy", json=turn_on, headers={"Origin": ORIGIN}
    )
    assert refused.status_code == 422
    assert "not found" in refused.text and "\\\\Archive" in refused.text
    assert details(m, cid)["tidy"]["on"] is False
    m.server.add_folder("Done")
    done = turn_on | {"completed_folder": "Done", "label_mode": "off"}
    ok = m.app.put(
        f"/api/office/connections/mail:{cid}/tidy", json=done, headers={"Origin": ORIGIN}
    )
    assert ok.status_code == 200, ok.text
    tidy = details(m, cid)["tidy"]
    assert (tidy["on"], tidy["completed_folder"]) == (True, "Done")
    assert any(e.startswith("mailbox.tidy_on") for e in events(m.site))


@pytest.mark.spec("CFG-034.c")
def test_bringing_in_older_mail(mail_site: MailSite) -> None:
    m = mail_site
    now = datetime.now(UTC)
    for i in range(12):
        m.server.deliver(numbered(12)[i], internal_date=now - timedelta(days=1 + 2 * i))
    for i in range(8):
        m.server.deliver(numbered(20)[12 + i], internal_date=now - timedelta(days=60 + i))
    m.add()
    cid = m.connection_id()
    m.site.instance.run_job("mail-sweep")
    assert details(m, cid)["older"]["bringing_in"] is None
    counted = m.app.post(
        f"/api/office/connections/mail:{cid}/older/count", json={"days": 30},
        headers={"Origin": ORIGIN},
    )  # fmt: skip
    assert counted.status_code == 200, counted.text
    assert (counted.json()["days"], counted.json()["count"]) == (30, 12)
    assert counted.json()["size"] > 0
    _rows, total = m.site.instance.mail.mails(None, None, 0)
    assert total == 0
    confirmed = m.app.post(
        f"/api/office/connections/mail:{cid}/older", json={"days": 30}, headers={"Origin": ORIGIN}
    )
    assert confirmed.status_code == 200, confirmed.text
    assert details(m, cid)["older"]["bringing_in"] == 30
    assert any(e.startswith("mail.backfill") for e in events(m.site))
