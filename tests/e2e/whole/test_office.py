"""The Back office, the receipt and Settings, the whole app (back-office, do-it-tell-me-after,
settings-store): reached from Your menu, plain, and every change shows where the others read it."""

from __future__ import annotations

import html
import re
import secrets
import time
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlparse

import pytest
from playwright.sync_api import Page, Route, expect

from autodo.core.llm.gateway import CUT_OFF
from autodo.core.llm.recorder import RecordedCall
from autodo.core.llm.redaction import Hidden, HiddenBy
from autodo.ports.llm import ModelInfo, PriceSource
from tests.e2e.test_app import SETTLED, log_in, new_context
from tests.e2e.whole.conftest import PHONE, WIDE, World
from tests.fixtures.banks import Account, FakeEnableBanking
from tests.fixtures.cloud import FakeProton
from tests.fixtures.llm import stored_service
from tests.fixtures.sharing import connect_google

SECTIONS = [
    "What I may do",
    "What I know",
    "Connections",
    "Areas",
    "Regional settings",
    "Privacy",
    "This installation",
    "Logbook",
    "Settings",
]


def section(page: Page, name: str) -> None:
    page.get_by_role("navigation", name="Sections").get_by_role(
        "link", name=name, exact=True
    ).click()


@pytest.mark.spec("CFG-007.a", "CFG-007.b")
def test_the_back_office_from_your_menu(world: World) -> None:
    for viewport in (PHONE, WIDE):
        page = world.open("/", viewport)
        page.get_by_role("button", name="Your menu").click()
        page.get_by_role("menuitem", name="Back office").click()
        menu = page.get_by_role("navigation", name="Sections")
        expect(menu.get_by_role("link")).to_have_text([re.compile(f"^{name}") for name in SECTIONS])
        expect(page.get_by_role("navigation", name="Places")).to_have_count(0)
        if viewport == PHONE:
            expect(menu).to_contain_text("I act when I am sure.")
            expect(menu).to_contain_text("since yesterday. The last one was")


@pytest.mark.spec("ACT-009.b", "ACT-011.a", "ACT-012.a", "ACT-013.a", "ACT-021.a", "ACT-021.b")
def test_put_back_on_the_receipt(world: World) -> None:
    page = world.open("/")
    page.locator("[data-put-away]").get_by_role("link", name=re.compile("paper")).click()
    expect(page).to_have_url(f"{world.url}/receipt?place=papers")
    lines = page.get_by_role("article")
    expect(lines).to_have_count(1)
    expect(page.get_by_role("radio", name="Papers 1")).to_be_checked()
    page.get_by_role("radio", name="After asking").click()
    expect(lines).to_have_count(0)
    page.get_by_role("radio", name="Without asking").click()
    filed = lines.filter(has_text="Put De Regenboog, trip form away.")
    filed.get_by_role("button", name="Why?").click()
    expect(filed).to_contain_text("It is the form from the school")
    filed.get_by_role("button", name="Put it back").click()
    expect(filed.get_by_text("Put back")).to_be_visible()

    page.goto(f"{world.url}/")
    expect(page.locator("[data-put-away]")).not_to_contain_text("paper")
    page.goto(f"{world.url}/receipt?place=papers")
    expect(filed.get_by_text("Put back")).to_be_visible()
    filed.get_by_role("button", name="Undo").click()
    expect(filed.get_by_role("button", name="Put it back")).to_be_visible()
    expect(page.get_by_role("radio", name="Papers 1")).to_be_visible()
    filed.get_by_role("button", name="Put it back").click()
    expect(filed.get_by_text("Put back")).to_be_visible()
    expect(page.get_by_role("radio", name=re.compile(r"^Papers$|^Papers 0$"))).to_be_visible()


@pytest.mark.spec("ACT-009.a")
def test_the_receipt_is_one_timeline(world: World) -> None:
    page = world.open("/receipt")
    expect(page.get_by_role("heading", name="Put away", level=1)).to_be_visible()
    lines = page.get_by_role("article")
    expect(lines.filter(has_text="Matched a payment to Eneco.")).to_be_visible()
    expect(lines.filter(has_text="Put new payments in categories").first).to_contain_text("Other")
    expect(page.get_by_text("Made a backup")).to_have_count(0)
    expect(page.get_by_text("Did one thing")).to_have_count(0)


@pytest.mark.spec("CFG-049.a", "CFG-049.c", "USR-016.a")
def test_the_logbook(world: World) -> None:
    world.instance.todos.add("alex", world.area("Household"), "Pay the rent")
    page = world.open("/office/logbook")
    rows = page.get_by_role("main").get_by_role("listitem")
    expect(rows.filter(has_text="alex added the todo “Pay the rent”")).to_have_count(1)
    expect(rows.filter(has_text="I made a backup")).to_have_count(1)
    page.get_by_role("radio", name="Logins").click()
    expect(rows.filter(has_text="alex logged in").first).to_be_visible()
    expect(page.get_by_text("Pay the rent")).to_have_count(0)
    page.get_by_role("link", name="Open Put away").click()
    expect(page.get_by_role("heading", name="Put away", level=1)).to_be_visible()


