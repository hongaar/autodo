"""Workloads, their policies and the defaults, read from the service and set as settings.

LLM-001.a, LLM-002.a/c, LLM-006.b, LLM-007.c, LLM-016.a/b/d, LLM-017.e, RED-003.b, MTR-003.a,
CHT-002.a, SCP-007.a. Synthetic only: fake models on example.com hosts.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.llm.fake import FakeFactory
from autodo.core.llm.router import Answered
from autodo.core.llm.workloads import Mode
from autodo.instance import Instance
from autodo.llm import ActionRefused, WorkloadRow
from autodo.ports.llm import ModelClass
from tests.fixtures.instance import claim
from tests.fixtures.llm import EXTRACT, SUMMARY, summary
from tests.fixtures.site import ORIGIN, Site, make_site

LOCAL_URL = "http://host.containers.internal:11434/v1"


@pytest.fixture
def fakes() -> FakeFactory:
    return FakeFactory()


@pytest.fixture
def site(tmp_path: Path, fakes: FakeFactory) -> Iterator[Site]:
    claimed = claim(tmp_path / "state", llm_factory=fakes)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    made = make_site(instance, claimed.clock, claimed.recovery_key)
    made.logged_in()  # unlocks the instance
    assert instance.assistant  # declares the modules and their workloads
    instance.llm.registry.register(SUMMARY)
    instance.llm.registry.register(EXTRACT)
    yield made
    instance.close()


@pytest.fixture
def app(site: Site) -> TestClient:
    return site.logged_in()


def put(app: TestClient, key: str, value: object) -> Any:
    return app.put(f"/api/settings/{key}", json={"value": value}, headers={"Origin": ORIGIN})


def add(site: Site, name: str, model_class: str) -> None:
    url = LOCAL_URL if model_class == "local" else "https://llm.example.com/v1"
    site.instance.llm.add_connection(
        "alex", name, "openai_compatible", url, "m", model_class, "", "", ""
    )


def row(site: Site, workload: str) -> WorkloadRow:
    (found,) = [r for r in site.instance.llm.workload_rows() if r.workload.name == workload]
    return found


def answered_by(site: Site, workload: str, data: dict[str, str]) -> str:
    outcome = site.instance.llm.gateway.call(workload, data, "user:alex")
    assert isinstance(outcome, Answered), outcome
    return outcome.connection


def events(site: Site) -> list[str]:
    with site.instance.store.session() as session:
        return [e.summary for e in session.list_events(0, 500)]


def stored(site: Site, name: str) -> object:
    with site.instance.store.session() as session:
        return session.get_policy(name)


# ── declared workloads ──────────────────────────────────────────────────────
@pytest.mark.spec("LLM-001.a")
def test_declared_workloads_are_listed(site: Site) -> None:
    found = row(site, "redact.entities")
    assert "Finds names" in found.workload.description
    assert found.workload.profile.value == "identifiers"
    assert found.workload.context_tokens == 2000 and found.workload.min_quality_pm == 900
    assert found.policy.mode is Mode.LOCAL_ONLY


@pytest.mark.spec("MTR-003.a")
def test_the_triage_workload_is_declared(site: Site) -> None:
    found = row(site, "mail.triage")
    assert found.is_default and not found.workload.locked
    assert found.policy.mode is site.instance.llm.all_tasks().mode
    assert found.policy.threshold_pm == 700


@pytest.mark.spec("CHT-002.a")
def test_chat_respond_is_declared(site: Site) -> None:
    found = row(site, "chat.respond")
    assert found.workload.tools and found.is_default
    assert found.policy.mode is site.instance.llm.all_tasks().mode


@pytest.mark.spec("SCP-007.a")
def test_the_assign_workload_is_declared(site: Site) -> None:
    found = row(site, "scope.assign")
    assert found.is_default
    assert found.policy.mode is site.instance.llm.all_tasks().mode


# ── policies ────────────────────────────────────────────────────────────────
@pytest.mark.spec("LLM-002.a")
def test_locked_workloads_keep_their_declaration(site: Site, app: TestClient) -> None:
    assert put(app, "ai.mode", "cloud_only").status_code == 200
    llm = site.instance.llm
    policy = llm.gateway.policy(llm.registry.workloads["redact.entities"])
    assert policy.mode is Mode.LOCAL_ONLY and policy.classes == (ModelClass.LOCAL,)


@pytest.mark.spec("LLM-002.c", "LLM-016.d")
@pytest.mark.parametrize(
    ("key", "value", "code"),
    [
        ("ai.threshold", "1.5", "out_of_range"),
        ("ai.monthly_limit", "-1", "out_of_range"),
        ("ai.mode", None, "empty"),
        ("ai.without_local_masking", "later", "not_an_option"),
    ],
)
def test_invalid_defaults_are_refused(
    site: Site, app: TestClient, key: str, value: object, code: str
) -> None:
    before = stored(site, "*")
    answer = put(app, key, value)
    assert answer.status_code == 422, answer.text
    assert answer.json()["error"]["code"] == code
    assert stored(site, "*") == before


@pytest.mark.spec("LLM-002.c")
def test_an_invalid_mode_for_a_workload_is_refused(site: Site) -> None:
    with pytest.raises(ActionRefused):
        site.instance.llm.set_policy("alex", "test.summary", "everywhere")
    assert stored(site, "test.summary") is None


@pytest.mark.spec("RED-003.b")
def test_the_entity_workloads_policy_is_fixed(site: Site) -> None:
    with pytest.raises(ActionRefused, match="fixed"):
        site.instance.llm.set_policy("alex", "redact.entities", "cloud_only")
    assert stored(site, "redact.entities") is None
    assert row(site, "redact.entities").policy.mode is Mode.LOCAL_ONLY


@pytest.mark.spec("LLM-016.a", "LLM-016.b")
def test_the_defaults_apply_to_every_task(site: Site, app: TestClient, fakes: FakeFactory) -> None:
    llm = site.instance.llm
    on_laptop = fakes.model("local-test", {"who": "local", "confidence": 0.9})
    fakes.model("cloud-small", summary("cloud"), {"who": "cloud", "confidence": 0.9})
    add(site, "local-test", "local")
    add(site, "cloud-small", "cloud_small")
    llm.set_policy("alex", "test.extract", "local_only")
    assert put(app, "ai.hide_names", False).status_code == 200
    assert put(app, "ai.mode", "cloud_only").status_code == 200
    assert answered_by(site, "test.summary", {"subject": "s", "body": "b"}) == "cloud-small"
    assert answered_by(site, "test.extract", {"text": "t"}) == "local-test"
    assert row(site, "test.summary").is_default and not row(site, "test.extract").is_default
    llm.set_policy("alex", "test.extract", "")
    assert llm.gateway.policy(EXTRACT).mode is Mode.CLOUD_ONLY
    assert "alex changed where test.extract may run from local_only to use defaults" in events(site)
    assert answered_by(site, "test.extract", {"text": "t"}) == "cloud-small"
    assert len(on_laptop.received) == 1


@pytest.mark.spec("LLM-017.e")
def test_thinking_in_the_defaults(site: Site, app: TestClient, fakes: FakeFactory) -> None:
    on_laptop = fakes.model("local-test", summary("local"))
    add(site, "local-test", "local")
    before = len(events(site))
    assert put(app, "ai.thinking", True).status_code == 200
    assert len(events(site)) == before + 1
    assert answered_by(site, "test.summary", {"subject": "s", "body": "b"}) == "local-test"
    (sent,) = on_laptop.received
    assert sent.thinking


@pytest.mark.spec("LLM-006.b")
def test_waiting_is_visible(site: Site) -> None:
    llm = site.instance.llm
    llm.set_policy("alex", "*", "local_first", "", "0.8", "wait", "", "0", "on", "off")
    add(site, "cloud-small", "cloud_small")
    for _ in range(3):
        llm.gateway.call("test.extract", {"text": "a synthetic text"}, "user:alex")
    waiting = row(site, "test.extract").waiting
    assert waiting is not None and waiting.count == 3
    assert "local redaction" in waiting.last_reason
    site.clock.advance(days=8)
    assert row(site, "test.extract").waiting is None


@pytest.mark.spec("LLM-007.c")
def test_without_hiding_names_the_waiting_rule_decides_nothing(
    site: Site, app: TestClient, fakes: FakeFactory
) -> None:
    llm = site.instance.llm
    fakes.model("cloud-small", {"who": "cloud", "confidence": 0.9})
    add(site, "cloud-small", "cloud_small")
    assert put(app, "ai.mode", "cloud_only").status_code == 200
    assert put(app, "ai.without_local_masking", "wait").status_code == 200
    waited = llm.gateway.call("test.extract", {"text": "a synthetic text"}, "user:alex")
    assert not isinstance(waited, Answered)
    assert put(app, "ai.hide_names", False).status_code == 200
    assert answered_by(site, "test.extract", {"text": "a synthetic text"}) == "cloud-small"
