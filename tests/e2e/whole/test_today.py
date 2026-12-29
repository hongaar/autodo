"""Today, the whole app (redesign-today, BRF-006 to BRF-015, TDO-010, TDO-011)."""

from __future__ import annotations

import re
from datetime import timedelta

import pytest
from playwright.sync_api import Locator, Page, Route, expect

from autodo.core.assistant.links import CONFIRMED
from autodo.core.todos.rules import FOLLOWS_UP
from autodo.ports.jobs import JobStatus
from tests.e2e.whole.conftest import World


def pick_area(page: Page, name: str) -> None:
    page.get_by_role("button", name="Area").click()
    page.get_by_role("menuitemradio", name=name).click()


def cards(page: Page) -> Locator:
    return page.locator("[data-screen=today] [data-card]")


def card(page: Page, title: str) -> Locator:
    return cards(page).filter(has=page.get_by_role("heading", name=title, exact=True))


@pytest.mark.spec("BRF-006.a", "BRF-007.d", "BRF-007.f", "BRF-008.c", "BRF-009.b")
def test_the_headline_and_the_cards_follow_the_area(world: World) -> None:
    page = world.open()
    today = page.locator("[data-screen=today]")
    expect(today).to_have_attribute("data-weather", "rain")
    expect(cards(page)).to_have_count(3)
    more = page.get_by_role("button", name=re.compile(r"^and \d+ more$"))
    hidden = int(re.findall(r"\d+", more.inner_text())[0])
    more.click()
    expect(cards(page)).to_have_count(3 + hidden)
    pick_area(page, "Business")
    expect(card(page, "The dentist bill is due today")).to_have_count(0)
    expect(card(page, "Studio Vos has not paid invoice 2026-031")).to_have_count(1)
    expect(today).not_to_have_attribute("data-weather", "rain")
    pick_area(page, "Household")
    expect(card(page, "Studio Vos has not paid invoice 2026-031")).to_have_count(0)
    expect(today).to_have_attribute("data-weather", "rain")


@pytest.mark.spec("BRF-010.a", "BRF-011.b")
def test_a_question_is_answered_on_its_card(world: World) -> None:
    page = world.open()
    page.get_by_role("button", name=re.compile(r"^and \d+ more$")).click()
    question = card(page, "€240 to Bakker Dakwerken. Home or business?")
    expect(question.get_by_role("button", name="Home", exact=True)).to_be_visible()
    expect(question.get_by_role("button", name="Business", exact=True)).to_be_visible()
    expect(question.get_by_role("button", name=re.compile("^Open"))).to_have_count(0)
    question.get_by_role("button", name="Business", exact=True).click()
    expect(
        page.get_by_role("status").filter(has_text="Business. I'll remember that.")
    ).to_be_visible()
    expect(question).to_have_count(0)
    page.reload()
    expect(card(page, "€240 to Bakker Dakwerken. Home or business?")).to_have_count(0)


@pytest.mark.spec("BRF-010.b", "BRF-012.b")
def test_a_thing_to_do_opens_and_its_draft_goes_to_the_mail_app(world: World) -> None:
    page = world.open()
    pick_area(page, "Business")
    vos = card(page, "Studio Vos has not paid invoice 2026-031")
    expect(vos.get_by_role("button")).to_have_text(
        ["Studio Vos has not paid invoice 2026-031", "I've sent it", "Later"]
    )
    sent: list[str] = []
    page.on("request", lambda r: sent.append(f"{r.method} {r.url}") if r.method != "GET" else None)
    vos.get_by_role("button").first.click()
    opened = page.locator("[data-opened-card]")
    draft = opened.locator("[data-draft]")
    expect(draft).to_be_visible()
    write = opened.get_by_role("link", name="Write it in your mail app")
    expect(write).to_have_attribute("href", re.compile(r"^mailto:sanne@example\.com\?"))
    copy = opened.get_by_role("button", name=re.compile("^Copy")).first
    copy.click()
    expect(copy).to_have_text("Copied")
    assert sent == []


@pytest.mark.spec("BRF-012.a")
def test_an_opened_card_has_its_kind_and_area_and_actions_in_the_bar(world: World) -> None:
    page = world.open()
    title = "Sign the daycare renewal"
    card(page, title).get_by_role("button", name=title, exact=True).click()
    sheet = page.locator("[data-opened]")
    expect(sheet.locator("[data-opened-meta]")).to_have_text("To do · Household")
    sheet.get_by_role("button", name=f"Later: {title}").click()
    expect(sheet.get_by_role("button", name=f"Tomorrow: {title}")).to_be_visible()
    expect(sheet.get_by_role("button", name=f"In three days: {title}")).to_be_visible()
    expect(sheet.get_by_role("button", name=f"Next week: {title}")).to_be_visible()
    expect(sheet.get_by_role("button", name="This isn't for me")).to_have_count(0)
    page.keyboard.press("Escape")
    expect(sheet.get_by_role("button", name=f"Next week: {title}")).to_have_count(0)
    expect(sheet).to_be_visible()
    page.keyboard.press("Escape")
    expect(sheet).to_have_count(0)