@pytest.mark.spec("CFG-009.a", "CFG-009.b")
def test_what_i_may_do(world: World) -> None:
    page = world.open("/office/may")
    expect(
        page.get_by_role("listitem").filter(has_text="Make a folder in your mailbox")
    ).to_contain_text("Locked: I always ask")
    paying = page.get_by_role("listitem").filter(has_text="Pay a bill or move money")
    expect(paying).to_contain_text("Locked: I never do this")
    expect(paying.get_by_role("radio")).to_have_count(0)
    kind = page.get_by_role("listitem").filter(has_text="Make a todo on Today")
    kind.get_by_role("radio", name="I ask first").click()
    expect(kind).to_contain_text("By hand")
    home = world.open("/office", PHONE)
    expect(home.get_by_role("navigation", name="Sections")).to_contain_text(
        "1 kind is set by hand."
    )
    kind.get_by_role("button", name="Follow the setting on top").click()
    expect(kind).not_to_contain_text("By hand")
    expect(kind.get_by_role("radio", name="I do it, then tell you")).to_be_checked()


@pytest.mark.spec("CFG-009.c", "AUT-009.b")
def test_the_trust_setting_is_the_same_in_settings(world: World) -> None:
    page = world.open("/office/may")
    page.get_by_role("radio", name="I always ask first").click()
    expect(page.get_by_text("I ask before everything I do.")).to_be_visible()
    section(page, "Settings")
    trust = page.get_by_role("radiogroup", name="How much I do on my own")
    expect(trust.get_by_role("radio", name="I always ask first")).to_be_checked()
    with page.expect_response(lambda r: r.request.method == "PUT" and "/api/settings/" in r.url):
        trust.get_by_role("radio", name="I act whenever I can").click()
    page.goto(f"{world.url}/office/may")
    expect(page.get_by_role("radio", name="I act whenever I can")).to_be_checked()
    with world.instance.store.session() as session:
        changes = [str(e.facts) for e in session.list_events(0, 20) if e.actor == "user:alex"]
    assert any("ask_first" in c for c in changes) and any("whenever_can" in c for c in changes)


@pytest.mark.spec("CFG-010.b", "CFG-010.c", "CFG-010.d")
def test_telling_and_forgetting(world: World) -> None:
    page = world.open("/office/know")
    page.get_by_label("What should I remember?").fill("The bins go out on Tuesday")
    with page.expect_response(
        lambda r: r.request.method == "POST" and r.url.endswith("/api/office/know")
    ) as made:
        page.keyboard.press("Enter")
    assert made.value.json()["area"] == world.area("Household")
    row = page.locator("[data-row]").filter(has_text="The bins go out on Tuesday")
    expect(row.get_by_text("Remembered")).to_be_visible()
    row.get_by_role("button", name="Forget this").click()
    expect(row.get_by_text("Forgotten")).to_be_visible()
    row.get_by_role("button", name="Undo").click()
    expect(row.get_by_text("Forgotten")).to_have_count(0)


@pytest.mark.spec("CFG-011.a", "CFG-011.b", "CFG-011.d")
def test_connections(world: World) -> None:
    world.refusing_mailbox("alex@example.com", timedelta(minutes=46))
    page = world.open("/office/connections")
    refused = page.get_by_role("listitem").filter(has_text="alex@example.com")
    expect(refused).to_contain_text("Needs you")
    expect(refused.get_by_role("button", name="Sign in again")).to_be_visible()
    bank = page.get_by_role("listitem").filter(has_text="Account ending in 4821")
    expect(bank).to_contain_text("I can only look.")
    expect(bank).to_contain_text("Last statement: 9 December")
    expect(page.get_by_role("region", name=re.compile("^Add a"))).to_have_count(0)
    page.get_by_role("button", name="Add a mailbox").click()
    sheet = page.get_by_role("region", name="Add a mailbox")
    expect(sheet.get_by_role("radio", name="Gmail")).to_be_visible()
    sheet.get_by_role("button", name="Close").click()
    page.locator("[data-row=add-service]").get_by_role("button", name="Add an AI service").click()
    sheet = page.get_by_role("region", name="Add an AI service")
    expect(sheet.get_by_role("button", name="Sign in")).to_be_visible()


