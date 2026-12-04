"""A mail with HTML, opened in a real browser: shown as text, nothing fetched from the mail.

MIN-008.b.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import BrowserContext, expect

from autodo.adapters.mail.imap import ImapSource
from autodo.adapters.web.app import create_web_app
from autodo.adapters.web.server import build_server
from autodo.instance import Instance
from tests.e2e.conftest import _free_port  # pyright: ignore[reportPrivateUsage]
from tests.fixtures.imap_server import ImapTestServer, running
from tests.fixtures.instance import PASSWORD, claim
from tests.fixtures.mail import PASS, USER, tls
from tests.fixtures.synthetic.mail import message
from tests.integration.web.conftest import Site, _site  # pyright: ignore[reportPrivateUsage]

HTML = (
    "<html><body><p>Your parcel is on its way.</p>"
    "<script>document.title='scripted'</script>"
    "<img src='https://tracker.example.com/p.gif' alt='pixel'>"
    "<a href='https://example.com/track'>Track it</a></body></html>"
)


@pytest.fixture
def mail_live(tmp_path: Path) -> Iterator[tuple[str, Site, int]]:
    cert = tls()
    with running(ImapTestServer(context=cert.context)) as server:
        claimed = claim(tmp_path / "state", mail_source=ImapSource(cafile=cert.cafile(tmp_path)))
        first = claimed.instance
        household = first.scopes.add_scope("alex", "Household", None).id
        first.mail.add_connection(
            "alex", "home-mail", "127.0.0.1", str(server.port), "starttls", USER, PASS,
            str(household), False,
        )  # fmt: skip
        first.run_job("mail-sweep")
        server.deliver(message("Parcel", text=None, html=HTML))
        first.run_job("mail-sweep")
        (mail,) = first.mail.mails(None, None, 0)[0]
        first.close()
        instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
        site = _site(instance, claimed.clock, claimed.recovery_key)
        files = site.tls.files
        port = _free_port()
        web = build_server(
            create_web_app(site.context()),
            "127.0.0.1",
            port,
            files.server_cert,
            files.server_key,
            quiet=True,
        )
        thread = threading.Thread(target=web.run, daemon=True)
        thread.start()
        deadline = time.monotonic() + 10
        while not web.started:
            if time.monotonic() > deadline:
                raise RuntimeError("the dashboard did not start")
            time.sleep(0.02)
        try:
            yield f"https://127.0.0.1:{port}", site, mail.item_id
        finally:
            web.should_exit = True
            thread.join(timeout=10)
            instance.close()


@pytest.mark.spec("MIN-008.b")
def test_html_mail_is_text_and_fetches_nothing(
    mail_live: tuple[str, Site, int], context: BrowserContext
) -> None:
    url, _, item_id = mail_live
    requested: list[str] = []
    page = context.new_page()
    page.on("request", lambda r: requested.append(r.url))
    context.route("https://tracker.example.com/**", lambda route: route.abort())
    page.goto(f"{url}/login")
    page.get_by_label("User name").fill("alex")
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    page.goto(f"{url}/mail/{item_id}")
    body = page.get_by_test_id("mail-body")
    expect(body).to_contain_text("Your parcel is on its way.")
    expect(body).to_contain_text("Track it (https://example.com/track)")
    expect(body.locator("script, img")).to_have_count(0)
    page.wait_for_load_state("networkidle")
    assert page.title() != "scripted"
    assert not [r for r in requested if "tracker.example.com" in r]
    assert all(r.startswith(url) for r in requested), requested