@pytest.mark.spec("BRF-026.a", "TDO-015.d")
def test_a_step_opens_the_site_its_mail_names(world: World) -> None:
    page = world.open()
    card(page, "Sign the daycare renewal").get_by_role("button").first.click()
    step = page.locator("[data-how] li").first
    link = step.get_by_role("link", name="Open portal.dekleinebeer.example")
    expect(link).to_have_attribute("href", "https://portal.dekleinebeer.example")
    expect(link).to_have_attribute("target", "_blank")
    expect(step.locator("[data-came-from]")).to_have_count(0)


@pytest.mark.spec("BRF-010.c")
def test_next_week_without_a_mouse(world: World) -> None:
    page = world.open()
    title = "Sign the daycare renewal"
    page.get_by_role("button", name=f"Later: {title}").focus()
    page.keyboard.press("Enter")
    tomorrow = page.get_by_role("button", name=f"Tomorrow: {title}")
    three = page.get_by_role("button", name=f"In three days: {title}")
    next_week = page.get_by_role("button", name=f"Next week: {title}")
    expect(next_week).to_be_visible()
    page.keyboard.press("Tab")
    expect(tomorrow).to_be_focused()
    page.keyboard.press("Tab")
    expect(three).to_be_focused()
    page.keyboard.press("Tab")
    expect(next_week).to_be_focused()