@pytest.mark.spec("CON-025.a", "SEB-001.a")
def test_connecting_a_bank_starts_from_one_list(world: World) -> None:
    page = world.open("/office/connections")
    page.get_by_role("button", name="Connect a bank").click()
    sheet = page.get_by_role("region", name="Connect a bank")
    expect(sheet.locator("[data-row='bank-choice:Revolut Business']")).to_be_visible()
    expect(sheet.locator("[data-row='bank-choice:Trading 212']")).to_be_visible()
    expect(sheet.locator("[data-row='bank-choice:ING']")).to_be_visible()
    expect(sheet).not_to_contain_text("Enable Banking")
    sheet.get_by_role("searchbox", name="Find your bank or broker").fill("ing")
    expect(sheet.locator("[data-row='bank-choice:Revolut Business']")).to_have_count(0)
    sheet.locator("[data-row='bank-choice:ING']").get_by_role("button", name="Choose").click()
    setup = page.get_by_role("region", name="One-time setup for ING")
    expect(setup).to_contain_text("Enable Banking")
    with page.expect_download() as download:
        setup.get_by_role("button", name="Download the public key").click()
    key = Path(download.value.path()).read_text(encoding="ascii")
    assert key.startswith("-----BEGIN PUBLIC KEY-----")
    assert "PRIVATE" not in key


@pytest.mark.parametrize("width", [390, 1280])
def test_a_long_return_address_stays_inside_the_bank_sheet(world: World, width: int) -> None:
    page = world.open("/office/connections", viewport={"width": width, "height": 844})
    long = "https://autodo.long-example-name.example.com/api/office/connections/bank/back"

    def with_long_address(route: Route) -> None:
        answer = route.fetch()
        route.fulfill(response=answer, json={**answer.json(), "back": long})

    page.route("**/connections/bank/setup", with_long_address)
    page.get_by_role("button", name="Connect a bank").click()
    page.locator("[data-row='bank-choice:ING']").get_by_role("button", name="Choose").click()
    form = page.locator("[data-bank-sheet=setup]")
    expect(form).to_contain_text(long)
    body = form.locator("..")
    assert body.evaluate("e => e.scrollWidth - e.clientWidth") <= 0


def test_a_landing_stamp_does_not_widen_the_page(world: World) -> None:
    page = world.open("/profile", viewport=PHONE, reduced_motion="no-preference")
    page.get_by_role("button", name="Change your name").click()
    page.get_by_label("Name", exact=True).fill("Alexandra")
    page.get_by_role("button", name="Save").click()
    stamp = page.locator("#root [data-row=me] [data-stamp]")
    expect(stamp).to_be_visible()
    # It lands from more than twice its size; it is held there to measure the page.
    stamp.evaluate("e => e.getAnimations().forEach(a => { a.pause(); a.currentTime = 50 })")
    assert stamp.evaluate("e => e.getBoundingClientRect().right > window.innerWidth")
    page.evaluate("() => window.scrollTo(200, 0)")
    root = page.locator("html")
    assert root.evaluate("e => [e.scrollWidth - e.clientWidth, window.scrollX]") == [0, 0]


def come_back_from(page: Page, site: str, address: str) -> None:
    """Another site sends the browser to ``address``, as after signing in there."""
    link = f'<!doctype html><a href="{html.escape(address)}">Back</a>'
    page.context.route(f"{site}/**", lambda r: r.fulfill(body=link, content_type="text/html"))
    page.goto(f"{site}/")
    page.get_by_role("link", name="Back").click()


@pytest.mark.spec("SEB-002.d", "API-010.a")
def test_back_from_the_banks_own_site(world: World) -> None:
    page = world.open("/office/connections")
    nets = world.instance.options.bank_networks
    assert nets is not None
    eb = nets["enable-banking"]
    assert isinstance(eb, FakeEnableBanking)
    eb.with_bank("Fakebank", Account("Current account"))
    banks = world.instance.banks
    banks.start_setup("alex")
    banks.set_app_id("alex", "1a2b3c4d-0000-4000-8000-000000000001")
    back = f"{world.url}/api/office/connections/bank/back"
    landed = eb.sign_in(banks.start("alex", "Fakebank", "NL", back, None))
    come_back_from(page, "https://bank.example.org", landed)
    expect(page.locator("[data-bank-sheet=areas]")).to_contain_text("I found 1 account at Fakebank")
    assert urlparse(page.url).path == "/office/connections"


@pytest.mark.spec("CON-017.e")
def test_back_from_openrouters_own_site(world: World) -> None:
    page = world.open("/office/connections")
    done = f"{world.url}/api/office/connections/ai/openrouter/done?code=c&state=nobody"
    come_back_from(page, "https://openrouter.example.org", done)
    page.wait_for_url(lambda found: urlparse(found).path == "/office/connections")
    expect(page.get_by_role("main").first).to_be_visible()


