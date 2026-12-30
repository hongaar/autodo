"""Mail, Papers, Money and Find, the whole app (redesign-mail, redesign-papers, redesign-money,
redesign-find-or-ask): what each shows of the world, and how they lead into each other."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, Route, expect

from tests.e2e.test_app import SETTLED
from tests.e2e.whole.conftest import PHONE, WIDE, World
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tools.world.parts.mail import shop_mail
from tools.world.parts.money import file_paper


def find(world: World, query: str) -> Page:
    """Open Find with ``query`` (logging in drops the query, so it is opened after)."""
    page = world.open("/find")
    page.goto(f"{world.url}/find?{query}")
    return page


def pick_area(page: Page, name: str) -> None:
    page.get_by_role("button", name="Area").click()
    page.get_by_role("menuitemradio", name=name).click()


# ── Mail ─────────────────────────────────────────────────────────────────────────
@pytest.mark.spec("MTR-021.a", "MTR-021.b", "MTR-020.b")
def test_mail_in_its_folders_and_in_one_area(world: World) -> None:
    page = world.open("/mail")
    state = page.locator("[data-mail-state]")
    expect(state).to_have_text(re.compile(r"^4 mails need you\. 2 are for reading"))
    needs = page.get_by_role("list", name="Needs you")
    expect(needs.get_by_role("listitem")).to_have_count(4)
    page.get_by_role("radio", name=re.compile("^Put away")).click()
    expect(page.get_by_role("link", name=re.compile("^Eneco"))).to_be_visible()
    pick_area(page, "Business")
    page.get_by_role("radio", name=re.compile("^Needs you")).click()
    expect(state).to_have_text(re.compile(r"^One mail needs you|^1 mail needs you"))
    expect(page.get_by_role("list", name="Needs you").get_by_role("listitem")).to_have_count(1)


@pytest.mark.spec("MTR-022.a", "MTR-023.b", "MTR-058.b")
def test_a_mail_opened_with_its_card_and_its_paper(world: World) -> None:
    page = world.open("/mail")
    page.get_by_role("link", name=re.compile("^De Kleine Beer")).click()
    opened = page.get_by_role("region", name="Renewal 2027")
    expect(opened).to_contain_text("The daycare contract for 2027 is ready to sign.")
    expect(opened.get_by_role("region", name="To do")).to_contain_text("Sign the daycare renewal")
    paper = opened.get_by_role("link", name=re.compile("^Renewal-2027.pdf"))
    expect(paper).to_have_attribute("href", re.compile(r"/papers\?paper=\d+$"))
    opened.get_by_role("button", name="What happened").click()
    expect(opened).to_contain_text("under Needs you. It is from De Kleine Beer")
    expect(
        opened.get_by_role("link", name=re.compile("Answer in your mail app"))
    ).to_have_attribute(
        "href", re.compile(r"^mailto:info@dekleinebeer\.example\?subject=Re%3A%20Renewal%202027")
    )
    expect(opened.get_by_role("button", name="Put it away")).to_have_count(0)
    expect(opened).to_contain_text("I put it away when its todos are done.")
    paper.click()
    expect(page.get_by_role("region", name="De Kleine Beer, renewal 2027")).to_be_visible()


@pytest.mark.spec("MTR-033.e", "MTR-033.f")
@pytest.mark.parametrize("press", ["done", "dropped"])
def test_one_to_do_section_after_its_todo_is_closed(world: World, press: str) -> None:
    page = world.open("/mail")
    page.get_by_role("link", name=re.compile("^De Kleine Beer")).click()
    mail = page.get_by_role("region", name="Renewal 2027")
    todos = mail.get_by_role("region", name="To do")
    if press == "done":
        todos.get_by_role("button", name=re.compile("I've signed it|It's done")).click()
    else:
        todos.get_by_role("button", name="Sign the daycare renewal", exact=True).click()
        page.get_by_role("button", name="Improve this").click()
        page.get_by_role("button", name=re.compile("^Don't make todos like this")).click()
    expect(todos.get_by_role("status").get_by_role("button", name="Undo")).to_be_visible()
    # The answer that follows the press is in: the mail no longer waits for its todos.
    expect(mail).not_to_contain_text("I put it away when its todos are done.")
    expect(todos).to_have_count(1)
    make = mail.get_by_role("button", name="Make a todo from this")
    expect(make).to_have_count(0)
    page.reload()
    expect(mail.get_by_role("region", name="The mail")).to_be_visible()
    expect(make).to_have_count(0 if press == "done" else 1)


@pytest.mark.spec("MTR-024.b", "MTR-030.a")
def test_from_a_mail_to_its_todo(world: World) -> None:
    page = world.open("/mail")
    page.get_by_role("link", name=re.compile("^De Kleine Beer")).click()
    mail = page.get_by_role("region", name="Renewal 2027")
    expect(mail.get_by_role("link", name="Go to todo")).to_have_count(0)
    todo = mail.get_by_role("region", name="To do")
    todo.get_by_role("button", name="Sign the daycare renewal", exact=True).click()
    opened = page.get_by_role("region", name="Sign the daycare renewal")
    expect(opened.locator("[data-opened-card]")).to_be_visible()
    expect(opened.get_by_role("region", name="How to do it")).to_be_visible()
    expect(page).to_have_url(re.compile(r"/mail/\d+$"))
    opened.get_by_role("button", name="Back to the mail").click()
    mail = page.get_by_role("region", name="Renewal 2027")
    mail.get_by_role("region", name="To do").get_by_role("button", name="I've signed it").click()
    expect(mail.get_by_role("status").filter(has_text="Sign the daycare renewal")).to_be_visible()


@pytest.mark.spec("UIX-037.b")
def test_a_todo_in_a_sheet_stays_until_its_press_is_done(world: World) -> None:
    page = world.open("/mail")
    held: list[Route] = []
    page.route("**/api/today/cards/*/done", lambda route: held.append(route))
    page.get_by_role("link", name=re.compile("^De Kleine Beer")).click()
    mail = page.get_by_role("region", name="Renewal 2027")
    todo = mail.get_by_role("region", name="To do")
    todo.get_by_role("button", name="Sign the daycare renewal", exact=True).click()
    opened = page.get_by_role("region", name="Sign the daycare renewal")
    done = opened.get_by_role("button", name="I've signed it")
    done.click()
    expect(done).to_be_disabled()
    expect(done).to_have_attribute("aria-busy", "true")
    expect(opened).to_be_visible()
    held.pop().continue_()
    expect(mail.get_by_role("status").filter(has_text="Sign the daycare renewal")).to_be_visible()


@pytest.mark.spec("MTR-023.a")
def test_put_away_and_back(world: World) -> None:
    page = world.open("/mail")
    page.get_by_role("radio", name=re.compile("^For reading")).click()
    page.get_by_text(re.compile("The museum trip is on 17 December")).click()
    opened = page.get_by_role("region", name="Weekly letter, group 5")
    opened.get_by_role("button", name="Put it away").click()
    line = page.get_by_role("status").filter(has_text="Weekly letter, group 5")
    expect(line).to_be_visible()
    expect(page.get_by_text(re.compile("The museum trip"))).to_have_count(0)
    line.get_by_role("button", name="Undo").click()
    expect(page.get_by_text(re.compile("The museum trip"))).to_be_visible()


@pytest.mark.spec("MTR-044.b")
def test_always_put_mail_like_this_away(world: World) -> None:
    page = world.open("/mail")
    page.get_by_role("radio", name=re.compile("^For reading")).click()
    page.get_by_text(re.compile("The museum trip is on 17 December")).click()
    page.get_by_role("button", name="Always put mail like this away").click()
    line = page.get_by_role("status").filter(has_text="Put away. I'll put mail like it away too.")
    expect(line).to_be_visible()
    expect(page.get_by_text(re.compile("The museum trip"))).to_have_count(0)
    page.get_by_role("radio", name=re.compile("^Put away")).click()
    expect(page.get_by_role("link", name="Show them", exact=True)).to_be_visible()
    expect(page.get_by_text(re.compile("The museum trip"))).to_have_count(0)
    line.get_by_role("button", name="Undo").click()
    page.get_by_role("radio", name=re.compile("^For reading")).click()
    expect(page.get_by_text(re.compile("The museum trip"))).to_be_visible()


@pytest.mark.spec("MTR-039.c")
def test_a_mail_you_sent_waits_for_an_answer(world: World) -> None:
    page = world.open("/mail")
    state = page.locator("[data-mail-state]")
    expect(state).to_contain_text("2 mails you sent wait for an answer.")
    page.get_by_role("radio", name=re.compile("^Waiting")).click()
    waiting = page.get_by_role("list", name="Waiting")
    expect(waiting.get_by_role("listitem")).to_have_count(2)
    waiting.get_by_role("link", name=re.compile("^You, to Gemeente")).click()
    opened = page.get_by_role("region", name="Parking permit for the new car")
    question = opened.get_by_role("region", name="A question for you")
    expect(question).to_contain_text("Waiting for an answer")
    question.get_by_role("button", name="They answered").click()
    line = opened.get_by_role("status").filter(has_text="Put away. I stopped waiting.")
    expect(line).to_be_visible()
    expect(state).to_contain_text("1 mail you sent waits for an answer.")
    line.get_by_role("button", name="Undo").click()
    expect(state).to_contain_text("2 mails you sent wait for an answer.")


@pytest.mark.spec("MTR-027.a")
def test_a_shops_mail_reads_well(world: World) -> None:
    item = shop_mail(world.instance)
    for viewport in (PHONE, WIDE):
        page = world.open(f"/mail/{item}", viewport=viewport)
        opened = page.get_by_role("region", name="Your parcel is on its way")
        expect(opened.get_by_role("link", name="track your parcel")).to_have_attribute(
            "href", re.compile(r"^https://shop\.example/gp/r\.html\?")
        )
        expect(opened.get_by_role("link", name="track your parcel")).to_have_attribute(
            "target", "_blank"
        )
        expect(opened.get_by_role("link", name="Your orders")).to_have_attribute(
            "title", "shop.example"
        )
        expect(opened).not_to_contain_text("In short")
        expect(opened).not_to_contain_text("https://")
        expect(opened.locator("[data-mail-pair]").first).to_contain_text("Arriving")
        expect(opened.locator("[data-mail-pair]").first).to_contain_text("Tuesday 15 December")
        expect(opened.get_by_role("link", name="Open in Proton Mail")).to_have_attribute(
            "href", re.compile(r"^https://mail\.proton\.me/u/0/all-mail#begin=\d+&end=\d+$")
        )
        sideways = opened.evaluate(
            "el => [el, ...el.querySelectorAll('*')].some(e => e.scrollWidth > e.clientWidth + 1"
            " && getComputedStyle(e).overflowX !== 'visible')"
        )
        assert not sideways


# ── Papers ───────────────────────────────────────────────────────────────────────
@pytest.mark.spec("ARC-017.a", "ARC-017.b", "ARC-018.a", "ARC-019.a")
def test_the_shelf_by_year_and_just_in(world: World) -> None:
    page = world.open("/papers")
    bills = page.get_by_role("link", name=re.compile(r"^Bills \d+$"))
    expect(bills).to_have_count(1)
    just_in = page.get_by_role("heading", name="Just in").locator("xpath=following-sibling::ul[1]")
    expect(just_in.get_by_role("listitem")).to_have_count(5)
    page.get_by_role("radio", name="2025").click()
    expect(page.get_by_role("link", name=re.compile(r"^Tax 1$"))).to_be_visible()
    page.get_by_role("radio", name="2026").click()
    bills.click()
    page.locator('[data-folder="bills/energy"]').click()
    expect(page.locator("[data-back]")).to_contain_text("Bills")


@pytest.mark.spec("ARC-021.a", "ACT-015.d")
def test_a_paper_opened_and_corrected(world: World) -> None:
    page = world.open("/papers")
    page.locator('[data-folder="bills"]').click()
    page.locator('[data-folder="bills/energy"]').click()
    page.get_by_role("button", name="Eneco, bill for November").click()
    opened = page.get_by_role("region", name="Eneco, bill for November")
    expect(opened).to_contain_text("142.10")
    expect(opened.get_by_role("link", name="Your bill for November")).to_be_visible()
    opened.get_by_role("button", name="What happened").click()
    first = opened.locator("[data-step]").last
    expect(first).to_contain_text("You added it to your papers, in the area Household.")
    expect(first).to_contain_text("It went in the folder “Bills / Energy”.")
    expect(first).to_contain_text("It is matched to the direct debit")
    opened.get_by_role("button", name="Correct: Amount").click()
    field = opened.get_by_role("textbox", name="The right amount")
    field.fill("124.10")
    field.press("Enter")
    expect(opened).to_contain_text("124.10")


@pytest.mark.spec("ARC-025.a")
def test_a_paper_moved_into_a_new_folder(world: World) -> None:
    page = world.open("/papers/folders/bills/energy")
    page.get_by_role("button", name="Eneco, bill for November").click()
    opened = page.get_by_role("region", name="Eneco, bill for November")
    opened.get_by_role("button", name="Improve this").click()
    opened.get_by_role("button", name="Move to another folder").click()
    picker = opened.get_by_role("group", name="Move to another folder")
    expect(picker.locator('[data-move-folder="Bills"]')).to_contain_text("Now here")
    picker.locator('[data-move-folder="Bills"]').click()
    picker.get_by_role("button", name="New folder in Bills").click()
    picker.get_by_placeholder("A name").fill("Water")
    picker.get_by_role("button", name="Move to Bills, Water").click()
    expect(opened.get_by_role("status")).to_contain_text("Moved to Bills, Water.")
    opened.get_by_role("button", name="What happened").click()
    steps = opened.locator("[data-step]")
    expect(steps.first).to_contain_text("moved it to the folder “Bills / Water”.")
    opened.get_by_role("button", name="Undo").click()
    expect(steps.first).to_contain_text("moved it to the folder “Bills / Energy”.")


@pytest.mark.spec("ARC-025.b")
def test_a_paper_removed_and_put_back(world: World) -> None:
    page = world.open("/papers/folders/school")
    page.get_by_role("button", name="De Regenboog, trip form").click()
    opened = page.get_by_role("region", name="De Regenboog, trip form")
    opened.get_by_role("button", name="Improve this").click()
    opened.get_by_role("button", name="Remove").click()
    note = page.get_by_role("status").filter(has_text="Removed De Regenboog, trip form.")
    expect(note).to_be_visible()
    expect(page.get_by_role("button", name="De Regenboog, trip form")).to_have_count(0)
    note.get_by_role("button", name="Undo").click()
    expect(page.get_by_role("button", name="De Regenboog, trip form")).to_be_visible()


@pytest.mark.spec("ARC-025.c")
def test_a_bill_says_until_when_it_is_kept(world: World) -> None:
    page = world.open("/papers/folders/bills/energy")
    page.get_by_role("button", name="Eneco, bill for November").click()
    opened = page.get_by_role("region", name="Eneco, bill for November")
    opened.get_by_role("button", name="Improve this").click()
    expect(opened.locator("[data-kept]")).to_contain_text("Kept until December 31, 2033")
    expect(opened.get_by_role("button", name="Remove")).to_have_count(0)


@pytest.mark.spec("ARC-027.b")
def test_a_paper_moved_to_another_area(world: World) -> None:
    page = world.open("/papers/folders/bills/health")
    page.get_by_role("button", name="Tandartspraktijk Linde, bill 2026-1187").click()
    opened = page.get_by_role("region", name="Tandartspraktijk Linde, bill 2026-1187")
    opened.get_by_role("button", name="Improve this").click()
    move = opened.get_by_role("button", name="Move to another area")
    expect(move).to_contain_text("It goes to the same folder there.")
    move.click()
    areas = opened.get_by_role("group", name="Move to another area")
    expect(areas.get_by_role("button", name="Household")).to_have_count(0)
    areas.get_by_role("button", name="Business").click()
    expect(opened.get_by_role("status")).to_contain_text("Moved to Business, Bills, Health.")
    opened.get_by_role("button", name="Undo").click()
    expect(opened.get_by_role("button", name="Move to another folder")).to_be_visible()
    move.click()
    areas.get_by_role("button", name="Business").click()
    opened.get_by_role("button", name="Move to another folder").click()
    folders = opened.get_by_role("group", name="Move to another folder")
    folders.locator('[data-move-folder="Receipts"]').click()
    folders.get_by_role("radio", name="Costs").click()
    folders.get_by_role("button", name="Move to Receipts, Costs").click()
    expect(opened.get_by_role("status")).to_contain_text("Moved to Receipts, Costs.")
    opened.get_by_role("button", name="What happened").click()
    steps = opened.locator("[data-step]")
    expect(steps.first).to_contain_text("moved it to the folder “Receipts / Costs”.")
    area = "moved it from the area Household to the area Business."
    expect(steps.filter(has_text=area).first).to_be_visible()
    opened.get_by_role("button", name="Undo").click()
    expect(steps.first).to_contain_text("moved it to the folder “Bills / Health”.")


UNDER_THE_BAR = """() => {
  const bar = document.querySelector("[data-phone-bar]");
  const box = bar.getBoundingClientRect();
  const over = new Set();
  for (let y = box.top + 30; y < box.bottom; y += 12)
    for (let x = 30; x < box.right - 30; x += 12) {
      const top = document.elementFromPoint(x, y);
      if (top && !bar.contains(top)) over.add(top.outerHTML.slice(0, 120));
    }
  return [...over];
}"""


@pytest.mark.parametrize("at", ["/", "/calendar", "/mail", "/papers", "/money"])
def test_nothing_shows_through_the_phone_bar(world: World, at: str) -> None:
    page = world.open(at, viewport={"width": 390, "height": 500})
    expect(page.locator("[data-phone-bar]")).to_be_visible()
    if at == "/mail":  # its cards have a button that lies on them
        page.get_by_role("radio", name=re.compile("For reading")).click()
        expect(page.locator("[data-row-away]").first).to_be_visible()
    page.wait_for_load_state("networkidle")
    page.wait_for_function(SETTLED)
    height = page.evaluate("() => document.documentElement.scrollHeight - window.innerHeight")
    for y in range(0, height + 25, 25):
        page.evaluate("(y) => window.scrollTo(0, y)", y)
        assert page.evaluate(UNDER_THE_BAR) == [], f"scrolled {y}px"


@pytest.mark.spec("ARC-022.b")
@pytest.mark.parametrize("width", [360, 390, 768, 1280])
def test_folders_are_equally_high_and_readable(world: World, width: int) -> None:
    page = world.open("/papers", viewport={"width": width, "height": 844})
    tiles = page.locator("[data-folder]")
    expect(tiles.first).to_be_visible()
    # Names as an area in Dutch has them, one far too long.
    names = [
        "Bankzaken en overzichten",
        "Correspondentie",
        "Verzekeringen en polissen",
        "Garantie en handleidingen van alle apparaten in en om het huis",
    ]
    tiles.evaluate_all(
        "(all, names) => all.forEach((e, i) => {"
        " e.firstElementChild.lang = 'nl';"
        " if (names[i]) e.firstElementChild.textContent = names[i]; })",
        names,
    )
    # The tiles are dealt one after another; they are measured once they lie still.
    page.wait_for_function(SETTLED)
    boxes = [box for tile in tiles.all() if (box := tile.bounding_box())]
    assert len(boxes) == tiles.count() > len({round(b["y"]) for b in boxes}) > 1
    assert len({round(b["height"]) for b in boxes}) == 1, boxes
    lines = tiles.locator("span:first-child").evaluate_all(
        "all => all.map(e =>"
        " Math.round(e.offsetHeight / parseFloat(getComputedStyle(e).lineHeight)))"
    )
    assert lines[1] == 1, "Correspondentie stays whole"
    assert max(lines) <= 3


@pytest.mark.spec("ARC-029.a")
def test_an_inbox_folder_file_answered_on_papers(world: World) -> None:
    page = world.open("/papers")
    summary = page.locator("[data-summary]")
    expect(summary).to_contain_text("3 files from your Inbox folder need a look.")
    looks = page.get_by_role("region", name="From your Inbox folder")
    row = looks.locator("[data-look]").filter(has_text="Scan assessment 2024.pdf")
    expect(row).to_contain_text("Is it for Household?")
    expect(row.get_by_role("button", name="Yes, Household")).to_be_visible()
    expect(looks.locator("[data-look]").filter(has_text="Statement Q4.xml")).to_contain_text(
        "I couldn't add it to Money."
    )
    row.get_by_role("button", name="Move to another area").click()
    row.get_by_role("group", name="Move it to").get_by_role("button", name="Business").click()
    line = looks.get_by_role("status").filter(has_text="Moved Scan assessment 2024.pdf to Business")
    expect(line).to_be_visible()
    expect(summary).to_contain_text("2 files from your Inbox folder need a look.")
    line.get_by_role("button", name="Undo").click()
    expect(summary).to_contain_text("3 files from your Inbox folder need a look.")


@pytest.mark.spec("MTR-029.a")
def test_a_mail_moved_to_another_area(world: World) -> None:
    page = world.open("/mail")
    page.get_by_role("radio", name=re.compile("^Put away")).click()
    page.get_by_role("link", name=re.compile("^Eneco")).click()
    opened = page.get_by_role("region", name="Your bill for November")
    opened.get_by_role("button", name="Improve this").click()
    opened.get_by_role("button", name="Move to another area").click()
    group = opened.get_by_role("group", name="Move to another area")
    expect(group).to_contain_text("With it: its paper, to the same folder.")
    group.get_by_role("button", name="Business").click()
    line = opened.get_by_role("status").filter(has_text="Moved to Business, with its paper.")
    expect(line).to_be_visible()
    expect(opened).to_contain_text("Business")
    paper = opened.get_by_role("link", name=re.compile("^Eneco-2026-11.pdf"))
    line.get_by_role("button", name="Undo").click()
    expect(opened.get_by_role("status")).to_have_count(0)
    expect(opened.locator("p").filter(has_text="Household")).not_to_have_count(0)
    paper.click()
    opened_paper = page.get_by_role("region", name="Eneco, bill for November")
    opened_paper.get_by_role("button", name="What happened").click()
    steps = opened_paper.locator("[data-step]")
    expect(steps.first).to_contain_text("moved it to the folder “Bills / Energy”.")
    expect(steps.nth(1)).to_contain_text("from the area Business to the area Household.")


# ── Money ────────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-008.a", "SUB-008.b", "SUB-009.a")
def test_what_comes_back(world: World) -> None:
    page = world.open("/money")
    pick_area(page, "Household")
    sentence = page.locator("[data-sentence='comes_back']")
    expect(sentence).to_contain_text("€723.58")
    expect(sentence).to_contain_text("goes out every month on 7 things that come back")
    sentence.get_by_role("button", name="How so?").click()
    expect(sentence.get_by_role("listitem").first).to_contain_text("De Kleine Beer")
    back = page.locator("[data-comes-back]")
    expect(back.get_by_role("button")).to_have_count(7)
    expect(back.get_by_role("button", name=re.compile("^Spotify"))).to_contain_text("New")
    expect(back.get_by_role("button", name=re.compile("^Eneco"))).to_contain_text(
        "Fixed until Feb 1"
    )
    expect(back.get_by_role("button", name=re.compile("^Ziggo"))).to_contain_text("Runs on monthly")
    back.get_by_role("button", name=re.compile("^Netflix")).click()
    opened = page.get_by_role("region", name="Netflix")
    payments = opened.get_by_role("region", name="Payments")
    expect(payments.get_by_role("listitem")).to_have_count(4)
    expect(payments.get_by_role("listitem").first).to_contain_text("Up")
    question = opened.get_by_role("region", name="A question for you")
    expect(question).to_contain_text("Netflix went up from € 11,99 to € 13,99 a month. Keep it?")
    question.get_by_role("button", name="Keep it", exact=True).click()
    expect(question.get_by_role("button", name="Undo")).to_be_visible()


@pytest.mark.spec("BRF-028.a", "BRF-028.b", "BRF-028.c")
def test_a_new_subscription_is_a_choice(world: World) -> None:
    page = world.open("/money")
    pick_area(page, "Household")
    back = page.locator("[data-comes-back]")
    back.get_by_role("button", name=re.compile("^Spotify")).click()
    asks = page.get_by_role("region", name="Spotify").locator("[data-plan-asks]")
    expect(asks).to_contain_text("New subscription: Spotify. Keep it?")
    expect(asks.get_by_role("link", name="Look at the payments")).to_have_count(0)
    expect(asks.get_by_role("heading").get_by_role("button")).to_have_count(0)
    asks.get_by_role("button", name="I'll cancel it").click()
    expect(asks.get_by_role("heading", name="Cancel Spotify")).to_be_visible()
    expect(asks.get_by_role("button", name="Cancel Spotify", exact=True)).to_be_visible()
    asks.get_by_role("button", name="Undo").click()
    expect(asks.get_by_role("button", name="Keep it", exact=True)).to_be_visible()

    page.goto(f"{world.url}/")
    more = page.get_by_role("button", name=re.compile(r"^and \d+ more$"))
    more.click()
    new = page.locator("[data-card]").filter(has_text="New subscription: Spotify. Keep it?")
    expect(new.get_by_role("link", name="Look at the payments")).to_be_visible()
    new.get_by_role("button", name="Keep it", exact=True).click()
    expect(new).to_have_count(0)


@pytest.mark.spec("LED-016.a", "LED-024.a")
def test_household_money(world: World) -> None:
    page = world.open("/money")
    pick_area(page, "Household")
    to_pay = page.locator("[data-sentence='to_pay']")
    expect(to_pay).to_contain_text("is left to pay on your bills")
    expect(page.locator("[data-sentence='owed']")).to_have_count(0)
    expect(page.locator("[data-sentence='vat']")).to_have_count(0)
    to_pay.get_by_role("button", name="How so?").click()
    expect(to_pay).to_contain_text("Tandartspraktijk Linde, bill 2026-1187")
    expect(page.get_by_text("I can only look. I can't pay or move money.")).to_be_visible()


@pytest.mark.spec("LED-016.b", "LED-017.a", "LED-018.a", "LED-020.a")
def test_business_money_accounts_and_a_payment(world: World) -> None:
    page = world.open("/money")
    pick_area(page, "Business")
    owed = page.locator("[data-sentence='owed']")
    expect(owed).to_contain_text("is owed to you")
    owed.get_by_role("button", name="How so?").click()
    expect(owed).to_contain_text("Invoice 2026-031 to Studio Vos")
    expect(page.locator("[data-sentence='vat']")).to_contain_text("January 31, 2027")
    page.get_by_role("button", name="Area").click()
    page.get_by_role("menuitemradio", name="All areas").click()
    moves = page.locator("[data-moves]")
    expect(
        moves.get_by_role("button", name=re.compile(r"^Eneco .* Eneco, bill for November"))
    ).to_be_visible()
    expect(
        moves.get_by_role("button", name=re.compile(r"^Supermarkt Groen .* Groceries"))
    ).to_be_visible()
    expect(
        moves.get_by_role("button", name=re.compile(r"^Bakker Dakwerken .* Needs you"))
    ).to_be_visible()
    page.get_by_role("button", name=re.compile(r"^Accounts: All accounts")).click()
    page.get_by_role("menuitemradio", name=re.compile(r"Account ending in 4821")).click()
    expect(moves).not_to_contain_text("Kantoorhal")
    moves.get_by_role("button", name=re.compile(r"^Eneco .* Eneco, bill for November")).click()
    opened = page.get_by_role("region", name="Eneco")
    expect(opened).to_contain_text("Matched")
    expect(opened).to_contain_text("Direct debit, customer 55 20 183")
    expect(opened).to_contain_text("Eneco, bill for November")


def unsure_payments(world: World) -> None:
    """Three payments autodo is not sure of: one that could be one bill, one that could be either of
    two, and one in Business with no paper and an open bill of its amount (LED-025, LED-026)."""
    instance = world.instance
    home, business = world.area("Household"), world.area("Business")

    def bill(scope: int, title: str, who: str, amount: str, day: str) -> None:
        paper = {"type": "invoice", "day": day, "who": who, "amount": amount}
        file_paper(instance, "alex", scope, title, paper)

    bill(home, "Optiek Ziens, invoice 3391", "Optiek Ziens", "61.00", "2026-12-01")
    bill(home, "Gemeente Utrecht, parking permit 2027", "Gemeente Utrecht", "45.00", "2026-11-28")
    bill(home, "Gemeente Utrecht, parking fine 4410", "Gemeente Utrecht", "45.00", "2026-12-02")
    for scope, entries, n in (
        (
            home,
            [
                Entry("-61.00", booked="2026-12-06", counterparty="Ziens BV"),
                Entry("-45.00", booked="2026-12-06", counterparty="Gemeente Utrecht"),
            ],
            "u1",
        ),
        (business, [Entry("-349.00", booked="2026-12-05", counterparty="Coolblue")], "u2"),
    ):
        stated = Statement(
            iban=fake_iban(),
            id=n,
            start="2026-12-01",
            end="2026-12-09",
            opening="1000.00",
            entries=entries,
        )
        instance.ledger.upload("alex", scope, f"{n}.xml", camt053(stated))
    # Filed in Household, so it is never matched on its own;
    # Match a paper reaches every area (REC-009).
    bill(home, "Coolblue, invoice 7718823", "Coolblue", "349.00", "2026-12-04")


@pytest.mark.spec("LED-025.a", "LED-025.b", "LED-025.c")
def test_confirm_and_not_this(world: World) -> None:
    unsure_payments(world)
    page = world.open("/money", viewport=WIDE)
    moves = page.locator("[data-moves]")
    ziens = moves.locator("li").filter(has_text="Ziens BV")
    expect(ziens).to_contain_text("Could be: Optiek Ziens, invoice 3391")
    ziens.get_by_role("button", name="Confirm: Optiek Ziens, invoice 3391").click()
    expect(ziens).to_contain_text("Matched with Optiek Ziens, invoice 3391.")
    expect(ziens.get_by_role("button", name=re.compile("^Confirm"))).to_have_count(0)
    ziens.get_by_role("button", name="Undo").click()
    expect(ziens.get_by_role("button", name=re.compile("^Confirm"))).to_be_visible()

    town = moves.locator("li").filter(has_text="Gemeente Utrecht")
    expect(town).to_contain_text("2 papers could fit")
    town.get_by_role("button", name=re.compile("^Gemeente Utrecht")).click()
    opened = page.get_by_role("region", name="Gemeente Utrecht")
    maybe = opened.get_by_role("region", name="Could it be?")
    maybe.get_by_role("button", name="Not this: Gemeente Utrecht, parking permit 2027").click()
    expect(opened).to_contain_text("I won't suggest it again.")
    expect(maybe.get_by_role("button", name=re.compile("^Confirm"))).to_have_count(1)
    expect(town).to_contain_text("Could be: Gemeente Utrecht, parking fine 4410")


@pytest.mark.spec("LED-026.a", "LED-026.b")
def test_link_a_paper(world: World) -> None:
    unsure_payments(world)
    page = world.open("/money", viewport=WIDE)
    pick_area(page, "Business")
    page.locator("[data-moves]").get_by_role("button", name=re.compile("^Coolblue")).click()
    opened = page.get_by_role("region", name="Coolblue")
    opened.get_by_role("button", name="Match a paper").click()
    picker = opened.get_by_role("region", name="Match a paper")
    first = picker.get_by_role("button").first
    expect(first).to_contain_text("Coolblue, invoice 7718823")
    expect(first).to_contain_text("Same amount")
    picker.get_by_label("Narrow by name").fill("parking")
    expect(picker.get_by_role("button", name=re.compile("Coolblue"))).to_have_count(0)
    picker.get_by_label("Narrow by name").fill("")
    picker.get_by_role("button", name=re.compile("^Coolblue, invoice 7718823")).click()
    expect(opened).to_contain_text("Matched with Coolblue, invoice 7718823.")
    expect(opened.locator("[data-state]")).to_contain_text("Matched")
    opened.get_by_role("button", name="Undo").click()
    expect(opened.get_by_role("button", name="Match a paper")).to_be_visible()


@pytest.mark.spec("LED-022.b", "BUD-003.a", "LED-022.c", "BUD-004.a")
def test_where_it_went_and_a_limit(world: World) -> None:
    page = world.open("/money", viewport=WIDE)
    pick_area(page, "Household")
    spent = page.locator("[data-sentence='spent']")
    expect(spent).to_contain_text("went out this month, most of it on")
    expect(spent).to_contain_text("Groceries is €8.12 over its limit.")
    spent.get_by_role("button", name="How so?").click()
    spent.locator("[data-categories]").get_by_role("button", name=re.compile("^Groceries")).click()
    expect(page.get_by_role("button", name="Groceries: show every category")).to_be_visible()
    moves = page.locator("[data-moves]")
    expect(moves.get_by_role("button")).to_have_count(1)
    expect(moves).to_contain_text("Supermarkt Groen")
    expect(page.locator("[data-category-sum]")).to_contain_text("€8.12 over your limit of €50.")

    page.get_by_role("button", name="Show one category").click()
    page.get_by_role("menuitemradio", name=re.compile("^Energy and water")).click()
    expect(moves).to_contain_text("Eneco")
    expect(moves).not_to_contain_text("Supermarkt Groen")
    page.get_by_role("button", name="Set a monthly limit").click()
    limit = page.get_by_label("A monthly limit for energy and water in Household")
    asked = page.locator("[data-limit] label > span").bounding_box()
    field = limit.bounding_box()
    assert asked and field
    assert field["y"] >= asked["y"] + asked["height"], "the question has the whole width"
    assert limit.evaluate("e => getComputedStyle(e).borderTopWidth") == "2px"
    limit.fill("100")
    page.get_by_role("button", name="Save").click()
    expect(page.locator("[data-category-sum]")).to_contain_text(
        "A limit of €100 a month for energy and water."
    )
    expect(page.locator("[data-category-sum]")).to_contain_text("over your limit of €100.")


@pytest.mark.spec("UIX-028.c")
def test_the_list_stays_put_beside_another_payment(world: World) -> None:
    page = world.open("/money", viewport={"width": 1280, "height": 500})
    rows = page.locator("[data-moves] [data-payment]")
    rows.first.click()
    opened = page.locator("[data-opened]")
    expect(opened).to_be_visible()
    first = page.url
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
    at = page.evaluate("() => window.scrollY")
    box = rows.first.bounding_box()
    assert box and box["y"] + box["height"] < 0, "the first payment is out of view"
    rows.last.click()
    expect(page).not_to_have_url(first)
    expect(opened).to_have_count(1)
    page.wait_for_function(SETTLED)
    assert page.evaluate("() => window.scrollY") == at
    page.keyboard.press("Escape")
    expect(opened).to_have_count(0)
    expect(rows.last).to_be_focused()
    assert page.evaluate("() => window.scrollY") == at


@pytest.mark.spec("LED-023.c", "CAT-004.a")
def test_a_payments_category_changed(world: World) -> None:
    page = world.open("/money", viewport=WIDE)
    page.locator("[data-moves]").get_by_role("button", name=re.compile("^Supermarkt Groen")).click()
    sheet = page.get_by_role("region", name="Supermarkt Groen")
    part = sheet.locator("[data-payment-category]")
    expect(part).to_contain_text("Groceries")
    expect(part.get_by_role("button")).to_have_count(0)
    sheet.get_by_role("button", name="Improve this").click()
    sheet.get_by_role("button", name="Move to another category").click()
    picks = sheet.get_by_role("group", name="Move to another category")
    picks.get_by_role("button", name="Shopping", exact=True).click()
    expect(sheet.get_by_role("status")).to_contain_text(
        "Shopping. Every payment to Supermarkt Groen goes here now"
    )
    expect(part).to_contain_text("Shopping")
    sheet.get_by_role("button", name="Undo").click()
    expect(part).to_contain_text("Groceries")


@pytest.mark.spec("SUB-019.b")
def test_a_subscription_gets_another_name(world: World) -> None:
    page = world.open("/money", viewport=WIDE)
    page.locator("[data-comes-back]").get_by_role("button", name=re.compile("^Eneco")).click()
    sheet = page.get_by_role("region", name="Eneco")
    sheet.get_by_role("button", name="Improve this").click()
    sheet.get_by_role("button", name="Give it another name").click()
    sheet.get_by_label("What do you call it?").fill("Power at home")
    sheet.get_by_role("button", name="Save").click()
    renamed = page.get_by_role("region", name="Power at home")
    expect(renamed).to_contain_text("Paid to Eneco.")
    expect(page.locator("[data-comes-back]")).to_contain_text("Power at home")
    page.locator("[data-moves]").get_by_role(
        "button", name=re.compile("^Power at home")
    ).first.click()
    expect(page.get_by_text("What the bank says")).to_be_visible()
    expect(page.locator("dd", has_text="Eneco").first).to_be_visible()


@pytest.mark.parametrize("width", [390, 1280])
def test_a_long_bank_reference_stays_inside_the_payment_sheet(world: World, width: int) -> None:
    page = world.open("/money", viewport={"width": width, "height": 844})
    long = "FAKE73ZZZ" + "0123456789abcdef" * 4

    def with_long_reference(route: Route) -> None:
        answer = route.fetch()
        found = answer.json()
        found["bank"]["description"] = long
        route.fulfill(response=answer, json=found)

    page.route(re.compile(r"/api/money/payments/\d+$"), with_long_reference)
    page.locator("[data-moves]").get_by_role("button", name=re.compile("^Supermarkt Groen")).click()
    said = page.locator("dd", has_text=long)
    expect(said).to_be_visible()
    over = "e => { while (e && getComputedStyle(e).overflowY !== 'auto') e = e.parentElement;"
    assert said.evaluate(over + " return e.scrollWidth - e.clientWidth }") <= 0


@pytest.mark.parametrize("width", [360, 1280])
def test_a_long_name_keeps_the_payments_inside_the_page(world: World, width: int) -> None:
    long = "WWW.EXAMPLEWEBSHOPINTERNATIONAL*0123456789ABCDEF"

    def with_a_long_name(route: Route) -> None:
        answer = route.fetch()
        said = re.sub(r'"(who|name)":\s*"Eneco"', rf'"\1": "{long}"', answer.text())
        route.fulfill(response=answer, body=said)

    page = world.open("/", viewport={"width": width, "height": 844})
    page.route(re.compile(r"/api/money"), with_a_long_name)
    page.goto(f"{world.url}/money")
    if width == 360:
        page.get_by_role("button", name=re.compile("^Show what comes back")).click()
    for part in ("[data-moves]", "[data-comes-back]"):
        named = page.locator(part).get_by_role("button", name=re.compile(re.escape(long)))
        expect(named.first).to_be_visible()
        page.wait_for_function("document.getAnimations().every((a) => a.playState !== 'running')")
        ends = page.locator(part).evaluate(
            "e => [e.parentElement, ...e.querySelectorAll('article')]"
            ".map((x) => x.getBoundingClientRect().right)"
        )
        assert max(ends[1:]) <= ends[0] + 0.5, part


@pytest.mark.spec("LED-022.d")
def test_what_comes_back_folded_on_a_phone(world: World) -> None:
    page = world.open("/money", viewport=PHONE)
    back = page.locator("[data-comes-back]")
    toggle = back.get_by_role("button", name=re.compile("^Show what comes back"))
    expect(toggle).to_contain_text("things come back")
    expect(back.locator("[data-plan]").first).to_be_hidden()
    toggle.click()
    expect(back.locator("[data-plan]").first).to_be_visible()


# ── Find ─────────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-013.a", "SRH-016.a", "WEB-003.c")
def test_a_word_finds_in_every_group(world: World) -> None:
    page = find(world, "q=eneco")
    for group in ("People and things", "Mail", "Papers", "Money"):
        expect(page.get_by_role("heading", name=group, level=2)).to_be_visible()
    page.get_by_role("button", name=re.compile("^Eneco, bill for November")).click()
    opened = page.get_by_role("region", name="Eneco, bill for November")
    expect(opened).to_contain_text("142,10")
    link = opened.get_by_role("link", name="Open in Papers")
    expect(link).to_have_attribute("href", re.compile(r"/papers\?paper=\d+$"))
    link.click()
    expect(page).to_have_url(re.compile(r"/papers\?paper=\d+$"))
    paper = page.get_by_role("region", name="Eneco, bill for November")
    expect(paper).to_be_visible()
    original = paper.get_by_role("link", name="Open the original")
    expect(original).to_have_attribute("href", re.compile(r"/api/papers/\d+/file$"))
    with page.expect_popup():
        original.click()
    expect(page).to_have_url(re.compile(r"/papers\?paper=\d+$"))
    expect(paper.locator("iframe")).to_have_count(0)


@pytest.mark.spec("SRH-013.b", "SRH-014.a")
def test_every_area_and_only_mail(world: World) -> None:
    page = find(world, "q=vos")
    expect(page.get_by_text("Business:").first).to_be_visible()
    page.goto(f"{world.url}/find?q=eneco&in=mail")
    expect(page.get_by_role("heading", name="Mail", level=2)).to_be_visible()
    expect(page.get_by_role("heading", name="Papers", level=2)).to_have_count(0)
    expect(page.get_by_role("heading", name="Money", level=2)).to_have_count(0)


@pytest.mark.spec("SRH-015.a")
def test_what_i_know_unfolds(world: World) -> None:
    page = find(world, "q=eneco")
    page.get_by_role("button", name="What I know").click()
    expect(page.get_by_text("Customer number 55 20 183")).to_be_visible()
