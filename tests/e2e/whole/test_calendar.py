"""The Calendar, the whole app (EVT-007 to EVT-009, EVT-012 to EVT-014, BRF-020.b, UIX-025.d,
CAL-013)."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Locator, Page, expect

from autodo.calendar_feed import Published
from tests.e2e.whole.conftest import PHONE, World

DASH = "\u2013"


def screen(page: Page) -> Locator:
    return page.locator("[data-screen=calendar]")


def event(page: Page, title: str) -> Locator:
    return screen(page).locator("[data-event]").filter(has_text=title)


def header(page: Page) -> Locator:
    return page.locator("[data-week-title]")


def stay(page: Page) -> None:
    """Mark the page, so a full page load shows: the mark is gone."""
    page.evaluate("() => { window.stillHere = true; }")


def stayed(page: Page) -> bool:
    return page.evaluate("() => window.stillHere") is True


@pytest.mark.spec("EVT-007.a")
def test_the_week_fills_a_wide_window(world: World) -> None:
    page = world.open("/calendar")
    expect(screen(page).locator("[data-view=grid]")).to_be_visible()
    heads = screen(page).locator("[data-day-head]")
    expect(heads).to_have_count(7)
    expect(heads.first).to_contain_text("Mon")
    expect(heads.first).to_contain_text("7")
    expect(heads.last).to_contain_text("Sun")
    expect(heads.last).to_contain_text("13")
    expect(page.locator("[data-day-head='2026-12-09']")).to_have_attribute("aria-current", "date")
    expect(event(page, "Parents' evening")).to_contain_text("16:00")
    band = page.locator("[data-band='2026-12-11']")
    expect(band.get_by_role("button", name="Sign the daycare renewal")).to_be_visible()
    expect(screen(page).get_by_role("checkbox")).to_have_count(0)
    scrolls = page.evaluate("() => document.scrollingElement.scrollHeight > window.innerHeight + 1")
    assert scrolls is False


@pytest.mark.spec("EVT-007.b")
def test_the_week_as_a_list_on_a_phone(world: World) -> None:
    page = world.open("/calendar", viewport=PHONE)
    expect(screen(page).locator("[data-view=list]")).to_be_visible()
    page.get_by_role("button", name="Next week").click()
    expect(header(page)).to_contain_text("51")
    expect(page.locator("[data-list-day='2026-12-18']")).to_contain_text(f"Fri 18{DASH}Sun 20")
    expect(page.locator("[data-list-day='2026-12-08']")).to_have_count(0)
    field = page.locator("[data-phone-top] [data-find-field]")
    expect(field.get_by_role("button", name="Area")).to_be_visible()
    expect(page.get_by_role("button", name=re.compile("menu", re.I))).to_be_visible()
    expect(page.get_by_role("button", name="Calendar app link")).to_be_visible()
    expect(page.get_by_role("button", name="New event")).to_be_visible()
    places = page.get_by_role("navigation", name="Places")
    expect(places.get_by_role("link")).to_have_count(5)
    expect(places.get_by_role("link", name="Calendar")).to_have_attribute("aria-current", "page")


@pytest.mark.spec("EVT-007.c")
def test_keep_a_maybe(world: World) -> None:
    page = world.open("/calendar", viewport=PHONE)
    stay(page)
    delivery = event(page, "Washing machine delivery")
    expect(delivery).to_have_attribute("data-state", "proposed")
    delivery.get_by_role("button", name="Keep").click()
    expect(delivery).to_have_attribute("data-state", "planned")
    expect(delivery.locator("[data-maybe]")).to_have_count(0)
    assert stayed(page)


@pytest.mark.spec("EVT-007.d")
def test_a_due_todo_opens_in_the_side_sheet(world: World) -> None:
    page = world.open("/calendar")
    page.get_by_role("button", name="Sign the daycare renewal").click()
    sheet = page.locator("[data-opened]")
    expect(sheet.get_by_role("heading", name="Sign the daycare renewal")).to_be_visible()
    expect(sheet.get_by_role("button", name="I've signed it")).to_be_visible()
    expect(screen(page).locator("[data-view=grid]")).to_be_visible()


@pytest.mark.spec("EVT-007.e")
def test_the_calendar_app_link(world: World) -> None:
    world.instance.calendar.new_url("alex")
    page = world.open("/calendar")
    page.get_by_role("button", name="Calendar app link").click()
    sheet = page.locator("[data-feed-sheet]")
    expect(sheet).to_have_attribute("data-on", "true")
    sheet.get_by_role("button", name="Make a new link").click()
    expect(sheet.locator("[data-feed-url]")).to_contain_text(re.compile(r"/calendar/.+\.ics"))
    expect(sheet.locator("[data-feed-url]").get_by_role("button", name="Copy")).to_be_visible()
    expect(screen(page).locator("[data-view=grid]")).to_be_visible()


@pytest.mark.spec("CAL-012.a")
def test_the_public_feed_and_where_to_paste_it(world: World) -> None:
    calendar = world.instance.calendar
    calendar.new_url("alex")
    calendar.set_tailscale_key("alex", "tskey-" + "auth-test-0123456789")
    calendar.published = lambda: Published(feed_host="autodo-feed.example-tailnet.ts.net")
    page = world.open("/calendar")
    page.get_by_role("button", name="Calendar app link").click()
    public = page.locator("[data-feed-public]")
    expect(public).to_contain_text("Their servers then hold the titles, times and areas")
    public.get_by_role("switch", name="Also for Proton or Google Calendar").click()
    expect(public).to_have_attribute("data-on", "true")
    expect(public.locator("[data-feed-url]")).to_contain_text(
        re.compile(r"^https://autodo-feed\.example-tailnet\.ts\.net/feed/.+\.ics")
    )
    expect(public).to_contain_text("In Proton Calendar: Add calendar, From URL.")
    expect(public).to_contain_text("In Google Calendar: Other calendars, From URL.")
    expect(public).not_to_contain_text("tailscale funnel")
    plain = public.get_by_role("switch", name='Show only "autodo" as the title')
    plain.click()
    expect(plain).to_have_attribute("aria-checked", "true")
    assert calendar.status("alex").plain_titles


@pytest.mark.spec("CAL-010.a")
def test_the_key_is_asked_when_turning_it_on(world: World) -> None:
    calendar = world.instance.calendar
    calendar.new_url("alex")
    page = world.open("/calendar")
    page.get_by_role("button", name="Calendar app link").click()
    public = page.locator("[data-feed-public]")
    public.get_by_role("switch", name="Also for Proton or Google Calendar").click()
    asked = public.locator("[data-tailscale-key]")
    expect(asked.get_by_role("link", name="How to make the key")).to_have_attribute(
        "href", "https://autodo.now/docs/calendar-feed#tailscale-key"
    )
    assert not calendar.status("alex").public
    asked.get_by_label("Tailscale auth key").fill("tskey-" + "auth-test-0123456789")
    asked.get_by_role("button", name="Turn it on").click()
    expect(public).to_have_attribute("data-on", "true")
    assert calendar.status("alex").public and calendar.has_tailscale_key()


@pytest.mark.spec("CAL-013.a", "CAL-013.b")
def test_paused_from_connections(world: World) -> None:
    calendar = world.instance.calendar
    calendar.new_url("alex")
    calendar.set_tailscale_key("alex", "tskey-" + "auth-test-0123456789")
    calendar.set_public("alex", True, False)
    page = world.open("/office/connections")
    row = page.locator("[data-row=tailscale]")
    row.get_by_role("switch", name="Pause").click()
    expect(row).to_contain_text("Paused: your public calendar feed is off the internet.")
    assert calendar.paused()
    page = world.open("/calendar")
    page.get_by_role("button", name="Calendar app link").click()
    expect(page.locator("[data-feed-paused]")).to_contain_text("Paused in Connections.")
    page = world.open("/office/connections")
    page.locator("[data-row=tailscale]").get_by_role("switch", name="Turn on again").click()
    expect(page.locator("[data-row=tailscale]")).not_to_contain_text("Paused")
    assert not calendar.paused() and calendar.status("alex").public


@pytest.mark.spec("EVT-012.a")
def test_next_picked_and_back(world: World) -> None:
    page = world.open("/calendar")
    stay(page)
    expect(header(page)).to_contain_text("Week 50")
    page.get_by_role("button", name="Next week").click()
    expect(header(page)).to_contain_text("Week 51")
    expect(page).to_have_url(re.compile(r"week=2026-W51"))
    header(page).click()
    picker = page.get_by_role("dialog", name="Pick a week")
    picker.get_by_role("button", name="Next month").click()
    picker.locator("[data-pick='2027-W01']").click()
    expect(header(page)).to_contain_text("Week 1")
    expect(header(page)).to_contain_text(f"4{DASH}10 January")
    page.get_by_role("button", name="This week").click()
    expect(header(page)).to_contain_text("Week 50")
    assert stayed(page)


@pytest.mark.spec("EVT-012.a")
@pytest.mark.parametrize("width", [900, 1140, 1280, 1500])
def test_the_header_keeps_its_place_in_another_week(world: World, width: int) -> None:
    """The actions stay beside the title, and This week beside the week, at every wide width."""
    page = world.open("/calendar", viewport={"width": width, "height": 800})
    title = page.get_by_role("heading", name="Calendar", exact=True)
    actions = page.locator("[data-top-actions]")
    week = page.locator("[data-week-head]")
    # The page slides in as it opens; a place is only measured once it is there.
    page.wait_for_function(
        "() => document.getAnimations()"
        ".every((a) => a.playState !== 'running' || a.effect.getTiming().iterations === Infinity)"
    )
    before = [part.bounding_box() for part in (title, actions)]
    page.get_by_role("button", name="Next week").click()
    this_week = page.get_by_role("button", name="This week")
    expect(this_week).to_be_visible()
    assert [part.bounding_box() for part in (title, actions)] == before

    def middle(part: Locator) -> float:
        box = part.bounding_box()
        assert box
        return box["y"] + box["height"] / 2

    assert abs(middle(title) - middle(actions)) < 4
    assert abs(middle(this_week) - middle(header(page))) < 4
    one_row = abs(middle(title) - middle(week)) < 4
    assert one_row is (width >= 1500)


@pytest.mark.spec("EVT-008.a", "EVT-008.c")
def test_an_event_opened(world: World) -> None:
    page = world.open("/calendar")
    event(page, "Parents' evening").click()
    sheet = page.locator("[data-event-sheet]")
    expect(
        page.locator("[data-opened]").get_by_role("heading", name="Parents' evening")
    ).to_be_visible()
    expect(sheet.locator("[data-when]")).to_contain_text(f"16:00{DASH}16:30")
    expect(sheet.locator("[data-place]")).to_contain_text("De Regenboog")
    source = sheet.get_by_role("region", name="Where it came from").get_by_role("link")
    expect(source).to_have_count(1)
    source.click()
    expect(page).to_have_url(re.compile(r"/mail/"))


@pytest.mark.spec("EVT-008.d")
def test_the_todo_of_an_event_done_on_it(world: World) -> None:
    page = world.open("/calendar")
    event(page, "Call with Studio Vos").click()
    sheet = page.locator("[data-event-sheet]")
    todo = sheet.get_by_role("region", name="To do")
    expect(todo).to_contain_text("Studio Vos has not paid invoice 2026-031")
    todo.get_by_role("button", name="I've sent it").click()
    expect(todo.get_by_role("status")).to_contain_text("Studio Vos has not paid invoice 2026-031")
    todo.get_by_role("button", name="Undo").click()
    expect(todo.get_by_role("button", name="I've sent it")).to_be_visible()


# The colour a card is painted in (after its area's edge) and the colour right behind it.
PAINTED = """(card) => {
  const own = (at) => {
    const { backgroundColor, backgroundImage } = getComputedStyle(at);
    const last = backgroundImage.match(/rgba?\\([^)]*\\)/g)?.pop();
    return last ?? backgroundColor;
  };
  let at = card.parentElement;
  while (at.parentElement && own(at) === "rgba(0, 0, 0, 0)") at = at.parentElement;
  return [own(card), own(at)];
}"""


@pytest.mark.spec("EVT-008.d")
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("viewport", [None, PHONE], ids=["wide", "phone"])
def test_a_todo_stands_out_on_its_sheet(
    world: World, scheme: str, viewport: dict[str, int] | None
) -> None:
    """A card in an opened thing never has the colour of what is behind it."""
    options = {"viewport": viewport} if viewport else {}
    page = world.open("/calendar", color_scheme=scheme, **options)
    event(page, "Call with Studio Vos").click()
    card = page.locator("[data-event-sheet] [data-card]")
    expect(card).to_be_visible()
    front, behind = card.evaluate(PAINTED)
    assert front not in (behind, "rgba(0, 0, 0, 0)")


@pytest.mark.spec("BRF-025.c")
def test_a_proposed_change_answered_on_the_event(world: World) -> None:
    page = world.open("/calendar")
    event(page, "Parents' evening").click()
    sheet = page.locator("[data-event-sheet]")
    expect(sheet.locator("[data-place]")).to_contain_text("De Regenboog")
    expect(sheet.locator("[data-item-question]")).to_have_count(0)
    instance = world.instance
    with instance.store.session() as session:
        made = next(
            a
            for a in session.actions(tool="event.create", limit=100)
            if a.inputs["title"] == "Parents' evening"
        )
    assert made.result is not None
    instance.assistant.request(
        "event.change",
        made.scope_id,
        {
            "event_id": made.result["event_id"],
            "day": "2026-12-09",
            "start": "16:30",
            "end": "17:00",
        },
        "their mail names another time",
        propose=True,
    )
    page.reload()
    question = sheet.locator("[data-item-question]")
    expect(question).to_contain_text("their mail names another time")
    question.get_by_role("button", name="Yes").click()
    expect(question.get_by_role("status")).to_be_visible()
    expect(sheet.locator("[data-when]")).to_contain_text(f"16:30{DASH}17:00")


@pytest.mark.spec("EVT-008.b")
def test_cancel_it_with_undo(world: World) -> None:
    page = world.open("/calendar")
    event(page, "Parents' evening").click()
    page.locator("[data-event-sheet]").get_by_role("button", name="Cancel it").click()
    block = (
        screen(page).locator("[data-view=grid] [data-event]").filter(has_text="Parents' evening")
    )
    expect(block).to_have_attribute("data-state", "cancelled")
    page.locator("[data-event-sheet]").get_by_role("button", name="Undo").click()
    expect(block).to_have_attribute("data-state", "planned")


@pytest.mark.spec("EVT-009.a")
def test_a_new_event_by_hand(world: World) -> None:
    page = world.open("/calendar")
    page.get_by_role("button", name="New event").click()
    form = page.locator("[data-event-form]")
    form.get_by_label("What").fill("Dentist check-up")
    form.get_by_label("Date").fill("2026-12-22")
    form.get_by_label("From").fill("08:45")
    form.get_by_label("Until").fill("09:15")
    form.get_by_role("button", name="Save").click()
    expect(header(page)).to_contain_text("Week 52")
    expect(event(page, "Dentist check-up")).to_have_count(2)
    with world.instance.store.session() as session:
        made = session.actions(tool="event.create", actor="user:alex")
    assert [a.inputs["title"] for a in made] == ["Dentist check-up"]


@pytest.mark.spec("EVT-007.a")
@pytest.mark.parametrize("height", [600, 720, 1000])
@pytest.mark.parametrize("until", ["09:15", "10:00", "10:30", "11:15"])
def test_a_block_shows_whole_lines(world: World, until: str, height: int) -> None:
    """However short the event and long its title: no half a line, and nothing outside the block."""
    title = "Kwartaalbespreking aansprakelijkheidsverzekeringen"
    page = world.open("/calendar", viewport={"width": 1140, "height": height})
    page.get_by_role("button", name="New event").click()
    form = page.locator("[data-event-form]")
    form.get_by_label("What").fill(title)
    form.get_by_label("Date").fill("2026-12-10")
    form.get_by_label("From").fill("09:00")
    form.get_by_label("Until").fill(until)
    form.get_by_role("button", name="Save").click()
    block = screen(page).locator("[data-view=grid] [data-event]").filter(has_text=title)
    expect(page.locator("[data-event-form]")).to_have_count(0)
    shown = block.evaluate(
        """(block, title) => {
          const text = [...block.querySelectorAll("span")]
            .filter((at) => at.textContent === title).pop();
          const outer = block.getBoundingClientRect();
          const right = outer.right;
          let bottom = outer.bottom;
          for (let at = text; at !== block; at = at.parentElement) {
            if (getComputedStyle(at).overflowY === "visible") continue;
            bottom = Math.min(bottom, at.getBoundingClientRect().bottom);
          }
          const range = document.createRange();
          range.selectNodeContents(text);
          const lines = [...range.getClientRects()];
          return {
            whole: lines.filter((l) => l.bottom <= bottom + 1).length,
            cut: lines.filter((l) => l.top < bottom - 3 && l.bottom > bottom + 3).length,
            wide: getComputedStyle(text).textOverflow !== "ellipsis"
              && lines.some((l) => l.right > right),
          };
        }""",
        title,
    )
    assert shown["whole"] >= 1
    assert shown["cut"] == 0
    assert shown["wide"] is False


@pytest.mark.spec("EVT-013.e")
def test_a_stay_is_one_bar(world: World) -> None:
    page = world.open("/calendar")
    bars = screen(page).locator("[data-view=grid] [data-band] [data-event]")
    expect(bars.filter(has_text="Hotel De Zwaan")).to_have_count(1)
    expect(page.locator("[data-band] [data-span]")).to_have_count(3)
    page.locator("[data-band='2026-12-10'] [data-span]").click()
    sheet = page.locator("[data-event-sheet]")
    expect(sheet.locator("[data-when]")).to_have_text("Tue 8 to Thu 10 December, 3 days")


@pytest.mark.spec("EVT-013.d")
def test_a_stay_on_today(world: World) -> None:
    page = world.open("/")
    row = page.locator("[data-today-events] li").filter(has_text="Hotel De Zwaan")
    expect(row.locator("[data-event-when]")).to_have_text("Day 2 of 3")


@pytest.mark.spec("EVT-014.a")
def test_what_to_have_at_hand(world: World) -> None:
    page = world.open("/calendar")
    page.get_by_role("button", name="Next week").click()
    expect(header(page)).to_contain_text("Week 51")
    page.get_by_role("button", name="Next week").click()
    expect(header(page)).to_contain_text("Week 52")
    event(page, "Flight EX 1693 to Lisbon").click()
    sheet = page.locator("[data-event-sheet]")
    expect(sheet.locator("[data-in-short]")).to_contain_text("Lands at 09:20 Lisbon time.")
    at_hand = sheet.get_by_role("region", name="To have at hand")
    expect(at_hand.locator("[data-copy]")).to_have_count(2)
    expect(at_hand.locator("[data-copy='Booking reference']")).to_contain_text("K7QX2M")
    expect(at_hand.get_by_role("button", name="Copy: Seats")).to_be_visible()
    check_in = at_hand.get_by_role("link", name="Check in")
    expect(check_in).to_have_attribute("href", "https://airline.example.com/check-in")


@pytest.mark.spec("BRF-020.b")
def test_from_today_to_the_calendar(world: World) -> None:
    page = world.open("/")
    block = page.locator("[data-today-events]")
    expect(block.locator("[data-event]")).to_have_count(3)
    block.get_by_role("link", name="Calendar", exact=True).click()
    expect(page).to_have_url(re.compile(r"/calendar$"))
    expect(header(page)).to_contain_text("Week 50")


@pytest.mark.spec("UIX-025.d")
def test_the_calendar_in_the_rail(world: World) -> None:
    page = world.open("/")
    places = page.get_by_role("navigation", name="Places")
    places.get_by_role("link", name="Calendar").click()
    expect(page).to_have_url(re.compile(r"/calendar$"))
    expect(screen(page)).to_be_visible()
    expect(places.get_by_role("link", name="Calendar")).to_have_attribute("aria-current", "page")