def ai_services(world: World) -> None:
    """Anthropic with two priced models, and LM Studio here with a chat and an embedding model."""

    def listed(model: str, price_in: int, price_out: int) -> ModelInfo:
        return ModelInfo(
            model,
            model,
            price_in_micro=price_in,
            price_out_micro=price_out,
            price_source=PriceSource.LIST,
            price_checked="2026-12-01",
        )

    free = {"price_in_micro": 0, "price_out_micro": 0, "price_source": PriceSource.FREE}
    anthropic = stored_service(
        world.instance,
        "Anthropic",
        "https://api.anthropic.com",
        "sk-ant-test-" + secrets.token_hex(4),
        (
            listed("model-a", 1_000_000, 5_000_000),
            listed("model-b", 3_000_000, 15_000_000),
        ),
        kind="anthropic",
    )
    stored_service(
        world.instance,
        "LM Studio",
        "http://127.0.0.1:1234/v1",
        models=(
            ModelInfo("chat-7b", "chat-7b", **free),
            ModelInfo("embed-small", "embed-small", embedding=True, **free),
        ),
    )
    world.instance.llm.choose_model("alex", anthropic.id, "model-a")


@pytest.mark.spec("CFG-011.i", "CFG-011.j")
def test_choosing_the_model(world: World) -> None:
    ai_services(world)
    page = world.open("/office/connections")
    model = page.locator("[data-row=model]")
    expect(model).to_contain_text("model-a")
    model.get_by_role("button", name="Choose another model").click()
    sheet = page.get_by_role("region", name="Choose the model I use")
    expect(sheet.get_by_role("heading", level=3)).to_have_text(
        ["Anthropic", "LM Studio, on this computer"]
    )
    expect(sheet.locator("[data-row='work:model-b']")).to_contain_text("price list of 1 December")
    expect(sheet.locator("[data-row='work:chat-7b']")).to_contain_text("Free")
    expect(sheet.get_by_text("embed-small")).to_have_count(0)
    sheet.locator("[data-row='work:chat-7b']").get_by_role("button", name="Use this").click()
    expect(model).to_contain_text("chat-7b")
    assert world.instance.llm.chosen().model.id == "chat-7b"  # type: ignore[union-attr]
    page.locator("[data-row=search]").get_by_role("button", name="Turn on").click()
    search = page.get_by_role("region", name="Choose the model for searching by meaning")
    expect(search.locator("[data-row^='search:']")).to_have_count(1)
    search.locator("[data-row='search:embed-small']").get_by_role("button", name="Use this").click()
    expect(page.locator("[data-row=search]")).to_contain_text("With embed-small, on this computer")
    lm_studio = page.get_by_role("listitem").filter(has_text="Found on this computer")
    lm_studio.get_by_role("button", name="Its models").click()
    own = page.get_by_role("region", name="LM Studio, on this computer")
    expect(own.locator("[data-row='work:chat-7b']")).to_contain_text("In use")
    expect(own.locator("[data-row='search:embed-small']")).to_contain_text("In use")


@pytest.mark.spec("CFG-011.e")
def test_changing_a_mailbox(world: World) -> None:
    world.refusing_mailbox("studio@example.com", timedelta(hours=2))
    page = world.open("/office/connections")
    row = page.get_by_role("listitem").filter(has_text="studio@example.com")
    row.get_by_role("button", name="Change").click()
    details = page.get_by_role("region", name="studio@example.com")
    expect(details).to_contain_text("Tidy this mailbox")
    details.get_by_role("button", name="Change the sign-in").click()
    sheet = page.get_by_role("region", name="Change the sign-in for studio@example.com")
    expect(sheet.get_by_label("Server")).to_have_value("imap.example.com")
    expect(sheet.get_by_label("Password")).to_have_value("")
    sheet.get_by_label("Server").fill("mail.example.com")
    sheet.get_by_role("button", name="Save").click()
    expect(
        page.get_by_role("region", name="Change the sign-in for studio@example.com")
    ).to_have_count(0)
    expect(page.get_by_role("region", name="studio@example.com")).to_contain_text(
        "mail.example.com"
    )
    [box] = [c for c in world.instance.mail.connections() if c.name == "studio@example.com"]
    assert box.host == "mail.example.com" and box.password


@pytest.mark.spec("STO-018.c", "STO-018.a")
def test_keeping_a_copy_in_the_cloud(world: World) -> None:
    for d in world.instance.cloud.services():
        world.instance.cloud.disconnect("alex", d.driver)
    page = world.open("/office/connections")
    storage = page.locator("[data-row=storage]")
    expect(storage).to_contain_text("Needs you")
    expect(storage).to_contain_text("No backup")
    expect(page.locator("[data-row=no-drive]")).to_be_visible()
    storage.get_by_role("button", name="Add cloud storage").click()
    sheet = page.get_by_role("region", name="Add cloud storage")
    sheet.get_by_role("button", name="Sign in at Google Drive").click()
    expect(page.locator("[data-row='drive:google_drive']")).to_be_visible(timeout=15_000)
    expect(storage).to_contain_text("Backup, to your Google Drive")
    expect(page.get_by_role("region", name="Add cloud storage")).to_have_count(0)


