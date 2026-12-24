"""The whole app on a Dutch instance (platform/language LNG-001, LNG-002, LNG-006), against the
synthetic world. Needs the built frontend: `npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlparse

import pytest
from playwright.sync_api import Page, ViewportSize, expect

from tests.e2e.test_a11y import SCREENS, menu, settled
from tests.e2e.test_app import PHONE, WIDE, new_context, serious
from tests.e2e.whole.conftest import World
from tests.fixtures.instance import PASSWORD
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tools.voice import FRONTEND, catalogues, load

VIEWS: dict[str, ViewportSize] = {"phone": PHONE, "wide": WIDE}  # type: ignore[dict-item]


def menu_nl(page: Page) -> None:
    page.get_by_role("button", name="Jouw menu").click()
    expect(page.get_by_role("menu")).to_be_visible()


DUTCH_SCREENS = [(at, menu_nl if then is menu else then) for at, then in SCREENS]


@pytest.fixture
def dutch(world: World) -> Iterator[World]:
    world.instance.set_language("alex", "nl")
    yield world


def open_nl(
    world: World, at: str = "/", viewport: ViewportSize | None = None, **options: object
) -> Page:
    """Log in as ``alex`` on the Dutch login screen in a new browser, and open ``at``."""
    context = new_context(world.browser, viewport=viewport or WIDE, **options)
    world.contexts.append(context)
    page = context.new_page()
    page.goto(f"{world.url}{at}")
    page.get_by_label("Loginnaam").fill("alex")
    page.get_by_label("Wachtwoord").fill(PASSWORD)
    page.get_by_role("button", name="Inloggen").click()
    page.wait_for_url(lambda found: urlparse(found).path == at)
    expect(page.get_by_role("main").first).to_be_visible()
    return page


def visit(page: Page, url: str) -> Iterator[str]:
    """Open every screen of the app, and each list's opened state; yield the screen's name."""
    for at, then in DUTCH_SCREENS:
        page.goto(f"{url}{at}")
        page.wait_for_load_state("networkidle")
        if then is not None:
            then(page)
            page.wait_for_load_state("networkidle")
        settled(page)
        yield at + (f" ({getattr(then, '__name__', 'opened')})" if then else "")


def english_only() -> set[str]:
    """The English texts of the catalogues whose Dutch text differs, without placeholders."""
    found: set[str] = set()
    for path in catalogues(FRONTEND):
        if path.name != "en.json":
            continue
        english = load(path)[0] or {}
        dutch = json.loads(Path(path.with_name("nl.json")).read_text(encoding="utf-8"))
        found |= {
            text
            for key, text in english.items()
            if "{" not in text and dutch.get(key) != text and len(text) > 2
        }
    return found


VISIBLE_TEXTS = """() => {
  const out = [];
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const node = walk.currentNode;
    const el = node.parentElement;
    if (!el || el.closest("[data-autodo-wrote]") || !el.checkVisibility()) continue;
    const text = node.textContent.trim();
    if (text) out.push(text);
  }
  for (const el of document.querySelectorAll("[aria-label],[placeholder]")) {
    const said = el.getAttribute("aria-label") || el.getAttribute("placeholder");
    if (el.checkVisibility()) out.push(said);
  }
  return out;
}"""

OVERFLOW = """() => {
  const wide = document.scrollingElement.scrollWidth > window.innerWidth + 1;
  const all = document.querySelectorAll("button, a, input, select, [role=radio], [role=tab]");
  const controls = [...all]
    .filter((el) => el.checkVisibility() && el.clientWidth > 0
      && el.scrollWidth > el.clientWidth + 1
      && getComputedStyle(el).overflow !== "hidden"
      && getComputedStyle(el).textOverflow !== "ellipsis")
    .map((el) => (el.getAttribute("aria-label") || el.textContent || el.tagName).trim());
  return { wide, controls };
}"""


@pytest.mark.spec("LNG-001.b")
def test_a_dutch_instance_is_dutch_everywhere(dutch: World) -> None:
    context = new_context(dutch.browser, viewport=WIDE)
    dutch.contexts.append(context)
    page = context.new_page()
    page.goto(f"{dutch.url}/login")
    assert page.locator("html").get_attribute("lang") == "nl"
    expect(page.get_by_role("button", name="Inloggen")).to_be_visible()
    page = open_nl(dutch, "/papers")
    assert page.locator("html").get_attribute("lang") == "nl"
    places = page.get_by_role("navigation").first
    expect(places.get_by_role("link", name="Vandaag")).to_be_visible()
    expect(places.get_by_role("link", name="Papieren")).to_be_visible()
    places.get_by_role("link", name="Vandaag").click()
    expect(page.get_by_role("link", name="Papieren")).to_be_visible()


@pytest.mark.spec("LNG-002.b")
def test_no_english_on_a_dutch_page(dutch: World) -> None:
    english = english_only()
    page = open_nl(dutch)
    found: list[str] = []
    for name in visit(page, dutch.url):
        texts = page.evaluate(VISIBLE_TEXTS)
        found += [f"{name}: {t!r}" for t in dict.fromkeys(texts) if t in english]
    assert found == [], "\n".join(found)


@pytest.mark.spec("LNG-002.c")
def test_dutch_formats(dutch: World) -> None:
    instance = dutch.instance
    area = dutch.area("Household")
    statement = Statement(
        iban=fake_iban(4455),
        id="W-dutch",
        start="2026-12-01",
        end="2026-12-08",
        entries=[Entry("-1234.56", booked="2026-12-08", description="Dutch formats")],
    )
    done = instance.ledger.upload("alex", area, "dutch.xml", camt053(statement))
    assert done.action_id is not None
    result = instance.assistant.action(done.action_id).result or {}
    (item,) = [int(i) for i in result["added"]]
    page = open_nl(dutch, f"/money/{item}")
    opened = page.locator("[data-opened]").first
    expect(opened).to_contain_text("€ -1.234,56")
    expect(opened).to_contain_text("8 december 2026")


@pytest.mark.spec("LNG-002.d")
def test_messages_after_an_action_are_translated(dutch: World) -> None:
    before = dutch.instance.setting_store.get("alex", "computer.name")
    page = open_nl(dutch, "/settings")
    row = page.locator('[data-row="computer.name"]')
    field = row.get_by_role("textbox")
    field.fill("")
    field.press("Enter")
    expect(row).to_contain_text("Dit mag niet leeg zijn.")
    assert dutch.instance.setting_store.get("alex", "computer.name") == before


@pytest.mark.spec("LNG-006.a")
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_accessibility_in_dutch(dutch: World, scheme: str) -> None:
    problems: list[str] = []
    for view, viewport in VIEWS.items():
        page = open_nl(dutch, viewport=viewport, color_scheme=scheme)
        for name in visit(page, dutch.url):
            problems += [f"{view} {name}: {p}" for p in serious(page)]
            if view == "phone" and page.evaluate(OVERFLOW)["wide"]:
                problems.append(f"{view} {name}: scrolls sideways")
    assert problems == []


@pytest.mark.spec("LNG-006.b")
def test_design_rules_in_dutch(dutch: World) -> None:
    problems: list[str] = []
    for view, viewport in VIEWS.items():
        page = open_nl(dutch, viewport=viewport)
        for name in visit(page, dutch.url):
            found = page.evaluate(OVERFLOW)
            if found["wide"]:
                problems.append(f"{view} {name}: scrolls sideways")
            problems += [f"{view} {name}: {c!r} overflows" for c in found["controls"]]
    assert problems == []


@pytest.mark.spec("BRF-016.a")
def test_a_failed_job_in_dutch(dutch: World) -> None:
    from autodo.ports.jobs import JobStatus

    dutch.job("paper-copy", JobStatus.FAILED, "internal error: OperationalError: no such table")
    page = open_nl(dutch)
    problem = page.locator("[data-screen=today] [data-card]").first
    expect(problem).to_have_attribute("data-kind", "problem")
    expect(problem.get_by_role("heading")).to_have_text(
        "Ik kon je papieren niet naar je eigen map kopiëren."
    )
    expect(problem).to_contain_text("Op Deze installatie staat wat er misging")
    expect(problem.get_by_role("link", name="Open Deze installatie")).to_be_visible()
    expect(problem).not_to_contain_text("OperationalError")
    expect(problem).not_to_contain_text("paper-copy")


@pytest.mark.spec("USR-009.b")
def test_the_changes_in_dutch(dutch: World) -> None:
    dutch.instance.todos.add("alex", dutch.area("Household"), "Pay the rent")
    page = open_nl(dutch, "/office/installation")
    page.get_by_role("button", name="Laat de wijzigingen zien").click()
    expect(page.get_by_text("Todo “Pay the rent” toegevoegd door alex")).to_be_visible()
    with dutch.instance.store.session() as session:
        assert all(e.code for e in session.list_events(0, 100))
    expect(page.get_by_text("added the todo")).to_have_count(0)


@pytest.mark.spec("BRF-018.a")
def test_a_proposal_in_dutch(dutch: World) -> None:
    done = dutch.instance.assistant.request(
        "todo.create", dutch.area("Household"), {"title": "Pay the rent"}, "a letter", propose=True
    )
    page = open_nl(dutch)
    expect(page.locator("[data-card]").first).to_be_visible()
    more = page.get_by_role("button", name=re.compile(r"^en nog \d+$"))
    if more.count():
        more.click()
    card = page.locator(f'[data-card="action:{done.action_id}"]')
    expect(card.get_by_role("heading")).to_have_text("Een todo maken voor “Pay the rent”?")


@pytest.mark.spec("BRF-018.b")
def test_a_learned_rule_says_what_each_answer_does(dutch: World) -> None:
    from autodo.core.memory import update as mu

    area, rule = dutch.area("Household"), "Ik berg nieuwsbrieven van Example Shop op."
    why = "Je borg de mail “Spring sale” en de mail “Summer sale” op."
    with dutch.instance.store.session() as session:
        at = dutch.instance.attribution("assistant")
        found = session.add_proposal(area, mu.ADD_RULE, None, rule, why, (), 900, "call-1", 0, at)
    done = dutch.instance.assistant.request("memory.change", area, {"proposal_id": found}, why)
    page = open_nl(dutch)
    expect(page.locator("[data-card]").first).to_be_visible()
    more = page.get_by_role("button", name=re.compile(r"^en nog \d+$"))
    if more.count():
        more.click()
    card = page.locator(f'[data-card="action:{done.action_id}"]')
    expect(card.get_by_role("heading")).to_have_text(
        f"Zal ik dit voortaan altijd doen voor Household? “{rule}”"
    )
    expect(card).to_contain_text(why)
    expect(card.get_by_role("button", name="Ja, voortaan")).to_be_visible()
    expect(card.get_by_role("button", name="Nee, niet doen")).to_be_visible()


@pytest.mark.spec("LNG-002.e")
def test_what_autodo_reports_about_itself_in_dutch(dutch: World) -> None:
    from autodo.adapters.web.api.office import health_answer
    from autodo.core import health as health_rules
    from autodo.core.health import HealthReport

    now = dutch.now()
    report = HealthReport(
        (health_rules.cloud_storage(False, {}, now), health_rules.mail([], now)), now
    )
    answer = health_answer(report).model_dump_json()
    with dutch.instance.store.session() as session:
        one, other = session.subjects()[:2]
        session.set_possible_duplicate(one.item_id, other.item_id)

    page = open_nl(dutch)
    page.context.route(
        "**/api/office/installation/health",
        lambda route: route.fulfill(content_type="application/json", body=answer),
    )
    page.goto(f"{dutch.url}/card/subject:{one.item_id}")
    question = page.get_by_role("heading", name=f"Zijn “{one.name}” en “{other.name}” hetzelfde?")
    expect(question).to_be_visible()

    page.goto(f"{dutch.url}/office/installation")
    cloud = page.locator("[data-row=health-cloud-storage]")
    expect(cloud).to_contain_text("Er is geen cloudopslag verbonden")
    expect(cloud).to_contain_text("Verbind cloudopslag bij Verbindingen.")
    expect(page.locator("[data-row=health-mail]")).to_contain_text("0 mailboxen zijn bijgewerkt.")
    expect(page.locator("main")).not_to_contain_text("cloud storage")

    page.goto(f"{dutch.url}/papers")
    page.locator("[data-paper]").filter(has_text="Invoice 2026-031").first.click()
    expect(page.locator("[data-read=type]")).to_contain_text("Factuur")
    expect(page.locator("[data-read=type]")).not_to_contain_text("invoice")
