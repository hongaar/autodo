"""The rehauled web UI: Getting started, the Assistant page, defaults and safety (ui-rehaul).

Pages and synthetic data come from ``tests/fixtures/ui_pages.py``; browser-only behaviour is in
``tests/e2e/test_ui_browser.py``.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.llm.fake import FakeFactory
from autodo.cloud import CloudService
from autodo.health import HealthService
from autodo.instance import Instance
from tests.fixtures.html import attr, one, select, text, texts
from tests.fixtures.instance import PASSWORD, claim
from tests.fixtures.llm import LOCAL_URL
from tests.fixtures.synthetic.assistant import EXAMPLE
from tests.fixtures.ui_pages import Ids, populate
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]
from tests.integration.web.test_ui import visible


@pytest.fixture
def site(tmp_path: Path) -> Iterator[Site]:
    claimed = claim(tmp_path / "state", llm_factory=FakeFactory(), modules=(EXAMPLE,))
    claimed.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    made = _site(instance, claimed.clock, claimed.recovery_key)
    made.health = HealthService(instance).run
    yield made
    instance.close()


@pytest.fixture
def ids(site: Site) -> Ids:
    site.logged_in()  # unlocks the vault
    return populate(site.instance)


def post(client: TestClient, path: str, **data: str) -> object:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def add_model(site: Site) -> None:
    site.instance.llm.add_connection(
        "alex", "laptop-ollama", "openai_compatible", LOCAL_URL, "m", "local", "", "", ""
    )


def outside_tech(element: object) -> bool:
    parent = getattr(element, "find_parent")("details")  # noqa: B009
    return parent is None or attr(parent, "data-testid") != "tech"


# ── UIX-013.e ───────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-013.e")
def test_records_are_rows(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    for path in (
        "/subjects",
        f"/subjects/{ids.subject}",
        f"/areas/{ids.household}/memory",
        "/actions",
        "/tools",
        "/keys",
    ):
        tables = [t for t in select(client.get(path).text, "table") if outside_tech(t)]
        assert not tables, path


# ── UIX-014 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-014.a")
def test_getting_started_on_a_fresh_instance(site: Site) -> None:
    site.logged_in()
    add_model(site)
    page = site.logged_in().get("/").text
    sections = [
        attr(s, "data-section") for s in select(page, "[data-section]") if s.name == "section"
    ]
    assert sections[0] == "getting-started"
    steps = {attr(s, "data-step"): s for s in select(page, "[data-step]")}
    assert list(steps) == ["model", "area", "cloud", "mailbox"]
    assert attr(steps["model"], "data-done") == "true"
    for key, href in (
        ("area", "/areas#new-scope"),
        ("cloud", "/settings/cloud#cloud"),
        ("mailbox", "/mailboxes#add"),
    ):
        assert attr(steps[key], "data-done") == "false"
        assert attr(one(steps[key], "a"), "href") == href
    attention = one(page, "[data-section=attention]")
    assert select(attention, "[data-kind=cloud]")


@pytest.mark.spec("UIX-014.b")
def test_getting_started_is_gone_once_set_up(site: Site, monkeypatch: pytest.MonkeyPatch) -> None:
    site.logged_in()
    add_model(site)
    site.instance.scopes.add_scope("alex", "Household", None)
    monkeypatch.setattr(CloudService, "connected", lambda _self: True)  # pyright: ignore[reportUnknownLambdaType]
    page = site.logged_in().get("/").text
    assert not select(page, "[data-section=getting-started]")
    assert "Getting started" not in texts(page, "h2")


# ── UIX-015 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-015.a")
def test_the_assistant_page(site: Site, ids: Ids) -> None:
    page = one(site.logged_in().get("/assistant").text, "[data-testid=assistant-page]")
    order = [attr(s, "data-assistant-section") for s in select(page, "[data-assistant-section]")]
    assert order == ["did", "sent", "may", "knows", "ai", "talk"]
    assert texts(page, "h2") == [
        "What it did",
        "Sent to AI services",
        "What it may do",
        "What it knows",
        "Which AI it uses",
        "Conversations",
    ]

    def hrefs(key: str) -> list[str]:
        section = one(page, f"[data-assistant-section={key}]")
        return [attr(a, "href").split("#")[0] for a in select(section, "a")]

    assert hrefs("did") == ["/actions"]
    assert hrefs("sent") == ["/egress"]
    h, b = ids.household, ids.example_bv
    assert set(hrefs("may")) == {
        f"/areas/{h}/settings",
        f"/areas/{b}/settings",
        "/tools",
        "/settings/assistant",
    }
    assert set(hrefs("knows")) == {f"/areas/{h}/memory", f"/areas/{b}/memory", "/keys"}
    assert set(hrefs("ai")) == {"/workloads", "/connections", "/scores"}
    picture = one(page, "[data-testid=how-it-works]")
    assert "How the assistant works" in text(picture)


# ── UIX-016 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-016.a")
def test_an_area_at_its_defaults(site: Site, ids: Ids) -> None:
    site.instance.scopes.set_modules("alex", ids.example_bv, False, ["mail"])
    page = site.logged_in().get(f"/areas/{ids.example_bv}/settings").text
    group = one(page, "[data-group=mail]")
    folded = one(group, "details")
    assert not folded.has_attr("open")
    assert "It asks you first for all 4 actions." in text(one(folded, "summary"))
    shown = visible(str(group))
    for tool in ("mail.mark_read", "mail.label", "mail.move"):
        row = one(group, f"[data-tool='{tool}']")
        assert row.find_parent("details") is folded, tool
    create = one(group, "[data-tool='mail.create_mailbox']")
    assert create.find_parent("details") is None
    assert "Can't be undone, so it always asks first." in shown


@pytest.mark.spec("UIX-016.b")
def test_a_changed_level_is_never_hidden(site: Site, ids: Ids) -> None:
    page = site.logged_in().get(f"/areas/{ids.household}/settings").text
    row = one(page, "[data-tool='example.tag']")
    assert row.find_parent("details") is None
    shown = visible(str(row))
    assert "Ask me first" in shown and "Changed here" in shown
    assert "Use the default again" in shown
    group = one(page, "[data-group=example]")
    assert "1 changed here" in text(one(group, "summary"))


# ── UIX-017 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-017.a")
def test_from_mail_to_the_mail_actions(site: Site, ids: Ids) -> None:
    site.instance.scopes.set_modules("alex", ids.household, False, ["mail"])
    client = site.logged_in()
    page = client.get("/mail").text
    handling = one(page, "[data-testid=mail-handling]")
    assert "Tidying is off for home-mail" in text(one(handling, "[data-tidy=home-mail]"))
    link = one(handling, "[data-area=Household] a")
    assert text(link) == "What it may do with mail"
    target = attr(link, "href")
    assert target == f"/areas/{ids.household}/settings?open=mail#group-mail"
    opened = client.get(target.split("#")[0]).text
    group = one(opened, "[id=group-mail]")
    assert one(group, "details").has_attr("open")


@pytest.mark.spec("UIX-017.b")
def test_from_a_model_to_its_scores(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    link = one(
        client.get("/connections").text, "[data-connection=laptop-ollama] [data-scores-link]"
    )
    assert text(link) == "How well it does"
    path, _, anchor = attr(link, "href").partition("#")
    assert path == "/scores"
    assert select(client.get(path).text, f"[id={anchor}]")


# ── UIX-018 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-018.a")
def test_the_logs_are_two_clicks_away(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    home = client.get("/").text
    assistant = [
        a for a in select(home, "nav[aria-label=Main] a") if attr(a, "href") == "/assistant"
    ]
    assert assistant and assistant[0].find_parent("details") is None
    page = client.get("/assistant").text
    for href in ("/actions", "/egress"):
        links = [a for a in select(page, "main a") if attr(a, "href") == href]
        assert links, href
        assert all(a.find_parent("details") is None for a in links), href
        assert client.get(href).status_code == 200


@pytest.mark.spec("UIX-018.b")
def test_irreversible_proposals_say_so(site: Site, ids: Ids) -> None:
    done = site.instance.assistant.request(
        "example.send", ids.household, {"to": "someone"}, "A synthetic reason."
    )
    assert done.action_id is not None
    client = site.logged_in()
    for path in ("/", "/proposals"):
        page = client.get(path).text
        send = one(page, f"[data-action='{done.action_id}']")
        badge = one(send, "[data-testid=irreversible]")
        assert text(badge) == "Can't be undone"
        if path == "/proposals":
            assert str(send).index("Can't be undone") < str(send).index("Approve")
        tag = one(page, f"[data-action='{ids.action}']")
        assert not select(tag, "[data-testid=irreversible]"), path


# ── BRF-001.b, BRF-005 ──────────────────────────────────────────────────────
@pytest.mark.spec("BRF-001.b")
def test_sections_with_something_come_first(site: Site) -> None:
    site.logged_in()
    household = site.instance.scopes.add_scope("alex", "Household", None).id
    item = site.instance.scopes.add_item("user:alex", household, "document", "A letter", "user")
    site.instance.assistant.set_level("alex", household, "example.tag", "suggest")
    site.instance.assistant.request("example.tag", household, {"item_id": item, "tag": "x"}, "Why.")
    page = site.logged_in().get("/").text
    waiting = one(page, "[data-section=waiting]")
    assert "Tag item" in text(waiting)
    quiet = one(page, "[data-testid=quiet]")
    assert [attr(s, "data-section") for s in select(quiet, "[data-testid=nothing]")] == [
        "since",
        "deadlines",
        "behind",
    ]
    assert str(page).index('data-section="waiting"') < str(page).index('data-testid="quiet"')


def proposals(site: Site, scope_id: int, count: int) -> list[int]:
    assistant = site.instance.assistant
    assistant.set_level("alex", scope_id, "example.tag", "suggest")
    made: list[int] = []
    for n in range(count):
        item = site.instance.scopes.add_item(
            "user:alex", scope_id, "document", f"Letter {n}", "user"
        )
        done = assistant.request("example.tag", scope_id, {"item_id": item, "tag": "t"}, "Why.")
        assert done.action_id is not None
        made.append(done.action_id)
    return made


@pytest.mark.spec("BRF-005.a")
def test_what_waits(site: Site) -> None:
    site.logged_in()
    household = site.instance.scopes.add_scope("alex", "Household", None).id
    made = proposals(site, household, 2)
    page = site.logged_in().get("/").text
    waiting = one(page, "[data-section=waiting]")
    for action_id in made:
        row = one(waiting, f"[data-action='{action_id}']")
        assert "Household" in text(row) and "Why." in text(row)
        assert [text(b) for b in select(row, "button")] == ["Approve", "Reject"]
    counts = [a for a in select(waiting, "a") if text(a) == "Household: 2 proposals"]
    assert counts and attr(counts[0], "href") == f"/proposals?scope={household}"


@pytest.mark.spec("BRF-005.b")
def test_deciding_on_home(site: Site) -> None:
    site.logged_in()
    household = site.instance.scopes.add_scope("alex", "Household", None).id
    made = proposals(site, household, 7)
    client = site.logged_in()
    page = client.get("/").text
    shown = [attr(r, "data-action") for r in select(page, "[data-section=waiting] [data-action]")]
    assert len(shown) == 5
    assert "All 7 in Waiting for you" in texts(page, "a")
    first = int(shown[0])
    assert first in made
    response = client.post(
        f"/actions/{first}/approve", data={"back_to": "/"}, headers={"Origin": ORIGIN}
    )
    assert response.status_code == 303
    location = response.headers["location"]
    assert location.startswith("/?")
    action = site.instance.assistant.action(first)
    assert action.state.value == "applied" and action.decided_by == "user:alex"
    status = one(client.get(location).text, "[role=status]")
    assert text(status).startswith("Approved: tag item")