@pytest.mark.spec("STO-026.b")
def test_a_sign_in_that_cant_run_here(world: World, tmp_path: Path) -> None:
    proton = FakeProton(tmp_path / "proton")
    (proton.state / "no-avx").touch()
    world.instance.cloud.drivers["proton_drive"] = proton.driver()
    page = world.open("/office/connections")
    page.locator("[data-row=storage]").get_by_role("button", name="Add cloud storage").click()
    sheet = page.get_by_role("region", name="Add cloud storage")
    sheet.get_by_role("button", name="Sign in at Proton Drive").click()
    expect(sheet.get_by_role("alert")).to_have_text(
        "Proton Drive can't run on this computer, so I can't sign in there from here."
    )


@pytest.mark.spec("STO-018.b")
def test_disconnecting_from_its_sheet(world: World) -> None:
    if not world.instance.cloud.connected():
        connect_google(world.instance)
    page = world.open("/office/connections")
    row = page.locator("[data-row='drive:google_drive']")
    row.get_by_role("button", name="Change").click()
    sheet = page.get_by_role("region", name="Google Drive")
    sheet.get_by_role("button", name="Disconnect Google Drive").click()
    asking = page.get_by_role("region", name="Disconnect Google Drive?")
    expect(asking).to_contain_text("Nothing there is deleted")
    asking.get_by_role("button", name="Disconnect", exact=True).click()
    expect(page.locator("[data-row=storage]")).to_contain_text("No backup")
    expect(page.locator("[data-row='drive:google_drive']")).to_have_count(0)
    assert not world.instance.cloud.services()


@pytest.mark.spec("STO-021.a")
def test_choosing_where_papers_are_kept(world: World, tmp_path: Path) -> None:
    cloud = world.instance.cloud
    cloud.drivers["proton_drive"] = FakeProton(tmp_path / "proton").driver()
    cloud.start("proton_drive", "alex")
    for _ in range(400):
        if cloud.poll():
            break
        time.sleep(0.025)
    page = world.open("/office/connections")
    papers = page.locator("[data-row=papers]")
    expect(papers).to_contain_text("Papers are not available outside the autodo app")
    papers.get_by_role("button", name="Change").click()
    sheet = page.get_by_role("region", name="Where your papers are kept")
    expect(sheet).to_contain_text("Those files are not locked")
    sheet.locator("[data-row='papers:proton_drive']").get_by_role("button", name="Use this").click()
    expect(papers).to_contain_text("Papers are also kept in your Proton Drive")
    expect(papers).to_contain_text("“autodo papers”")
    expect(papers).to_contain_text("Put a file in its Inbox folder and I take it in.")
    assert world.instance.paper_copy.place() == "proton_drive"


@pytest.mark.spec("STO-021.c")
def test_the_papers_row_says_changes_come_back(world: World, tmp_path: Path) -> None:
    instance = world.instance
    if "google_drive" not in [s.driver for s in instance.cloud.services()]:
        connect_google(instance)
    instance.paper_copy.set_place("alex", "google_drive", confirm=True)
    page = world.open("/office/connections")
    papers = page.locator("[data-row=papers]")
    expect(papers).to_contain_text("I do the same here. Files you add there yourself I can't see.")
    cloud = instance.cloud
    cloud.drivers["proton_drive"] = FakeProton(tmp_path / "proton").driver()
    cloud.start("proton_drive", "alex")
    for _ in range(400):
        if cloud.poll():
            break
        time.sleep(0.025)
    instance.paper_copy.set_place("alex", "proton_drive", confirm=True)
    assert instance.paper_copy.place() == "proton_drive"
    page.reload()
    expect(papers).to_contain_text("I do the same here; files you add there come in too.")
    instance.paper_copy.set_place("alex", "nowhere")


@pytest.mark.spec("STO-022.a", "STO-022.b")
def test_moving_the_papers_folder(world: World, tmp_path: Path) -> None:
    proton = FakeProton(tmp_path / "proton")
    cloud = world.instance.cloud
    cloud.drivers["proton_drive"] = proton.driver()
    cloud.start("proton_drive", "alex")
    for _ in range(400):
        if cloud.poll():
            break
        time.sleep(0.025)
    world.instance.paper_copy.set_place("alex", "proton_drive", confirm=True)
    inbox = proton.state / "drive" / "my-files" / "autodo papers" / "Inbox"
    inbox.mkdir(parents=True)
    (inbox / "scan.pdf").write_bytes(b"%PDF-1.4 synthetic scan")
    (proton.state / "drive" / "my-files" / "Taken").mkdir()
    page = world.open("/office/connections")
    papers = page.locator("[data-row=papers]")
    papers.get_by_role("button", name="Change the folder").click()
    sheet = page.get_by_role("region", name="The papers folder")
    field = sheet.get_by_label("The folder")
    field.fill("Taken")
    sheet.get_by_role("button", name="Save").click()
    expect(sheet.get_by_role("alert")).to_contain_text("There is already a folder “Taken”")
    field.fill("Documents/Papers")
    expect(sheet).to_contain_text("the Inbox too")
    sheet.get_by_role("button", name="Save").click()
    expect(papers).to_contain_text("“Documents/Papers”")
    moved = proton.state / "drive" / "my-files" / "Documents" / "Papers" / "Inbox" / "scan.pdf"
    assert moved.is_file()


