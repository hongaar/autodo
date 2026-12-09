"""The scopes, scope, interview, context and memory pages.

SCP-013.a (page), SCP-002.a/c (page), SCP-011.d (page), SCP-014.b, SCP-015.c, SCP-007.a,
SCP-008.a/b, MEM-003.a (page), MEM-013.a/d, RED-008.a (workloads page).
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
    match = re.fullmatch(r"/areas/(\d+)\?new=1", response.headers["location"])
    assert match
    return int(match.group(1))


@pytest.mark.spec("SCP-013.a")
def test_creating_areas_page(site: Site) -> None:
    client = site.logged_in()
    created_id(post(client, "/areas", name="Example BV"))
    created_id(post(client, "/areas", name="Garden"))
    page = client.get("/areas").text
    listed = [attr(e, "data-scope") for e in select(page, "main [data-scope]")]
    assert listed == ["Example BV", "Garden", "Household"]
    assert "data-depth" not in page and 'name="parent_id"' not in page
    audit = client.get("/audit").text
    assert "alex created the area Example BV" in audit
    assert "alex created the area Garden" in audit


@pytest.mark.spec("SCP-002.a")
def test_a_scope_in_use_is_not_removed_page(site: Site) -> None:
    client = site.logged_in()
    bv = created_id(post(client, "/areas", name="Example BV"))
    for fact in ("Bin day is Tuesday", "Four people live here", "The boiler was serviced"):
        post(client, f"/areas/{bv}/memory/facts", text=fact)
    asked = post(client, f"/areas/{bv}/remove")
    assert asked.status_code == 200 and "Remove the area Example BV?" in asked.text
    response = post(client, f"/areas/{bv}/remove", confirm="yes")
    assert response.status_code == 400
    assert "Example BV has 3 items" in response.text


@pytest.mark.spec("SCP-002.c", "SCP-011.d")
def test_the_default_area_stays_page(site: Site) -> None:
    client = site.logged_in()
    household = scopes(site).default_area().id
    bv = created_id(post(client, "/areas", name="Example BV"))
    page = client.get(f"/areas/{household}/settings").text
    assert select(page, "[data-default-area]") and not select(page, "[data-make-default]")
    response = post(client, f"/areas/{household}/remove", confirm="yes")
    assert response.status_code == 400
    assert "make another area the default first" in response.text
    assert post(client, f"/areas/{bv}/default").status_code == 303
    assert scopes(site).default_area().id == bv
    assert select(client.get(f"/areas/{household}/settings").text, "[data-make-default]")


@pytest.mark.spec("SCP-014.b")
def test_no_modules_installed(site: Site) -> None:
    site.instance.options = dataclasses.replace(site.instance.options, builtin_modules=False)
    client = site.logged_in()
    household = scopes(site).default_area().id
    assert "No features are installed yet." in client.get(f"/areas/{household}/settings").text


@pytest.mark.spec("SCP-015.c")
def test_preview_with_what_was_left_out(site: Site) -> None:
    client = site.logged_in()
    s = scopes(site)
    household = s.default_area().id
    s.set_charter("alex", household, "Family of four")
    pinned = s.add_fact("alex", household, "The house number is 4")
    s.set_pinned("alex", pinned, True)
    weak = [s.add_fact("alex", household, t) for t in ("Bin day is Tuesday", "Plot 12 is ours")]
    for t in ("The boiler was serviced in May", "The rent is due in March"):
        s.add_fact("alex", household, t)
    at = site.instance.attribution("user:alex")
    with site.instance.store.session() as session:
        for item_id in weak:
            session.update_fact(item_id, at, confidence_pm=500)
    full = s.context(household, 10_000).text
    kept = full.replace("- Bin day is Tuesday\n", "").replace("- Plot 12 is ours\n", "")
    registry = site.instance.llm.registry
    from autodo.core.scopes.context import tokens

    registry.workloads["scope.assign"] = dataclasses.replace(
        registry.workloads["scope.assign"], context_tokens=tokens(kept)
    )
    page = client.get(f"/areas/{household}/context?workload=scope.assign").text
    assert sorted(texts(one(page, "[data-testid=left-out]"), "[data-item]")) == [
        "Bin day is Tuesday",
        "Plot 12 is ours",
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
    bv = created_id(post(client, "/areas", name="Example BV"))
    assert "Answer four questions" in client.get(f"/areas/{bv}?new=1").text
    answers = {
        "purpose": "Our company",
        "form": "Dutch BV",
        "people": "Alex Example is director",
        "counterparties": "Example Accountants",
    }
    page = post(client, f"/areas/{bv}/interview", **answers)
    assert page.status_code == 200
    assert ">Dutch BV owned by Alex Example.</textarea>" in page.text
    assert 'name="onboarding" value="1"' in page.text
    assert scopes(site).charter_versions(bv) == []
    sent = fakes.models["local-a"].received[0]
    assert sent.workload == "scope.draft_charter"
    assert "Alex Example is director" in sent.input_json
    post(client, f"/areas/{bv}/charter", text="Dutch BV owned by Alex Example.", onboarding="1")
    assert scopes(site).charter(bv) == "Dutch BV owned by Alex Example."
    assert "from the onboarding interview" in client.get("/audit").text


@pytest.mark.spec("SCP-008.b")
def test_a_waiting_draft_keeps_the_answers(site: Site) -> None:
    client = site.logged_in()
    bv = created_id(post(client, "/areas", name="Example BV"))
    page = post(client, f"/areas/{bv}/interview", purpose="Our company", form="Dutch BV")
    assert "The draft is waiting: no model reachable" in page.text
    assert ">Our company</textarea>" in page.text and ">Dutch BV</textarea>" in page.text
    assert scopes(site).charter_versions(bv) == []


def _memory_with_proposal(site: Site, fakes: FakeFactory) -> tuple[int, int, int]:
    s = scopes(site)
    household = s.default_area().id
    garden = s.add_scope("alex", "Garden").id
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


@pytest.mark.spec("MEM-013.a")
def test_provenance_is_shown(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    household, _, _ = _memory_with_proposal(site, fakes)
    page = client.get(f"/areas/{household}/memory").text
    fact = select(page, "[data-kind=fact]")[0]
    rule = select(page, "[data-kind=rule]")[0]
    assert select(fact, "[data-source=user]")
    assert select(rule, "[data-source='memory.update']")
    assert re.fullmatch(r"#proposal-\d+", attr(one(rule, "[data-testid=proposal-link]"), "href"))


@pytest.mark.spec("MEM-003.a")
def test_episodes_are_read_only_on_the_page(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    household, _, _ = _memory_with_proposal(site, fakes)
    page = client.get(f"/areas/{household}/memory").text
    section = one(page, "[data-testid=episodes]")
    outcomes = [attr(e, "data-outcome") for e in select(section, "[data-outcome]")]
    assert outcomes == ["approved", "corrected"]
    assert not select(section, "form")


@pytest.mark.spec("MEM-013.d")
def test_an_all_areas_view_names_its_areas(site: Site, fakes: FakeFactory) -> None:
    client = site.logged_in()
    household, garden, _ = _memory_with_proposal(site, fakes)
    scopes(site).add_fact("alex", garden, "Plot 12 is ours")
    page = client.get(f"/areas/{household}/memory?all=1").text
    assert [attr(e, "data-scope") for e in select(page, "main [data-scope]")] == [
        "Garden",
        "Household",
    ]
    rows = [
        (text(one(f, "[data-testid=item-text]")), text(one(f, "[data-testid=item-scope]")))
        for f in select(page, "[data-kind=fact]")
    ]
    assert ("Plot 12 is ours", "Garden") in rows
    assert ("Bin day is Tuesday", "Household") in rows
    alone = client.get(f"/areas/{household}/memory").text
    assert "Plot 12 is ours" not in alone


@pytest.mark.spec("RED-008.a", "RED-008.b")
def test_the_workloads_page_shows_overrides(site: Site) -> None:
    client = site.logged_in()
    household = scopes(site).default_area().id
    post(
        client,
        f"/areas/{household}/redaction",
        workload="scope.assign",
        profile="identifiers",
    )
    page = client.get("/workloads").text
    assert "Household: identifiers" in page
    refused = post(
        client, f"/areas/{household}/redaction", workload="redact.entities", profile="identifiers"
    )
    assert refused.status_code == 400
    assert "the policy of redact.entities is fixed" in refused.text