@pytest.mark.spec("BRF-010.e")
def test_later_on_a_touch_screen(world: World) -> None:
    page = world.open(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    title = "Sign the daycare renewal"
    page.get_by_role("button", name=f"Later: {title}").tap()
    tomorrow = page.get_by_role("button", name=f"Tomorrow: {title}")
    expect(tomorrow).to_be_visible()
    page.wait_for_timeout(1000)  # the old button put the card off right after the tap
    expect(tomorrow).to_be_visible()
    expect(page.get_by_role("button", name=f"Next week: {title}")).to_be_visible()
    expect(card(page, title)).to_have_count(1)
    tomorrow.tap()
    expect(page.get_by_role("status").filter(has_text="Later")).to_be_visible()
    expect(card(page, title)).to_have_count(0)


@pytest.mark.spec("BRF-010.e")
def test_later_in_a_phone_sheet_stays_on_the_screen(world: World) -> None:
    page = world.open(viewport={"width": 360, "height": 740}, has_touch=True, is_mobile=True)
    title = "The dentist bill is due today"
    card(page, title).get_by_role("button").first.tap()
    sheet = page.locator("[data-opened]")
    sheet.get_by_role("button", name=f"Later: {title}").tap()
    choices = sheet.locator("[data-pop]")
    expect(choices).to_be_visible()
    page.wait_for_function("() => document.getAnimations().every((a) => a.playState !== 'running')")
    box = choices.bounding_box()
    assert box is not None and box["x"] >= 0 and box["x"] + box["width"] <= 360
    words, paper = choices.get_by_role("button").first.evaluate(
        "(b) => [getComputedStyle(b).color, getComputedStyle(b).backgroundColor]"
    )
    assert (words, paper) == ("rgb(31, 45, 186)", "rgb(255, 246, 247)")


@pytest.mark.spec("BRF-011.a", "BRF-012.a")
def test_a_bill_card_opened_paid_and_undone(world: World) -> None:
    page = world.open()
    title = "The dentist bill is due today"
    card(page, title).get_by_role("button").first.click()
    opened = page.get_by_role("region", name=title)
    expect(opened.get_by_role("heading", name=title)).to_be_visible()
    expect(opened.get_by_role("button", name="Copy: Account")).to_be_visible()
    expect(
        opened.get_by_role("link", name="Tandartspraktijk Linde, bill 2026-1187")
    ).to_have_attribute("href", re.compile(r"/papers\?paper=\d+$"))
    opened.get_by_role("button", name="I've paid it").click()
    paid = page.get_by_role("status").filter(has_text="Paid")
    expect(paid).to_be_visible()
    expect(card(page, title)).to_have_count(0)
    paid.get_by_role("button", name="Undo").click()
    expect(card(page, title)).to_have_count(1)


@pytest.mark.spec("BRF-011.c", "TDO-010.a")
def test_put_off_until_tomorrow(world: World) -> None:
    page = world.open()
    title = "Sign the daycare renewal"
    page.get_by_role("button", name=f"Later: {title}").click()
    page.get_by_role("button", name=f"Tomorrow: {title}").click()
    expect(page.get_by_role("status").filter(has_text="Later")).to_be_visible()
    expect(card(page, title)).to_have_count(0)
    now = world.now()
    world.move_to(now.replace(hour=8, minute=0) + timedelta(days=1))
    page = world.open()  # the session ran out overnight
    more = page.get_by_role("button", name=re.compile(r"^and \d+ more$"))
    expect(cards(page).first).to_be_visible()
    if more.count():
        more.click()
    expect(card(page, title)).to_have_count(1)


@pytest.mark.spec("BRF-029.a")
def test_no_more_todos_from_a_sender_on_the_card(world: World) -> None:
    page = world.open()
    title = "Sign the daycare renewal"
    card(page, title).get_by_role("button", name=title, exact=True).click()
    opened = page.get_by_role("region", name=title)
    expect(opened.get_by_role("heading", name="How to do it")).to_be_visible()
    opened.get_by_role("button", name="Improve this").click()
    opened.get_by_role("button", name=re.compile("^No more todos from this sender")).click()
    line = opened.get_by_role("status").filter(has_text="No more todos from")
    expect(line).to_be_visible()
    scope = world.instance.scopes.default_area().id
    lines = world.instance.tuning.lines(scope, "mail.extract_actions")
    assert [r.text for r in lines] == [
        "Mail from info@dekleinebeer.example needs no todo: return no todos for it."
    ]
    line.get_by_role("button", name="Undo").click()
    expect(line).to_have_count(0)
    assert world.instance.tuning.lines(scope, "mail.extract_actions") == []


@pytest.mark.spec("BRF-011.e", "BRF-029.b")
def test_dont_make_todos_like_this(world: World) -> None:
    page = world.open()
    title = "Sign the daycare renewal"
    card(page, title).get_by_role("button", name=title, exact=True).click()
    opened = page.get_by_role("region", name=title)
    improve = opened.locator("[data-sheet-foot]")
    expect(improve.get_by_role("button", name="Improve this")).to_be_visible()
    expect(
        opened.get_by_role("button", name=re.compile("^Don't make todos like this"))
    ).to_have_count(0)
    expect(opened.get_by_role("button", name="This isn't for me")).to_have_count(0)
    improve.get_by_role("button", name="Improve this").click()
    opened.locator("[data-change]").get_by_role(
        "button", name=re.compile("^Don't make todos like this")
    ).click()
    dropped = page.get_by_role("status").filter(has_text="Mail like this gets no todo next time.")
    expect(dropped).to_be_visible()
    expect(dropped.get_by_role("button", name="Undo")).to_be_visible()
    expect(card(page, title)).to_have_count(0)


@pytest.mark.spec("BRF-010.f")
@pytest.mark.parametrize("phone", [False, True])
def test_a_press_anywhere_on_a_todo_card_opens_it(world: World, phone: bool) -> None:
    page = world.open()
    if phone:
        page.set_viewport_size({"width": 375, "height": 800})
    title = "Sign the daycare renewal"
    todo = card(page, title)
    opened = page.locator("[data-opened-card]")
    page.wait_for_function("document.getAnimations().every((a) => a.playState !== 'running')")
    box = todo.bounding_box()
    assert box
    # On the caret, right of the buttons, and just above the bottom edge.
    for at in ((box["width"] - 26, box["height"] / 2), (box["width"] - 60, box["height"] - 6)):
        todo.click(position={"x": at[0], "y": at[1]})
        expect(opened).to_be_visible()
        page.keyboard.press("Escape")
        expect(opened).to_have_count(0)
    todo.get_by_role("button", name=f"Later: {title}").click()
    expect(todo.get_by_role("button", name="Tomorrow")).to_be_visible()
    expect(opened).to_have_count(0)
    page.keyboard.press("Escape")
    todo.get_by_role("button", name=title, exact=True).focus()
    page.keyboard.press("Enter")
    expect(opened).to_be_visible()


@pytest.mark.parametrize("path", ["/", "/calendar", "/mail"])
def test_the_find_field_lines_up_with_your_picture(world: World, path: str) -> None:
    page = world.open(path, viewport={"width": 390, "height": 844})
    top = page.locator("[data-phone-top]")
    field = top.locator("[data-find-field]").bounding_box()
    picture = top.locator("[data-avatar]").bounding_box()
    assert field and picture
    assert (field["y"], field["height"]) == (picture["y"], picture["height"])


@pytest.mark.spec("BRF-030.b")
@pytest.mark.parametrize("phone", [False, True])
def test_not_needed(world: World, phone: bool) -> None:
    world.instance.todos.add("alex", world.area("Household"), "Water the plants")
    page = world.open()
    if phone:
        page.set_viewport_size({"width": 375, "height": 800})
    more = page.get_by_role("button", name=re.compile(r"^and \d+ more$"))
    expect(cards(page).first).to_be_visible()
    if more.count():
        more.click()
    card(page, "Water the plants").get_by_role(
        "button", name="Water the plants", exact=True
    ).click()
    opened = page.get_by_role("region", name="Water the plants")
    expect(opened.get_by_role("button", name="Improve this")).to_have_count(0)
    expect(
        opened.get_by_role("button", name=re.compile("^Don't make todos like this"))
    ).to_have_count(0)
    expect(opened.get_by_role("button", name="This isn't for me")).to_have_count(0)
    done = opened.get_by_role("button", name="It's done")
    skip = opened.get_by_role("button", name="Not needed")
    later = opened.get_by_role("button", name="Later: Water the plants")
    page.wait_for_function("document.getAnimations().every((a) => a.playState !== 'running')")
    boxes = [b.bounding_box() for b in (done, skip, later)]
    tops = [round(b["y"]) for b in boxes if b]
    assert tops[1] == tops[2] and (tops[0] < tops[1] if phone else tops[0] == tops[1])
    skip.click()
    dropped = page.get_by_role("status").filter(has_text="Not needed: Water the plants.")
    expect(dropped.get_by_role("button", name="Undo")).to_be_visible()
    expect(card(page, "Water the plants")).to_have_count(0)


@pytest.mark.spec("BRF-013.a", "BRF-014.a")
def test_the_outlook_and_put_away(world: World) -> None:
    home = world.area("Household")
    day = world.now().date()
    todos = world.instance.todos
    renew = todos.add("alex", home, "Renew the passport", str(day + timedelta(days=11)), lead=3)
    by = world.instance.attribution("user:alex")
    with world.instance.store.session() as session:
        paper = next(i for i in session.items("document") if i.deleted_at is None)
        session.add_link(renew, paper.id, FOLLOWS_UP, 1000, CONFIRMED, by)
    todos.add("alex", home, "File the tax return", str(day + timedelta(days=60)), lead=3)
    page = world.open()
    outlook = page.locator("[data-outlook]")
    expect(outlook).to_contain_text("Renew the passport on")
    expect(outlook.get_by_role("link", name="Renew the passport")).to_have_attribute(
        "href", f"/papers?paper={paper.id}"
    )
    expect(outlook).not_to_contain_text("File the tax return")
    put_away = page.locator("[data-put-away]")
    papers = put_away.get_by_role("link", name="one paper")
    expect(papers).to_have_attribute("href", "/receipt?place=papers")
    papers.click()
    expect(page).to_have_url(re.compile(r"/receipt\?place=papers$"))


@pytest.mark.spec("BRF-007.e", "BRF-009.a", "BRF-015.a")
def test_fog_comes_first_with_its_fix(world: World) -> None:
    world.refusing_mailbox("alex@example.com", timedelta(minutes=46))
    page = world.open()
    expect(page.locator("[data-screen=today]")).to_have_attribute("data-weather", "fog")
    first = cards(page).first
    expect(first).to_have_attribute("data-kind", "problem")
    expect(first).to_contain_text("alex@example.com")
    expect(first.get_by_role("link", name="Open Connections")).to_have_attribute(
        "href", "/office/connections"
    )
    expect(first.get_by_role("button", name=re.compile("^Later"))).to_have_count(0)


@pytest.mark.spec("BRF-015.a")
def test_a_failed_job_is_one_plain_sentence(world: World) -> None:
    world.job("paper-copy", JobStatus.FAILED, "internal error: OperationalError: no such table")
    page = world.open()
    problem = cards(page).first
    expect(problem).to_have_attribute("data-kind", "problem")
    expect(problem.get_by_role("heading")).to_have_text(
        "I couldn't copy your papers to your own folder."
    )
    expect(problem).not_to_contain_text("OperationalError")


@pytest.mark.spec("BRF-016.b")
def test_checking_again_shows_it_is_busy(world: World) -> None:
    world.refusing_mailbox("alex@example.com", timedelta(minutes=46))
    page = world.open()
    held: list[Route] = []
    page.route("**/api/today/cards/*/done", lambda route: held.append(route))
    problem = cards(page).first
    problem.get_by_role("button", name="Check again").click()
    busy = problem.get_by_role("button", name="Checking…")
    expect(busy).to_be_disabled()
    expect(busy).to_have_attribute("aria-busy", "true")
    # After a moment, the small scribble follows its words (guidelines, buttons).
    expect(busy.locator("[data-busy-mark]")).to_be_visible()
    assert len(held) == 1
    held[0].continue_()
    expect(problem.get_by_role("button", name="Check again")).to_be_enabled()
    assert len(held) == 1


@pytest.mark.spec("UIX-037.a")
def test_done_later_and_undo_show_at_once(world: World) -> None:
    page = world.open()
    held: list[Route] = []
    page.route(
        re.compile(r"/api/today/cards/[^/]+/(done|later|undo)"), lambda route: held.append(route)
    )

    def shows(button: Locator) -> None:
        expect(button).to_be_disabled()
        expect(button).to_have_attribute("aria-busy", "true")
        expect(button).to_have_css("opacity", "0.6")
        held.pop().continue_()

    todo = cards(page).filter(has=page.get_by_role("button", name="I've paid it")).first
    todo.get_by_role("button", name="I've paid it").click()
    shows(todo.get_by_role("button", name="I've paid it"))
    undo = page.get_by_role("button", name="Undo")
    undo.click()
    shows(undo)
    expect(undo).to_have_count(0)
    todo.get_by_role("button", name=re.compile("^Later")).click()
    todo.get_by_role("button", name=re.compile("^Tomorrow")).click()
    shows(todo.get_by_role("button", name=re.compile("^Later")))
    expect(page.get_by_role("button", name="Undo")).to_be_visible()


@pytest.mark.spec("BRF-015.b")
def test_checking_a_problem_again(world: World) -> None:
    """The mail server is a local double: Check again asks it, and it answers as told."""
    world.refusing_mailbox("alex@example.com", timedelta(minutes=46))
    accepts = [False]
    mail = world.instance.mail

    def test_connection(_by: str, connection: int) -> None:
        with world.instance.store.session() as session:
            state = "reachable" if accepts[0] else "login failed"
            session.record_mail_sweep(connection, world.now(), state, None)

    mail.test_connection = test_connection  # type: ignore[method-assign]
    page = world.open()
    problem = cards(page).first
    expect(problem).to_have_attribute("data-kind", "problem")
    problem.get_by_role("button", name="Check again").click()
    expect(problem.get_by_role("status")).to_have_text(re.compile("It still fails"))
    accepts[0] = True
    problem.get_by_role("button", name="Check again").click()
    expect(page.get_by_role("status").filter(has_text="Fixed")).to_be_visible()
    expect(page.locator("[data-card][data-kind=problem]")).to_have_count(0)


@pytest.mark.spec("BRF-007.a", "BRF-009.c")
def test_an_area_where_nothing_waits(world: World) -> None:
    world.instance.scopes.add_scope("alex", "Holiday")
    page = world.open()
    pick_area(page, "Holiday")
    expect(page.locator("[data-screen=today]")).to_have_attribute("data-weather", "clear")
    said = page.get_by_text(re.compile("[Nn]othing (is waiting|needs you)"))
    expect(said).to_have_text("Nothing is waiting, and nothing is due this week.")
    expect(cards(page)).to_have_count(0)


@pytest.mark.spec("TDO-010.b")
def test_next_week_and_undone(world: World) -> None:
    page = world.open()
    title = "Sign the daycare renewal"
    page.get_by_role("button", name=f"Later: {title}").click()
    page.get_by_role("button", name=f"Next week: {title}").click()
    later = page.get_by_role("status").filter(has_text="Later")
    expect(later).to_be_visible()
    expect(card(page, title)).to_have_count(0)
    later.get_by_role("button", name="Undo").click()
    expect(card(page, title)).to_have_count(1)


@pytest.mark.spec("BRF-013.b")
def test_the_vat_return_in_the_outlook(world: World) -> None:
    world.move_to(world.now().replace(day=20))
    page = world.open()
    pick_area(page, "Business")
    vat = page.locator("[data-outlook-item=vat]")
    expect(vat).to_contain_text("The VAT return of Business")
    expect(vat).to_contain_text("December 31, with €")
    expect(vat.get_by_role("link", name="VAT return")).to_have_attribute("href", "/money")