@pytest.mark.spec("STO-021.b")
def test_a_folder_on_this_computer_needs_the_launcher(world: World) -> None:
    page = world.open("/office/connections")
    page.locator("[data-row=papers]").get_by_role("button", name="Change").click()
    sheet = page.get_by_role("region", name="Where your papers are kept")
    sheet.locator("[data-row='papers:this_computer']").get_by_role(
        "button", name="Use this"
    ).click()
    here = page.get_by_role("region", name="A folder on your computer")
    expect(here).to_contain_text("autodo papers ~/autodo-papers")
    assert world.instance.paper_copy.place() == "nowhere"


@pytest.mark.spec("CFG-012.a", "CFG-012.b", "RED-011.c")
def test_privacy(world: World) -> None:
    ai_services(world)
    page = world.open("/office/privacy")
    expect(page.get_by_role("listitem").filter(has_text="spent on AI")).to_be_visible()
    expect(page.locator("[data-row=model]")).to_contain_text("The AI model is model-a, online")
    hiding = page.locator("[data-row=hide-names]")
    expect(hiding).to_contain_text("IBANs and other ID numbers are always hidden")
    hiding.get_by_role("button", name="Change in Connections").click()
    switch = page.locator("[data-row=hide-names]").get_by_role("switch")
    expect(switch).to_be_checked()
    switch.click()
    expect(page.locator("[data-row=hide-names]")).to_contain_text("go to Anthropic as they are")
    assert world.instance.llm.hide_names() is True
    page.get_by_role("button", name="Yes, stop hiding them").click()
    expect(switch).not_to_be_checked()
    assert world.instance.llm.hide_names() is False


@pytest.mark.spec("CFG-046.a", "CFG-046.b", "CFG-046.c", "CFG-047.a", "CFG-047.b")
def test_look_inside_ai_calls(world: World) -> None:
    ai_services(world)
    llm = world.instance.llm
    page = world.open("/office/privacy", PHONE)
    recorder = page.locator("[data-row=recorder]")
    recorder.get_by_role("button", name="Record for a day").click()
    assert llm.recording() is None
    page.get_by_role("button", name="Record for 24 hours").click()
    expect(recorder).to_contain_text("Turned on by Alex")
    expect(page.locator("[data-row=no-calls]")).to_be_visible()
    llm.recorder.add(
        RecordedCall(
            "call-1", world.now(), "mail.triage", "Anthropic", "model-a", False, "invalid",
            CUT_OFF, None, 1300, 812, 64, 900, "Sort this mail.",
            '{"body": "Dear [NAME_1],\\nyour bill is ready."}', '{"category": "bi', "",
            (Hidden("[NAME_1]", "Jan Jansen", HiddenBy.FINDER),),
        )
    )  # fmt: skip
    page.reload()
    row = page.locator("[data-row=call-call-1]")
    expect(row).to_contain_text("Not usable")
    row.get_by_role("button", name="Look inside").click()
    text = page.locator("[data-row=input]")
    text.get_by_role("button", name="[NAME_1]").click()
    expect(text).to_contain_text("Dear Jan Jansen")
    text.get_by_role("button", name="Jan Jansen").click()
    expect(text).to_contain_text("Dear [NAME_1]")
    expect(page.locator("[data-row=problem]")).to_contain_text("cut off at the output limit")
    expect(page.locator("[data-row=answer]")).to_contain_text('{"category": "bi')
    page.get_by_role("button", name="Back", exact=True).click()
    page.get_by_role("button", name="Stop and delete").click()
    expect(recorder).to_contain_text("Off.")
    assert llm.recording() is None


@pytest.mark.spec("CFG-013.b")
def test_no_check_while_it_is_off(world: World) -> None:
    page = world.open("/office/installation")
    expect(page.get_by_role("button", name="Check now")).to_have_count(0)
    expect(page.get_by_role("button", name="Look for new versions")).to_be_visible()


