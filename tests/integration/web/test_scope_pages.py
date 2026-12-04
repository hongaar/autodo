"""The scopes, scope, interview, context and memory pages.

SCP-001.a, SCP-002.a (page), SCP-004.c, SCP-005.c, SCP-007.a, SCP-008.a/b, MEM-003.a (page),
MEM-006.a/d, RED-006.b (workloads page).
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.llm.fake import FakeFactory
from autodo.instance import Instance
from autodo.ports.scopes import Outcome
from autodo.scopes import ScopeService
from tests.fixtures.html import attr, one, select, text, texts
from tests.fixtures.instance import claim
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]

LOCAL_URL = "http://host.containers.internal:11434/v1"


@pytest.fixture
def fakes() -> FakeFactory:
    return FakeFactory()


@pytest.fixture
def site(tmp_path: Path, fakes: FakeFactory) -> Iterator[Site]:
    claimed = claim(tmp_path / "state", llm_factory=fakes)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    made = _site(instance, claimed.clock, claimed.recovery_key)
    yield made
    instance.close()


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def scopes(site: Site) -> ScopeService:
    return site.instance.scopes


def local_model(site: Site, fakes: FakeFactory, *answers: Any) -> None:
    fakes.model("local-a", *answers)
    site.instance.llm.add_connection(
        "alex", "local-a", "openai_compatible", LOCAL_URL, "m", "local", "", "", ""
    )


def created_id(response: Any) -> int:
    assert response.status_code == 303, response.text
    match = re.fullmatch(r"/scopes/(\d+)\?new=1", response.headers["location"])
    assert match
    return int(match.group(1))


@pytest.mark.spec("SCP-001.a")
def test_creating_a_tree(site: Site) -> None:
    client = site.logged_in()
    household = created_id(post(client, "/scopes", name="Household"))
    created_id(post(client, "/scopes", name="Garden", parent_id=str(household)))
    page = client.get("/scopes").text
    nodes = re.findall(r'data-scope="([^"]+)" data-depth="(\d)"', page)
    assert nodes == [("Household", "0"), ("Garden", "1")]
    audit = client.get("/audit").text
    assert "alex created the scope Household" in audit
    assert "alex created the scope Garden under Household" in audit
    assert audit.count("user:alex") >= 2


@pytest.mark.spec("SCP-002.a")
def test_a_scope_in_use_is_not_removed_page(site: Site) -> None:
    client = site.logged_in()
    household = created_id(post(client, "/scopes", name="Household"))
    created_id(post(client, "/scopes", name="Garden", parent_id=str(household)))
    for fact in ("Bin day is Tuesday", "Four people live here", "The boiler was serviced"):
        post(client, f"/scopes/{household}/memory/facts", text=fact)
    asked = post(client, f"/scopes/{household}/remove")
    assert asked.status_code == 200 and "Remove the area Household?" in asked.text
    response = post(client, f"/scopes/{household}/remove", confirm="yes")
    assert response.status_code == 400
    assert "Household has 1 child scope and 3 items" in response.text


@pytest.mark.spec("SCP-004.c")
def test_no_modules_installed(site: Site) -> None:
    site.instance.options = dataclasses.replace(site.instance.options, builtin_modules=False)
    client = site.logged_in()
    household = created_id(post(client, "/scopes", name="Household"))
    assert "No features are installed yet." in client.get(f"/scopes/{household}/settings").text


@pytest.mark.spec("SCP-005.c")
def test_preview_with_what_was_left_out(site: Site) -> None:
    client = site.logged_in()
    s = scopes(site)
    household = s.add_scope("alex", "Household", None).id
    garden = s.add_scope("alex", "Garden", household).id
    s.set_charter("alex", household, "Family of four")
    s.set_charter("alex", garden, "Allotment garden")
    pinned = s.add_fact("alex", household, "The house number is 4")
    s.set_pinned("alex", pinned, True)
    s.add_fact("alex", household, "Bin day is Tuesday")
    s.add_fact("alex", household, "The boiler was serviced in May")
    s.add_fact("alex", garden, "Plot 12 is ours")
    s.add_fact("alex", garden, "The rent is due in March")
    full = s.context(garden, 10_000).text
    kept = full.replace("- Bin day is Tuesday\n", "").replace(
        "- The boiler was serviced in May\n", ""
    )
    registry = site.instance.llm.registry
    from autodo.core.scopes.context import tokens

    registry.workloads["scope.assign"] = dataclasses.replace(
        registry.workloads["scope.assign"], context_tokens=tokens(kept)
    )
    page = client.get(f"/scopes/{garden}/context?workload=scope.assign").text
    assert texts(one(page, "[data-testid=left-out]"), "[data-item]") == [
        "Bin day is Tuesday",
        "The boiler was serviced in May",
    ]
    assert "Plot 12 is ours" in page and "The house number is 4" in page


@pytest.mark.spec("SCP-007.a")
def test_the_assign_workload_is_declared(site: Site) -> None:
    client = site.logged_in()
    page = client.get("/workloads").text
    section = one(page, "[data-workload='scope.assign']")
    shown = text(section)
    assert "Redaction profile identifiers_and_entities" in shown
    assert "Mode local_first" in shown
    assert one(section, "[name=use_defaults]").has_attr("checked")


@pytest.mark.spec("SCP-008.a")
def test_the_interview_drafts_a_charter(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    local_model(site, fakes, {"charter": "Dutch BV owned by Alex Example.", "confidence": 0.9})
    bv = created_id(post(client, "/scopes", name="Example BV"))
    assert "Answer four questions" in client.get(f"/scopes/{bv}?new=1").text
    answers = {
        "purpose": "Our company",
        "form": "Dutch BV",
        "people": "Alex Example is director",
        "counterparties": "Example Accountants",
    }
    page = post(client, f"/scopes/{bv}/interview", **answers)
    assert page.status_code == 200
    assert ">Dutch BV owned by Alex Example.</textarea>" in page.text
    assert 'name="onboarding" value="1"' in page.text
    assert scopes(site).charter_versions(bv) == []
    sent = fakes.models["local-a"].received[0]
    assert sent.workload == "scope.draft_charter"
    assert "Alex Example is director" in sent.input_json
    post(client, f"/scopes/{bv}/charter", text="Dutch BV owned by Alex Example.", onboarding="1")
    assert scopes(site).charter(bv) == "Dutch BV owned by Alex Example."
    assert "from the onboarding interview" in client.get("/audit").text


@pytest.mark.spec("SCP-008.b")
def test_a_waiting_draft_keeps_the_answers(site: Site) -> None:
    client = site.logged_in()
    bv = created_id(post(client, "/scopes", name="Example BV"))
    page = post(client, f"/scopes/{bv}/interview", purpose="Our company", form="Dutch BV")
    assert "The draft is waiting: no model reachable" in page.text
    assert ">Our company</textarea>" in page.text and ">Dutch BV</textarea>" in page.text
    assert scopes(site).charter_versions(bv) == []


def _memory_with_proposal(site: Site, fakes: FakeFactory) -> tuple[int, int, int]:
    s = scopes(site)
    household = s.add_scope("alex", "Household", None).id
    garden = s.add_scope("alex", "Garden", household).id
    fact = s.add_fact("alex", household, "Bin day is Tuesday")
    with site.instance.store.session() as session:
        first = session.add_episode(
            household,
            None,
            "moved an item",
            "alex put it here",
            Outcome.CORRECTED,
            site.instance.attribution("user:alex"),
        )
    proposal = {
        "op": "add_rule",
        "text": "Newsletters from example.com are noise",
        "reason": "Corrected twice",
        "episode_ids": [first],
    }
    local_model(site, fakes, {"proposals": [proposal], "confidence": 0.9})
    site.instance.run_job("memory-update")
    s.accept("alex", s.memory(household).proposals[0].proposal.id)
    return household, garden, fact


@pytest.mark.spec("MEM-006.a")
def test_provenance_is_shown(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    household, _, _ = _memory_with_proposal(site, fakes)
    page = client.get(f"/scopes/{household}/memory").text
    fact = select(page, "[data-kind=fact]")[0]
    rule = select(page, "[data-kind=rule]")[0]
    assert select(fact, "[data-source=user]")
    assert select(rule, "[data-source='memory.update']")
    assert re.fullmatch(r"#proposal-\d+", attr(one(rule, "[data-testid=proposal-link]"), "href"))


@pytest.mark.spec("MEM-003.a")
def test_episodes_are_read_only_on_the_page(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    household, _, _ = _memory_with_proposal(site, fakes)
    page = client.get(f"/scopes/{household}/memory").text
    section = one(page, "[data-testid=episodes]")
    outcomes = [attr(e, "data-outcome") for e in select(section, "[data-outcome]")]
    assert outcomes == ["approved", "corrected"]
    assert not select(section, "form")


@pytest.mark.spec("MEM-006.d")
def test_a_subtree_view_names_its_scopes(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    household, garden, _ = _memory_with_proposal(site, fakes)
    scopes(site).add_fact("alex", garden, "Plot 12 is ours")
    page = client.get(f"/scopes/{household}/memory?descendants=1").text
    assert [attr(e, "data-scope") for e in select(page, "main [data-scope]")] == [
        "Household",
        "Garden",
    ]
    rows = [
        (text(one(f, "[data-testid=item-text]")), text(one(f, "[data-testid=item-scope]")))
        for f in select(page, "[data-kind=fact]")
    ]
    assert ("Plot 12 is ours", "Garden") in rows
    assert ("Bin day is Tuesday", "Household") in rows
    alone = client.get(f"/scopes/{household}/memory").text
    assert "Plot 12 is ours" not in alone


@pytest.mark.spec("RED-006.b")
def test_the_workloads_page_shows_overrides(site: Site) -> None:
    client = site.logged_in()
    household = created_id(post(client, "/scopes", name="Household"))
    post(
        client,
        f"/scopes/{household}/redaction",
        workload="scope.assign",
        profile="identifiers",
    )
    page = client.get("/workloads").text
    assert "Household: identifiers" in page
    refused = post(
        client, f"/scopes/{household}/redaction", workload="redact.entities", profile="identifiers"
    )
    assert refused.status_code == 400
    assert "the policy of redact.entities is fixed" in refused.text
