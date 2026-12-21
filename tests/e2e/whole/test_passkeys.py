"""Passkeys in a real browser (passkey-login): Chromium's virtual authenticator with PRF stands in
for the device. The page is opened at ``localhost``, a host name that allows a passkey."""

from __future__ import annotations

from urllib.parse import urlparse

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.test_app import new_context
from tests.e2e.whole.conftest import WIDE, World
from tests.fixtures.instance import PASSWORD


def at_localhost(world: World) -> str:
    return f"https://localhost:{urlparse(world.url).port}"


def with_authenticator(page: Page) -> None:
    """A platform authenticator with resident keys, user verification and PRF, always saying yes."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("WebAuthn.enable")
    cdp.send(
        "WebAuthn.addVirtualAuthenticator",
        {
            "options": {
                "protocol": "ctap2",
                "ctap2Version": "ctap2_1",
                "transport": "internal",
                "hasResidentKey": True,
                "hasUserVerification": True,
                "isUserVerified": True,
                "automaticPresenceSimulation": True,
                "hasPrf": True,
            }
        },
    )


@pytest.mark.spec("CFG-031.a", "CFG-021.b", "CFG-031.b", "VLT-002.d")
def test_add_a_passkey_then_log_in_with_it(world: World) -> None:
    url = at_localhost(world)
    page = new_context(world.browser, viewport=WIDE).new_page()
    with_authenticator(page)
    page.goto(f"{url}/login?next=/money")
    expect(
        page.get_by_text("Nobody has a passkey for this address yet.", exact=False)
    ).to_be_visible()
    page.get_by_label("Login name").fill("alex")
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_role("heading", name="Log in faster next time?")).to_be_visible()
    page.get_by_role("button", name="Add a passkey").click()
    expect(page.get_by_role("status")).to_contain_text("Passkey added")
    [slot] = world.instance.vault.header().passkeys_of("alex")
    assert slot.host == "localhost"
    page.get_by_role("button", name="Go on").click()
    page.wait_for_url(f"{url}/money")

    page.goto(f"{url}/profile")
    expect(page.locator("[data-row^=passkey-passkey-]")).to_contain_text("For localhost.")

    page.goto("about:blank")  # an open app page would go to the login page by itself
    world.instance.close()  # as after a restart: the vault is locked again
    page.context.clear_cookies()
    page.goto(f"{url}/login")
    expect(page.get_by_label("Login name")).to_have_count(0)
    page.get_by_role("button", name="Log in with a passkey").click()
    page.wait_for_url(f"{url}/")
    expect(page.get_by_role("main").first).to_be_visible()
    expect(page.get_by_text("Log in faster next time?")).to_have_count(0)
    assert world.instance.unlocked