@pytest.mark.spec("HLT-014.a")
def test_this_installation_shows_before_its_checks(world: World) -> None:
    context = new_context(world.browser, viewport=WIDE)
    world.contexts.append(context)
    held: list[Route] = []
    context.route("**/api/office/installation/health", lambda route: held.append(route))
    asked: list[str] = []
    context.on(
        "request",
        lambda r: asked.append(r.url) if r.url.endswith("/api/office/installation") else None,
    )
    page = log_in(context, world.url, "/office/installation")
    expect(page.locator("[data-row=name]")).to_be_visible()
    expect(page.locator("[data-row=version]")).to_be_visible()
    checking = page.locator("[data-row=health-checking]")
    expect(checking).to_contain_text("I'm checking everything")
    assert len(held) == 1
    held[0].continue_()
    expect(checking).to_have_count(0)
    assert len(asked) == 1  # one visit, one ask


# ── Settings ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("CFG-039.a")
def test_your_look_in_your_profile(world: World) -> None:
    page = world.open("/profile")
    night = page.get_by_role("radiogroup", name="Night shift")
    expect(night.get_by_role("radio", name="Follow this device")).to_be_checked()
    night.get_by_role("radio", name="Always").click()
    expect(night.get_by_role("radio", name="Always")).to_be_checked()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.get_by_role("radiogroup", name="Text size").get_by_role("radio", name="Large").click()
    expect(page.locator("html")).to_have_attribute("data-text", "large")
    expect(page.get_by_role("button", name="Save")).to_have_count(0)
    assert world.instance.setting_store.get("alex", "look.night_shift") == "always"
    assert world.instance.setting_store.get("alex", "look.text_size") == "large"
    assert world.instance.setting_store.get("sam", "look.night_shift") == "follow_device"


@pytest.mark.spec("CFG-037.a", "CFG-037.b", "LNG-012.a")
def test_regional_settings(world: World) -> None:
    page = world.open("/office/region")
    expect(page.get_by_role("heading", name="Regional settings")).to_be_visible()
    twelve = page.get_by_role("radiogroup", name="Time format").get_by_role("radio", name="12-hour")
    # The pill shows as chosen before the answer (UIX-037), so the store is read after it.
    with page.expect_response(re.compile(r"/api/settings/region\.time_format")):
        twelve.click()
    expect(twelve).to_be_checked()
    assert world.instance.setting_store.get("alex", "region.time_format") == "12h"
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{world.url}/office")
    expect(
        page.get_by_text("English, 12-hour time. For everyone on this computer.")
    ).to_be_visible()
    page.set_viewport_size({"width": 1280, "height": 860})
    page.goto(f"{world.url}/office/region")
    page.get_by_role("radiogroup", name="Language").get_by_role("radio", name="Nederlands").click()
    expect(page.locator("html")).to_have_attribute("lang", "nl")
    expect(page.get_by_role("heading", name="Regio-instellingen")).to_be_visible()
    assert world.instance.language() == "nl"


@pytest.mark.spec("CFG-038.a")
def test_what_ai_may_cost(world: World) -> None:
    world.instance.setting_store.set("alex", "ai.monthly_limit", "10.00")
    page = world.open("/office/connections")
    cost = page.locator("[data-row=cost]")
    expect(cost).to_contain_text("spent this month")
    cost.get_by_role("button", name="Change the limit").click()
    page.get_by_role("textbox", name="Most per month").fill("15")
    page.get_by_role("button", name="Save").click()
    expect(cost).to_contain_text("15.00")
    assert str(world.instance.setting_store.get("alex", "ai.monthly_limit")) == "15.00"


@pytest.mark.spec("UIX-030.c")
def test_the_look_stays_after_a_reload(world: World) -> None:
    page = world.open("/profile")
    page.get_by_role("radiogroup", name="Night shift").get_by_role("radio", name="Always").click()
    page.get_by_role("radiogroup", name="Text size").get_by_role("radio", name="Large").click()
    html = page.locator("html")
    expect(html).to_have_attribute("data-text", "large")
    page.reload()
    expect(html).to_have_attribute("data-theme", "dark")
    expect(html).to_have_attribute("data-text", "large")

    def bare(route: Route) -> None:
        """The entry page as a server that knows no look serves it (the frontend dev server)."""
        found = route.fetch()
        body = re.sub(r"<html[^>]*>", '<html lang="en">', found.text(), count=1)
        route.fulfill(response=found, body=body)

    page.route(re.compile(r"/profile$"), bare)
    page.reload()
    expect(html).to_have_attribute("data-theme", "dark")
    expect(html).to_have_attribute("data-text", "large")


@pytest.mark.spec("CFG-017.d", "CFG-017.e")
def test_the_table_is_the_page(world: World) -> None:
    page = world.open("/settings")
    expect(page.get_by_role("radiogroup", name="Night shift")).to_be_visible()
    expect(page.get_by_role("radio", name="The short list")).to_have_count(0)
    for key in ("look.night_shift", "region.language", "ai.monthly_limit"):
        expect(page.locator(f"[data-row='{key}']")).to_be_visible()
    expect(page.locator("[data-row^='areas.']")).to_have_count(0)
    look = page.get_by_role("region", name="Look")
    page.wait_for_function(SETTLED)
    line = look.locator("h2").first.bounding_box()
    row = look.locator("[data-row='look.night_shift']").bounding_box()
    assert line and row
    assert abs(row["x"] - line["x"]) < 1
    assert abs((row["x"] + row["width"]) - (line["x"] + line["width"])) < 1


