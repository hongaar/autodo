"""Money in a real browser on the synthetic world: one happy path (redesign-money, LED-022).
Needs the built frontend: `npm run build` in frontend/."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Browser, expect

from tests.e2e.test_app import WIDE, App, app, log_in, new_context

__all__ = ["app"]


@pytest.mark.spec("LED-022.a")
def test_how_so_one_account_and_a_payment(app: App, browser: Browser) -> None:
    page = log_in(new_context(browser, viewport=WIDE), app.url, "/money")
    to_pay = page.locator("[data-sentence='to_pay']")
    expect(to_pay).to_contain_text("is left to pay on your bills")
    to_pay.get_by_role("button", name="How so?").click()
    expect(to_pay).to_contain_text("Tandartspraktijk Linde, bill 2026-1187")

    page.get_by_role("button", name=re.compile("^Accounts: All accounts")).click()
    page.get_by_role("menuitemradio", name=re.compile("Account ending in 7702")).click()
    moves = page.locator("[data-moves]")
    expect(page.get_by_text("In and out, account ending in 7702")).to_be_attached()
    expect(moves.get_by_role("button")).to_have_count(9)
    expect(moves).not_to_contain_text("Eneco")

    moves.get_by_role("button", name="Kantoorhal").click()
    opened = page.get_by_role("region", name="Kantoorhal")
    expect(opened).to_contain_text("Matched")
    expect(opened).to_contain_text("What the bank says")
    expect(opened).to_contain_text("Card payment, order 48213")
    opened.get_by_role("button", name="What happened").click()
    expect(opened).to_contain_text("Business")
    assert page.locator("canvas").count() == 0


@pytest.mark.spec("LED-037.a", "NW-011.a", "NW-013.a")
def test_an_account_added_by_hand_and_undone(app: App, browser: Browser) -> None:
    page = log_in(new_context(browser, viewport=WIDE), app.url, "/money")
    picker = page.locator("[data-account-picker] > button")
    picker.click()
    menu = page.get_by_role("menu", name="Accounts")
    for kind in ("Everyday", "Savings", "Investments"):
        expect(menu.get_by_role("group", name=kind)).to_be_visible()
    menu.get_by_role("menuitemradio", name=re.compile("^Investments")).click()
    view = page.locator("[data-account-view]")
    expect(view).to_contain_text("+€2,200.00 since you started. You put in €12,000.00.")

    picker.click()
    page.get_by_role("menuitem", name="Add an account").click()
    sheet = page.get_by_role("region", name="Add an account")
    sheet.get_by_label("Name", exact=True).fill("Holiday savings")
    sheet.get_by_role("radio", name="Household").click()
    sheet.get_by_label("Worth, in €").fill("2,500.00")
    sheet.get_by_label("On", exact=True).fill("2026-12-09")
    sheet.get_by_role("button", name="Add it").click()
    expect(page.get_by_text("Holiday savings is added.")).to_be_visible()
    expect(picker).to_contain_text("Holiday savings")
    expect(picker).to_contain_text("€2,500.00")
    page.get_by_role("button", name="Undo").click()
    expect(picker).to_contain_text("All accounts")
