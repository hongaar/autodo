"""Connections, workloads, egress log and scoreboard pages.

CON-001, CON-002.c, CON-003, CON-004.a, CON-005.a/b/c/d, CON-006.b, LLM-001.a, LLM-002.a/c,
LLM-006.b, LLM-007.c, LLM-009.b (page), MSC-003.b (page), MSC-004.a, RED-003.b.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.llm.fake import FakeFactory
from autodo.core.llm.router import Answered
from autodo.instance import Instance
from autodo.ports.llm import Attempt, ModelAnswer, ModelClass
from tests.fixtures.html import attr, one, select, text
from tests.fixtures.instance import claim
from tests.fixtures.llm import EXTRACT, SUMMARY, summary
from tests.fixtures.llm_servers import Received, Reply, api_server
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]

KEY = "-".join(("sk", "test", "0123456789abcdef"))  # built at runtime so secret scanners stay quiet


def _make(tmp_path: Path, factory: FakeFactory | None) -> Site:
    claimed = claim(tmp_path / "state", llm_factory=factory)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    site = _site(instance, claimed.clock, claimed.recovery_key)
    return site


@pytest.fixture
def fakes() -> FakeFactory:
    return FakeFactory()


@pytest.fixture
def llm_site(tmp_path: Path, fakes: FakeFactory) -> Iterator[Site]:
    site = _make(tmp_path, fakes)
    yield site
    site.instance.close()


@pytest.fixture
def sdk_site(tmp_path: Path) -> Iterator[Site]:
    site = _make(tmp_path, None)
    yield site
    site.instance.close()


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def add(client: TestClient, **fields: str) -> Any:
    data = {"kind": "openai_compatible", "api_key": "", "price_in": "", "price_out": ""} | fields
    return post(client, "/connections", **data)


def cloud(name: str = "cloud-small", **extra: str) -> dict[str, str]:
    return {
        "name": name,
        "base_url": "https://llm.example.com/v1",
        "model": "small-1",
        "model_class": "cloud_small",
    } | extra


def local(
    name: str = "laptop-ollama", url: str = "http://host.containers.internal:11434/v1"
) -> dict[str, str]:
    return {"name": name, "base_url": url, "model": "small-local", "model_class": "local"}


def row(html: str, attr: str, value: str) -> str:
    """The first element with ``attr="value"``, as HTML."""
    found = select(html, f"[{attr}='{value}']")
    assert found, f"no row {attr}={value}"
    return str(found[0])


def answered_by(site: Site, workload: str, data: dict[str, str]) -> str:
    """The connection that answered one call."""
    outcome = site.instance.llm.gateway.call(workload, data, "user:alex")
    assert isinstance(outcome, Answered), outcome
    return outcome.connection


def section(html: str, workload: str) -> str:
    return str(one(html, f"[data-workload='{workload}']"))


def events(site: Site) -> list[str]:
    with site.instance.store.session() as session:
        return [e.summary for e in session.list_events(0, 500)]


# ── CON-001 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("CON-001.a")
def test_adding_a_cloud_model(llm_site: Site) -> None:
    client = llm_site.logged_in()
    response = add(client, **cloud(api_key=KEY, price_in="0.15", price_out="0.60"))
    assert response.status_code == 200, response.text
    html = client.get("/connections").text
    r = row(html, "data-connection", "cloud-small")
    assert "Fast and cheap" in r and "llm.example.com" in r and "portable" in r
    shown = text(r)
    assert "Class cloud_small" in shown
    assert "Price in per million tokens 0.15" in shown
    assert "Price out per million tokens 0.60" in shown
    (added,) = [e for e in events(llm_site) if "added the model connection" in e]
    assert "cloud-small" in added and KEY not in added


@pytest.mark.spec("CON-001.b")
def test_adding_a_local_model_on_the_host(llm_site: Site) -> None:
    client = llm_site.logged_in()
    assert add(client, **local()).status_code == 200
    r = row(client.get("/connections").text, "data-connection", "laptop-ollama")
    assert "tied to this instance" in r
    (c,) = llm_site.instance.llm.connections()
    assert c.tied_instance_id == llm_site.instance.instance_id
    assert c.api_key is None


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
    client = llm_site.logged_in()
    if fields["name"] == "first":
        assert add(client, **cloud("first")).status_code == 200
    before = len(llm_site.instance.llm.connections())
    response = add(client, **fields)
    assert response.status_code == 400
    assert problem in response.text
    assert len(llm_site.instance.llm.connections()) == before


# ── CON-002.c, CON-004.a ────────────────────────────────────────────────────
@pytest.mark.spec("CON-002.c")
def test_declared_hosts_are_listed(llm_site: Site) -> None:
    client = llm_site.logged_in()
    add(client, **cloud())
    add(client, **local())
    html = client.get("/connections").text
    hosts = {attr(h, "data-host"): text(h) for h in select(html, "[data-host]")}
    assert hosts["llm.example.com"] == "llm.example.com: cloud-small"
    assert hosts["host.containers.internal"] == "host.containers.internal: laptop-ollama"


@pytest.mark.spec("CON-004.a")
def test_tied_connection_on_another_instance(llm_site: Site, fakes: FakeFactory) -> None:
    from autodo.core.llm.connections import check_connection
    from autodo.ports.store import Attribution

    client = llm_site.logged_in()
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
    html = client.get("/connections").text
    r = row(html, "data-connection", "sam-ollama")
    assert "not reachable here" in r
    assert "/test" not in r and "Edit" not in r and "/remove" in r
    assert client.get(f"/connections/{foreign}").status_code == 404
    assert post(client, f"/connections/{foreign}/test").status_code == 404
    outcome = llm_site.instance.llm.gateway.call(
        "redact.entities", {"texts": ["Synthetic."]}, "user:alex"
    )
    assert outcome.__class__.__name__ == "Waiting"
    assert other.received == []
    assert post(client, f"/connections/{foreign}/remove", confirm="yes").status_code == 200
    assert llm_site.instance.llm.connections() == []


# ── CON-003 ─────────────────────────────────────────────────────────────────
def _echo(request: Received) -> Reply:
    return Reply(401, {"error": {"message": "bad credentials", "headers": request.headers}})


@pytest.mark.spec("CON-003.a")
def test_the_key_is_never_shown_again(sdk_site: Site, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    client = sdk_site.logged_in()
    with api_server() as server:
        server.reply = lambda request: server.received.append(request) or _echo(request)  # type: ignore[method-assign]
        add(client, **local(url=f"{server.url}/v1"), api_key=KEY)
        (c,) = sdk_site.instance.llm.connections()
        tested = post(client, f"/connections/{c.id}/test")
    assert server.received[0].headers["authorization"] == f"Bearer {KEY}"
    assert "not reachable" in tested.text
    pages = [
        tested.text,
        client.get(f"/connections/{c.id}").text,
        client.get("/connections").text,
        client.get("/audit").text,
        client.get("/egress").text,
    ]
    for page in pages:
        assert KEY not in page
    assert "A key is set" in pages[1]
    assert KEY not in caplog.text
    assert "HTTP 401" in row(pages[2], "data-connection", "laptop-ollama")


@pytest.mark.spec("CON-003.b")
def test_an_empty_key_field_keeps_the_key(sdk_site: Site) -> None:
    client = sdk_site.logged_in()
    with api_server(Reply(200, {})) as server:
        add(client, **local(url=f"{server.url}/v1"), api_key=KEY)
        (c,) = sdk_site.instance.llm.connections()
        data = local(url=f"{server.url}/v1") | {
            "kind": "openai_compatible",
            "api_key": "",
            "price_in": "0.20",
            "price_out": "",
        }
        assert post(client, f"/connections/{c.id}", **data).status_code == 303
        post(client, f"/connections/{c.id}/test")
    assert server.received[-1].headers["authorization"] == f"Bearer {KEY}"
    (c,) = sdk_site.instance.llm.connections()
    assert c.price_in_micro == 200_000


# ── CON-005 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("CON-005.a")
def test_a_reachable_model(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("laptop-ollama", {"ok": True, "confidence": 1}, latency_ms=42)
    client = llm_site.logged_in()
    add(client, **local())
    (c,) = llm_site.instance.llm.connections()
    html = post(client, f"/connections/{c.id}/test").text
    r = row(html, "data-connection", "laptop-ollama")
    assert "Reachable" in r and "answered in 42 ms, tested 2026-12-01 09:00 UTC" in r


@pytest.mark.spec("CON-005.b")
def test_an_unreachable_model(sdk_site: Site) -> None:
    import socket

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    client = sdk_site.logged_in()
    add(client, **local(url=f"http://127.0.0.1:{port}/v1"), api_key=KEY)
    (c,) = sdk_site.instance.llm.connections()
    html = post(client, f"/connections/{c.id}/test").text
    r = row(html, "data-connection", "laptop-ollama")
    assert "Not reachable" in r and "could not connect" in r
    assert KEY not in html


@pytest.mark.spec("CON-005.c")
def test_a_wrong_address_that_answers(sdk_site: Site) -> None:
    client = sdk_site.logged_in()
    with api_server(Reply(200, {"error": "Unexpected endpoint or method."})) as server:
        add(client, **local(url=server.url))
        (c,) = sdk_site.instance.llm.connections()
        html = post(client, f"/connections/{c.id}/test").text
    r = row(html, "data-connection", "laptop-ollama")
    assert "Not reachable" in r and "/v1" in r
    assert "Unexpected" not in r


@pytest.mark.spec("CON-005.d")
def test_an_answer_that_is_not_usable(llm_site: Site, fakes: FakeFactory) -> None:
    cut = ModelAnswer('{"ok": tr', 20, 1024, 30, b"", truncated=True)
    fakes.model("laptop-ollama", cut)
    client = llm_site.logged_in()
    add(client, **local())
    (c,) = llm_site.instance.llm.connections()
    html = post(client, f"/connections/{c.id}/test").text
    r = row(html, "data-connection", "laptop-ollama")
    assert "Answer not usable" in r and "cut off at the output limit" in r


# ── CON-006.b ───────────────────────────────────────────────────────────────
@pytest.mark.spec("CON-006.b")
def test_removing_keeps_the_history(llm_site: Site, fakes: FakeFactory) -> None:
    llm_site.instance.llm  # noqa: B018 - created on unlock below
    client = llm_site.logged_in()
    llm = llm_site.instance.llm
    llm.registry.register(SUMMARY)
    cloud_model = fakes.model("cloud-small", summary())
    add(client, **cloud())
    llm.set_policy("alex", "*", "local_first", "", "0.8", "send", "", "0", "off")
    llm.set_policy("alex", "test.summary", "cloud_only")
    llm.gateway.call("test.summary", {"subject": "s", "body": "b"}, "user:alex")
    (c,) = llm.connections()
    asked = post(client, f"/connections/{c.id}/remove")
    assert asked.status_code == 200 and "Remove cloud-small?" in asked.text
    assert llm.connections()
    assert post(client, f"/connections/{c.id}/remove", confirm="yes").status_code == 200
    assert "removed the model connection cloud-small" in " ".join(events(llm_site))
    outcome = llm.gateway.call("test.summary", {"subject": "s", "body": "b"}, "user:alex")
    assert outcome.__class__.__name__ == "Waiting"
    assert len(cloud_model.received) == 1
    egress = client.get("/egress").text
    assert "cloud-small" in row(egress, "data-connection", "cloud-small")
    assert "removed" in row(egress, "data-connection", "cloud-small")
    scores = client.get("/scores").text
    assert "removed" in row(scores, "data-connection", "cloud-small")


@pytest.mark.spec("CON-007.a", "CON-007.b")
def test_a_model_that_is_off_is_not_used(llm_site: Site, fakes: FakeFactory) -> None:
    client = llm_site.logged_in()
    llm = llm_site.instance.llm
    llm.registry.register(SUMMARY)
    llm.set_policy("alex", "*", "local_first", "", "0.8", "send", "", "0", "off")
    on_laptop = fakes.model("local-test", summary("local"))
    fakes.model("cloud-small", summary("cloud"))
    add(client, **local("local-test"))
    add(client, **cloud("cloud-small"))
    found = {c.name: c for c in llm.connections()}
    data = {"subject": "s", "body": "b"}
    assert post(client, f"/connections/{found['local-test'].id}/enabled").status_code == 200
    assert answered_by(llm_site, "test.summary", data) == "cloud-small"
    assert on_laptop.received == []
    page = client.get("/connections").text
    assert attr(one(page, "[data-connection='local-test']"), "data-enabled") == "false"
    assert "Off" in row(page, "data-connection", "local-test")
    assert "alex switched the model connection local-test off" in events(llm_site)
    post(client, f"/connections/{found['local-test'].id}/enabled", enabled="on")
    assert answered_by(llm_site, "test.summary", data) == "local-test"
    (back,) = [c for c in llm.connections() if c.name == "local-test"]
    assert (back.enabled, back.model) == (True, found["local-test"].model)


# ── workloads page ──────────────────────────────────────────────────────────
@pytest.mark.spec("LLM-001.a")
def test_declared_workloads_are_listed(llm_site: Site) -> None:
    client = llm_site.logged_in()
    s = section(client.get("/workloads").text, "redact.entities")
    assert "Finds names, postal addresses" in s
    assert "identifiers" in s and "2000 tokens" in s and "0.90" in s
    assert "local_only" in s


def defaults(**changed: str) -> dict[str, str]:
    """A full defaults form (LLM-016) with these fields changed."""
    return {
        "mode": "local_first",
        "cloud_start": "",
        "threshold": "0.8",
        "without_local_redaction": "send",
        "budget": "",
        "judge_rate": "0",
        "profile": "off",
        "thinking": "off",
    } | changed


@pytest.mark.spec("LLM-002.a")
def test_locked_workloads_keep_their_declaration(llm_site: Site) -> None:
    client = llm_site.logged_in()
    assert post(client, "/workloads/defaults", **defaults(mode="cloud_only")).status_code == 200
    s = section(client.get("/workloads").text, "redact.entities")
    assert "policy-form" not in s and "Only on this computer" in s
    llm = llm_site.instance.llm
    policy = llm.gateway.policy(llm.registry.workloads["redact.entities"])
    assert policy.classes == (ModelClass.LOCAL,)


@pytest.mark.spec("LLM-002.c", "LLM-016.d")
@pytest.mark.parametrize(
    ("path", "form", "field", "problem"),
    [
        ("/workloads/test.summary", {"mode": "everywhere"}, "mode-test.summary", ""),
        ("/workloads/defaults", defaults(threshold="1.5"), "threshold-defaults", "0 to 1"),
        ("/workloads/defaults", defaults(budget="-1"), "budget-defaults", "0 or more"),
        ("/workloads/defaults", defaults(mode=""), "mode-defaults", ""),
        ("/workloads/defaults", defaults(without_local_redaction="later"), "wlr-defaults", ""),
    ],
)
def test_invalid_policies_are_refused(
    llm_site: Site, path: str, form: dict[str, str], field: str, problem: str
) -> None:
    client = llm_site.logged_in()
    llm_site.instance.llm.registry.register(SUMMARY)
    response = post(client, path, **form)
    assert response.status_code == 400
    assert problem in response.text
    assert select(response.text, f"[id='{field}-error']")
    with llm_site.instance.store.session() as session:
        assert session.get_policy("test.summary") is None
        assert session.get_policy("*") is None


@pytest.mark.spec("LLM-002.b")
def test_a_policy_change_is_audited(llm_site: Site) -> None:
    client = llm_site.logged_in()
    llm_site.instance.llm.registry.register(SUMMARY)
    assert (
        post(client, "/workloads/defaults", **defaults(cloud_start="cloud_large")).status_code
        == 200
    )
    response = post(client, "/workloads/test.summary", mode="cloud_only")
    assert response.status_code == 200
    policy = llm_site.instance.llm.gateway.policy(SUMMARY)
    assert policy.classes == (ModelClass.CLOUD_LARGE,)
    assert "alex changed where test.summary may run from use defaults to cloud_only" in events(
        llm_site
    )


@pytest.mark.spec("LLM-016.a", "LLM-016.b")
def test_the_defaults_apply_to_every_task(llm_site: Site, fakes: FakeFactory) -> None:
    client = llm_site.logged_in()
    llm = llm_site.instance.llm
    llm.registry.register(SUMMARY)
    llm.registry.register(EXTRACT)
    on_laptop = fakes.model("local-test", {"who": "local", "confidence": 0.9})
    fakes.model("cloud-small", summary("cloud"))
    add(client, **local("local-test"))
    add(client, **cloud("cloud-small"))
    assert post(client, "/workloads/test.extract", mode="local_only").status_code == 200
    saved = post(client, "/workloads/defaults", **defaults(mode="cloud_only"))
    assert saved.status_code == 200 and "Saved the defaults." in saved.text
    assert answered_by(llm_site, "test.summary", {"subject": "s", "body": "b"}) == "cloud-small"
    assert answered_by(llm_site, "test.extract", {"text": "t"}) == "local-test"
    html = client.get("/workloads").text
    assert one(section(html, "test.summary"), "[name=use_defaults]").has_attr("checked")
    assert not one(section(html, "test.extract"), "[name=use_defaults]").has_attr("checked")
    assert (
        post(client, "/workloads/test.extract", mode="local_only", use_defaults="1").status_code
        == 200
    )
    assert llm.gateway.policy(EXTRACT).mode.value == "cloud_only"
    assert "alex changed where test.extract may run from local_only to use defaults" in events(
        llm_site
    )
    assert len(on_laptop.received) == 1


@pytest.mark.spec("LLM-017.e")
def test_thinking_in_the_defaults(llm_site: Site, fakes: FakeFactory) -> None:
    client = llm_site.logged_in()
    llm = llm_site.instance.llm
    llm.registry.register(SUMMARY)
    on_laptop = fakes.model("local-test", summary("local"))
    add(client, **local("local-test"))
    html = client.get("/workloads").text
    assert one(html, "#thinking-defaults [value=off]").has_attr("checked")
    assert post(client, "/workloads/defaults", **defaults(thinking="on")).status_code == 200
    html = client.get("/workloads").text
    assert one(html, "#thinking-defaults [value=on]").has_attr("checked")
    assert answered_by(llm_site, "test.summary", {"subject": "s", "body": "b"}) == "local-test"
    (sent,) = on_laptop.received
    assert sent.thinking and sent.max_output_tokens == 4096
    assert any("thinking off" in e and "thinking on" in e for e in events(llm_site))


@pytest.mark.spec("RED-003.b")
def test_the_entity_workloads_policy_is_fixed(llm_site: Site) -> None:
    client = llm_site.logged_in()
    s = section(client.get("/workloads").text, "redact.entities")
    assert "policy-form" not in s and "can't be changed" in s
    response = post(
        client,
        "/workloads/redact.entities",
        mode="cloud_only",
        cloud_start="cloud_large",
        threshold="0.5",
        judge_rate="0",
    )
    assert response.status_code == 400
    assert "fixed" in response.text
    with llm_site.instance.store.session() as session:
        assert session.get_policy("redact.entities") is None


@pytest.mark.spec("LLM-006.b")
def test_waiting_is_visible(llm_site: Site) -> None:
    client = llm_site.logged_in()
    llm = llm_site.instance.llm
    llm.registry.register(EXTRACT)
    llm_site.instance.llm.set_policy(
        "alex", "test.extract", "local_first", "", "0.8", "wait", "", "0"
    )
    llm.add_connection(
        "alex",
        "cloud-small",
        "openai_compatible",
        "https://llm.example.com/v1",
        "m",
        "cloud_small",
        "",
        "",
        "",
    )
    for _ in range(3):
        llm.gateway.call("test.extract", {"text": "Jan Jansen"}, "user:alex")
    s = section(client.get("/workloads").text, "test.extract")
    assert "3 times in the last 7 days, last because no local redaction" in s
    llm_site.clock.advance(days=8)
    client = llm_site.logged_in()
    assert "never in the last 7 days" in section(client.get("/workloads").text, "test.extract")


@pytest.mark.spec("LLM-007.c", "MSC-003.b")
def test_the_setting_is_visible(llm_site: Site) -> None:
    client = llm_site.logged_in()
    llm = llm_site.instance.llm
    llm.registry.register(EXTRACT)
    llm.registry.register(SUMMARY)
    llm.set_policy("alex", "test.summary", "local_only")
    html = client.get("/workloads").text
    shown_if = one(section(html, "*"), "[data-show-if=profile]")
    assert one(str(shown_if), "[name=without_local_redaction][value=wait]").has_attr("checked")
    assert "judge-rate" in section(html, "*")
    for name in ("test.extract", "test.summary"):
        task = section(html, name)
        assert 'name="without_local_redaction"' not in task and "judge-rate" not in task
    assert llm.gateway.policy(SUMMARY).judge_rate_pm == 0
    post(client, "/workloads/defaults", **defaults(profile="off", without_local_redaction="wait"))
    hidden = one(section(client.get("/workloads").text, "*"), "[data-show-if=profile]")
    assert hidden.has_attr("hidden")


# ── egress page, scoreboard ─────────────────────────────────────────────────
@pytest.mark.spec("LLM-009.a", "LLM-009.b")
def test_the_egress_page(llm_site: Site, fakes: FakeFactory) -> None:
    client = llm_site.logged_in()
    llm = llm_site.instance.llm
    llm.registry.register(SUMMARY)
    fakes.model("cloud-small", summary(), tokens_in=1234, tokens_out=567)
    add(client, **cloud(price_in="0.15", price_out="0.60"))
    llm.set_policy("alex", "*", "local_first", "", "0.8", "send", "", "0", "off")
    llm.set_policy("alex", "test.summary", "cloud_only")
    llm.gateway.call("test.summary", {"subject": "synthetic-marker-7f3a", "body": "b"}, "user:alex")
    html = client.get("/egress").text
    r = row(html, "data-connection", "cloud-small")
    for shown in (
        "llm.example.com",
        "small-1",
        "test.summary",
        "subject, body",
        "1234 in, 567 out",
        "0.000526",
        ">ok<",
    ):
        assert shown in r
    assert re.search(r"\b[0-9a-f]{64}\b", text(r))
    assert "synthetic-marker-7f3a" not in html
    filtered = client.get("/egress", params={"workload": "judge"}).text
    assert not select(filtered, "main [data-connection]")


@pytest.mark.spec("MSC-004.a")
def test_the_scoreboard_shows_the_measurements(llm_site: Site) -> None:
    client = llm_site.logged_in()
    llm = llm_site.instance.llm
    made = llm.add_connection(
        "alex", "local-a", "openai_compatible", "http://127.0.0.1:1/v1", "m", "local", "", "", ""
    )
    from autodo.ports.llm import Judgement

    now = llm_site.clock()
    rows = [
        Attempt(
            call_id=f"c{i}",
            number=1,
            workload="test.summary",
            billed_workload="test.summary",
            connection_id=made.id,
            connection_name="local-a",
            host="127.0.0.1",
            model="m",
            model_class=ModelClass.LOCAL,
            outcome="escalated" if i < 2 else "accepted",
            schema_valid=i != 9,
            confidence_pm=900,
            latency_ms=100 + i,
            tokens_in=1,
            tokens_out=1,
            cost_micro=0,
            escalated=i < 2,
            egress=False,
            fields=("subject",),
            body_sha256="0" * 64,
            entities_redacted=None,
            actor="user:alex",
            instance_id="i",
            at=now - timedelta(days=1),
        )
        for i in range(10)
    ]
    with llm_site.instance.store.session() as session:
        session.add_attempts(rows)
        session.add_judgement(Judgement("c3", made.id, "test.summary", 800, None, now))
        session.add_judgement(Judgement("c4", made.id, "test.summary", 1000, None, now))
    r = row(client.get("/scores").text, "data-workload", "test.summary")
    measures = {attr(m, "data-measure"): text(m) for m in select(r, "[data-measure]")}
    assert measures == {
        "calls": "10",
        "schema-valid": "90%",
        "escalation": "20%",
        "judge": "0.90 (2)",
        "agreement": "\u2013",  # an en dash: no score yet
    }


def test_run_evals_button(llm_site: Site, fakes: FakeFactory) -> None:
    client = llm_site.logged_in()
    fakes.model("local-a", {"entities": [], "confidence": 1})
    add(client, **local("local-a"))
    (c,) = llm_site.instance.llm.connections()
    html = post(client, f"/scores/{c.id}/evals").text
    assert "Started the evals for local-a" in html
    page = client.get("/scores").text
    rows = re.findall(r'data-workload="([^"]+)" data-connection="local-a"', page)
    assert "redact.entities" in rows
    assert "succeeded" in page


def test_pages_need_a_login(llm_site: Site) -> None:
    client = llm_site.client()
    for path in ("/connections", "/workloads", "/egress", "/scores"):
        assert client.get(path).status_code == 303
    assert json.dumps("x")


@pytest.mark.spec("CON-013.b")
def test_model_presets_for_this_computer(llm_site: Site) -> None:
    llm_site.host_probe.names["host.docker.internal"] = ["192.168.65.254"]
    llm_site.host_probe.open.add(("192.168.65.254", 11434))
    client = llm_site.logged_in()
    fields = {"name": "laptop-ollama", "model": "small-local", "preset": "ollama", "base_url": ""}
    assert add(client, **fields).status_code == 200
    (c,) = llm_site.instance.llm.connections()
    assert c.base_url == "http://host.docker.internal:11434/v1"
    assert c.tied_instance_id == llm_site.instance.instance_id


@pytest.mark.spec("LNG-004.b")
def test_the_scoreboard_shows_accuracy_per_language(llm_site: Site) -> None:
    from autodo.ports.llm import EvalResult

    client = llm_site.logged_in()
    made = llm_site.instance.llm.add_connection(
        "alex", "local-a", "openai_compatible", "http://127.0.0.1:1/v1", "m", "local", "", "", ""
    )
    result = EvalResult(
        made.id, "test.summary", 6, 667, 1000, 5, llm_site.clock(), (("en", 1000), ("nl", 333))
    )
    with llm_site.instance.store.session() as session:
        session.add_eval_result(result, None)
    r = row(client.get("/scores").text, "data-workload", "test.summary")
    shown = {attr(m, "data-eval-language"): text(m) for m in select(r, "[data-eval-language]")}
    assert shown == {"en": "English 1.00", "nl": "Nederlands 0.33"}