@pytest.mark.spec("CFG-017.a", "CFG-017.b", "CFG-017.c")
def test_all_settings(world: World) -> None:
    page = world.open("/settings")
    search = page.get_by_role("searchbox", name="Search settings")
    search.fill("minutes")
    expect(page.get_by_text("mail.check_minutes", exact=True)).to_be_visible()
    search.fill("")
    changed = page.get_by_role("button", name=re.compile(r"^Changed only \(\d+\)$"))
    count = int(re.findall(r"\d+", changed.inner_text())[0])
    page.get_by_role("radiogroup", name="Things move when they change").get_by_role(
        "radio", name="Off"
    ).click()
    expect(page.get_by_role("button", name=f"Changed only ({count + 1})")).to_be_visible()
    changed.click()
    page.get_by_role("button", name="Reset Things move when they change").click()
    expect(page.get_by_role("button", name=f"Changed only ({count})")).to_be_visible()
    page.get_by_role("button", name=f"Changed only ({count})").click()
    # Leaving the page would cut off a save that is still on its way.
    with page.expect_response(re.compile("/api/settings/look.motion")):
        page.get_by_role("radiogroup", name="Things move when they change").get_by_role(
            "radio", name="Off"
        ).click()
    page.goto(f"{world.url}/profile")
    motion = page.get_by_role("radiogroup", name="Things move when they change")
    expect(motion.get_by_role("radio", name="Off")).to_be_checked()
    page.goto(f"{world.url}/settings/text")
    expect(page.get_by_role("textbox").first).to_contain_text("look.motion = off")


@pytest.mark.spec("CFG-018.a", "CFG-018.b")
def test_edit_as_text(world: World) -> None:
    page = world.open("/settings/text")
    text = page.get_by_role("textbox").first
    current = text.input_value()
    text.fill(current.replace("mail.check_minutes = 15", "mail.check_minute = 20"))
    expect(page.get_by_text(re.compile("mail.check_minutes"))).not_to_have_count(0)
    save = page.get_by_role("button", name=re.compile("^Save"))
    expect(save).to_be_disabled()
    text.fill(current.replace("mail.check_minutes = 15", "mail.check_minutes = 20"))
    expect(page.get_by_text(re.compile(r"One setting changes|1 setting changes"))).to_be_visible()
    save.click()
    expect(page.get_by_text("Saved. One setting changed.")).to_be_visible()
    assert world.instance.setting_store.get("alex", "mail.check_minutes") == 20


@pytest.mark.spec("UIX-030.a", "UIX-025.b")
def test_large_text_keeps_the_rail_foot_on_screen(world: World) -> None:
    world.instance.setting_store.set("alex", "look.text_size", "large")
    for height in (800, 420):
        page = world.open("/mail", viewport={"width": 1280, "height": height})
        expect(page.locator("html")).to_have_attribute("data-text", "large")
        you = page.locator("aside").get_by_role("button").last
        expect(you).to_be_visible()
        for scrolled in (False, True):
            if scrolled:
                page.mouse.move(640, 300)
                page.mouse.wheel(0, 3000)
                page.wait_for_timeout(200)
            fits = page.evaluate(
                """el => { const r = el.getBoundingClientRect();
                           return r.top >= 0 && r.bottom <= innerHeight; }""",
                you.element_handle(),
            )
            assert fits, f"your menu is off screen at {height}px high, scrolled={scrolled}"


@pytest.mark.spec("LNG-013.c")
def test_a_sorted_mail_goes_by_the_names_of_the_mail_page(world: World) -> None:
    mails = world.instance.mail
    mail = mails.shelf()[0].mail
    triage = mails.view(mail.item_id).triage
    assert triage is not None
    with world.instance.store.session() as session:
        session.save_triage(replace(triage, category=None, review="low confidence"))
    subject = mail.subject
    mails.set_category("alex", mail.item_id, "noise")
    page = world.open("/office/know")
    page.get_by_role("radio", name=re.compile("Rules")).click()
    learned = page.get_by_text(
        re.compile(rf"^I put mail like “{re.escape(subject)}” from .* away\.$")
    )
    expect(learned).to_be_visible()
    page.goto(f"{world.url}/office/logbook")
    change = page.get_by_text(
        f"alex changed the mail “{subject}” from “Not sorted yet” to “Put away”"
    )
    expect(change).to_be_visible()
    expect(page.get_by_text(re.compile("needs review|noise"))).to_have_count(0)
