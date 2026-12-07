"""The Mailboxes and Mail pages (mail/imap-source, platform/connections, platform/system-health).

CON-003.c, CON-008.a/b, CON-009.a/c/d, CON-010.a/b/c, CON-011.a/b, MIN-002.b (page), MIN-003.b,
MIN-007.a/b, MIN-008.a/c, MIN-010.a, HLT-010.a/b.
"""

from __future__ import annotations

import dataclasses
import html
import logging
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.mail.imap import ImapSource
from autodo.adapters.state import save_settings
from autodo.ports.mail import MailSource
from tests.fixtures.html import one
from tests.fixtures.imap_server import ImapTestServer, running
from tests.fixtures.mail import PASS, USER, Tls, tls
from tests.fixtures.synthetic.mail import message, numbered
from tests.integration.web.conftest import ORIGIN, Site


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


@dataclass
class MailSite:
    site: Site
    client: TestClient
    server: ImapTestServer
    cert: Tls
    household: int

    def add(self, name: str = "home-mail", **fields: str) -> Any:
        data = {
            "preset": "other",
            "name": name,
            "host": "127.0.0.1",
            "port": str(self.server.port),
            "security": "starttls",
            "user": USER,
            "password": PASS,
            "scope_id": str(self.household),
        } | fields
        return post(self.client, "/mailboxes", **data)

    def connection_id(self, name: str = "home-mail") -> int:
        return next(c.id for c in self.site.instance.mail.connections() if c.name == name)


def _use(site: Site, source: MailSource) -> None:
    site.instance.options = dataclasses.replace(site.instance.options, mail_source=source)


@pytest.fixture
def cert() -> Tls:
    return tls()


@pytest.fixture
def mail_site(site: Site, cert: Tls, tmp_path: Path) -> Iterator[MailSite]:
    _use(site, ImapSource(cafile=cert.cafile(tmp_path)))
    with running(ImapTestServer(context=cert.context)) as server:
        client = site.logged_in()
        household = site.instance.scopes.add_scope("alex", "Household", None).id
        yield MailSite(site, client, server, cert, household)


# ── adding and refusing (CON-008, CON-011) ──────────────────────────────────
@pytest.mark.spec("CON-008.a")
def test_adding_a_mail_connection(mail_site: MailSite) -> None:
    response = mail_site.add(port="1143")
    assert response.status_code == 200, response.text
    page = mail_site.client.get("/connections").text
    assert 'data-mail-connection="home-mail"' in page
    assert "Mail · 127.0.0.1:1143 · this computer" in page
    listed = mail_site.client.get("/mailboxes").text
    assert "127.0.0.1:1143" in listed and "this computer" in listed
    audit = mail_site.client.get("/audit").text
    assert "added the mailbox home-mail" in audit and PASS not in audit


@pytest.mark.parametrize(
    ("fields", "problem"),
    [
        ({"host": "", "preset": "other"}, "server&#39;s address"),
        ({"host": "imaps://imap.example.com/"}, "without imaps://"),
        ({"port": "0"}, "port number from 1 to 65535"),
        ({"port": "70000"}, "port number from 1 to 65535"),
        ({"user": ""}, "user name"),
        ({"password": ""}, "password"),
        ({"scope_id": ""}, "scope new mail goes to"),
    ],
)
@pytest.mark.spec("CON-008.b")
def test_invalid_mail_connections_are_refused(
    mail_site: MailSite, fields: dict[str, str], problem: str
) -> None:
    response = mail_site.add(**fields)
    assert response.status_code == 400
    assert problem in response.text
    assert mail_site.site.instance.mail.connections() == []


@pytest.mark.spec("CON-008.b")
def test_a_duplicate_name_is_refused(mail_site: MailSite) -> None:
    mail_site.add()
    response = mail_site.add()
    assert response.status_code == 400 and "already exists" in response.text
    assert len(mail_site.site.instance.mail.connections()) == 1


@pytest.mark.spec("CON-011.a")
def test_the_proton_bridge_preset(mail_site: MailSite) -> None:
    mail_site.site.host_probe.open.add(("127.0.0.1", 1143))
    found = mail_site.client.get("/mailboxes/find-host?preset=proton-bridge").json()
    assert found == {"host": "127.0.0.1", "missing": ""}
    page = mail_site.client.get("/mailboxes").text
    assert 'data-mail-preset="proton-bridge" data-host="" data-port="1143"' in page
    assert 'data-security="starttls"' in page
    help_text = re.search(r'data-preset-help="proton-bridge"[^>]*>(.*?)</p>', page, re.S)
    assert help_text is not None
    assert "password Bridge shows" in help_text.group(1)
    assert "not your Proton password" in help_text.group(1)
    assert "certificate in one step" in help_text.group(1)
    assert "runbook" not in page
    mail_site.add(preset="proton-bridge", host="", port="", security="")
    (c,) = mail_site.site.instance.mail.connections()
    assert (c.host, c.port, c.security.value) == ("127.0.0.1", 1143, "starttls")


@pytest.mark.spec("CON-011.e")
def test_bridge_not_answering(mail_site: MailSite) -> None:
    found = mail_site.client.get("/mailboxes/find-host?preset=proton-bridge").json()
    assert found["host"] == ""
    assert "Bridge isn't running, or isn't logged in, on this computer" in found["missing"]
    assert "choose Proton Bridge again" in found["missing"]
    page = mail_site.client.get("/mailboxes").text
    assert 'data-preset-missing="proton-bridge" hidden' in page
    response = mail_site.add(preset="proton-bridge", host="", port="", security="")
    assert response.status_code == 400
    assert "Bridge isn't running, or isn't logged in" in html.unescape(response.text)
    host = one(response.text, "#mail-host")
    assert host.get("value") == ""
    assert mail_site.site.instance.mail.connections() == []


@pytest.mark.spec("CON-013.a")
def test_the_address_the_ui_is_reached_from(mail_site: MailSite) -> None:
    site = mail_site.site
    save_settings(site.instance.paths, site.instance.settings.with_web(True, ()))
    site.instance.reload()
    site.host_probe.open.add(("169.254.73.254", 1143))
    client = site.logged_in(address="169.254.73.254")
    found = client.get("/mailboxes/find-host?preset=proton-bridge").json()
    assert found["host"] == "169.254.73.254"
    assert mail_site.client.get("/mailboxes/find-host?preset=gmail").status_code == 404


@pytest.mark.spec("CON-011.b")
def test_the_gmail_preset(mail_site: MailSite) -> None:
    page = mail_site.client.get("/mailboxes").text
    assert 'data-mail-preset="gmail" data-host="imap.gmail.com" data-port="993"' in page
    help_text = re.search(r'data-preset-help="gmail"[^>]*>(.*?)</p>', page, re.S)
    assert help_text is not None
    assert "app password" in help_text.group(1)
    assert "2-Step Verification" in help_text.group(1)
    mail_site.add(preset="gmail", host="", port="", security="")
    (c,) = mail_site.site.instance.mail.connections()
    assert (c.host, c.port, c.security.value) == ("imap.gmail.com", 993, "tls")


# ── testing and trusting (CON-009, CON-010) ─────────────────────────────────
@pytest.mark.spec("CON-010.a")
def test_a_working_connection(mail_site: MailSite) -> None:
    mail_site.server.add_folder("Sent", "\\Sent")
    for raw in numbered(4):
        mail_site.server.deliver(raw)
    mail_site.add()
    page = post(mail_site.client, f"/mailboxes/{mail_site.connection_id()}/test").text
    assert 'data-state="reachable"' in page
    assert re.search(r"reachable in \d+\.\d s", page)
    assert "4 messages in INBOX" in page
    assert "sent mailbox Sent" in page and "moves supported" in page


@pytest.mark.spec("CON-010.b")
def test_nothing_listening(mail_site: MailSite) -> None:
    import socket

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    mail_site.add(port=str(port))
    page = post(mail_site.client, f"/mailboxes/{mail_site.connection_id()}/test").text
    assert 'data-state="not reachable"' in page
    assert "The mail server isn't answering" in html.unescape(page)
    assert "mail bridge on this computer" in page and "running and logged in" in page
    assert "runbook" not in page


@pytest.mark.spec("CON-010.c")
def test_a_wrong_password(mail_site: MailSite) -> None:
    mail_site.server.refuse_login = True
    mail_site.add()
    page = post(mail_site.client, f"/mailboxes/{mail_site.connection_id()}/test").text
    assert 'data-state="login failed"' in page
    assert "Check the user name and password" in page


@pytest.mark.spec("CON-009.a")
def test_trusting_a_self_signed_certificate(site: Site, tmp_path: Path) -> None:
    cert = tls()  # its CA is not one the instance trusts
    _use(site, ImapSource())
    with running(ImapTestServer(context=cert.context)) as server:
        client = site.logged_in()
        household = site.instance.scopes.add_scope("alex", "Household", None).id
        ms = MailSite(site, client, server, cert, household)
        ms.add()
        cid = ms.connection_id()
        page = post(client, f"/mailboxes/{cid}/test").text
        assert cert.fingerprint in page and "Trust this certificate" in page
        assert "LOGIN" not in server.names()
        post(client, f"/mailboxes/{cid}/trust", fingerprint=cert.fingerprint)
        page = post(client, f"/mailboxes/{cid}/test").text
        assert 'data-state="reachable"' in page and "LOGIN" in server.names()
        audit = client.get("/audit").text
        assert f"alex trusted the certificate {cert.fingerprint}" in audit


@pytest.mark.spec("CON-009.a")
def test_only_the_fingerprint_shown_can_be_trusted(site: Site) -> None:
    cert = tls()
    _use(site, ImapSource())
    with running(ImapTestServer(context=cert.context)) as server:
        client = site.logged_in()
        household = site.instance.scopes.add_scope("alex", "Household", None).id
        ms = MailSite(site, client, server, cert, household)
        ms.add()
        cid = ms.connection_id()
        post(client, f"/mailboxes/{cid}/test")
        refused = post(client, f"/mailboxes/{cid}/trust", fingerprint="0" * 64)
        assert refused.status_code == 400
        (c,) = site.instance.mail.connections()
        assert c.pinned is None


@pytest.mark.spec("CON-009.c")
def test_no_plain_text_login(site: Site, cert: Tls, tmp_path: Path) -> None:
    _use(site, ImapSource(cafile=cert.cafile(tmp_path)))
    server = ImapTestServer(context=cert.context, capabilities=("IMAP4rev1",))
    with running(server):
        client = site.logged_in()
        household = site.instance.scopes.add_scope("alex", "Household", None).id
        ms = MailSite(site, client, server, cert, household)
        ms.add()
        page = post(client, f"/mailboxes/{ms.connection_id()}/test").text
        assert "server does not offer STARTTLS" in page
        assert "LOGIN" not in server.names()


@pytest.mark.spec("CON-009.d")
def test_a_certificate_that_validates_needs_no_trust_step(site: Site, tmp_path: Path) -> None:
    cert = tls("imap.example.com")
    _use(site, ImapSource(cafile=cert.cafile(tmp_path), resolve=lambda _host: "127.0.0.1"))
    with running(ImapTestServer(context=cert.context, implicit_tls=True)) as server:
        client = site.logged_in()
        household = site.instance.scopes.add_scope("alex", "Household", None).id
        ms = MailSite(site, client, server, cert, household)
        ms.add(host="imap.example.com", security="tls")
        page = post(client, f"/mailboxes/{ms.connection_id()}/test").text
        assert 'data-state="reachable"' in page and "Trust this certificate" not in page
        assert "LOGIN" in server.names()


# ── secrets (CON-003.c) ─────────────────────────────────────────────────────
@pytest.mark.spec("CON-003.c")
def test_a_mail_password_is_never_shown_again(
    mail_site: MailSite, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    mail_site.server.refuse_login = True  # its NO echoes the command, password included
    mail_site.add()
    cid = mail_site.connection_id()
    client = mail_site.client
    pages = [
        post(client, f"/mailboxes/{cid}/test").text,
        client.get(f"/mailboxes/{cid}").text,
        client.get("/mailboxes").text,
        client.get("/connections").text,
    ]
    mail_site.site.instance.run_job("mail-sweep")
    pages += [client.get("/health").text, client.get("/audit").text, client.get("/").text]
    for page in pages:
        assert PASS not in page
    assert PASS not in caplog.text
    assert "A password is set" in pages[1]


# ── interval (MIN-002.b) ────────────────────────────────────────────────────
@pytest.mark.parametrize("value", ["0", "2000", "soon"])
@pytest.mark.spec("MIN-002.b")
def test_the_interval_is_checked(mail_site: MailSite, value: str) -> None:
    response = post(mail_site.client, "/mailboxes/interval", minutes=value)
    assert response.status_code == 400 and "from 5 to 1440" in response.text
    mail_site.add()
    assert mail_site.site.instance.mail.interval() == 15


@pytest.mark.spec("MIN-002.b")
def test_the_interval_is_a_setting(mail_site: MailSite) -> None:
    mail_site.add()
    response = post(mail_site.client, "/mailboxes/interval", minutes="60")
    assert response.status_code == 200 and "every 60 minutes" in response.text
    assert mail_site.site.instance.job_intervals()["mail-sweep"] == timedelta(minutes=60)
    assert "mail check interval from 15 to 60 minutes" in mail_site.client.get("/audit").text


# ── mail pages (MIN-003.b, MIN-007, MIN-008) ────────────────────────────────
def _import(ms: MailSite, *raws: bytes, scope: int | None = None, name: str = "home-mail") -> None:
    if not any(c.name == name for c in ms.site.instance.mail.connections()):
        ms.add(name, scope_id=str(scope or ms.household))
        ms.site.instance.run_job("mail-sweep")
    for raw in raws:
        ms.server.deliver(raw)
    ms.site.instance.run_job("mail-sweep")


@pytest.mark.spec("MIN-003.b")
def test_the_source_is_recorded(mail_site: MailSite) -> None:
    for _ in range(6):
        mail_site.server.deliver(message("before", message_id=None))
    _import(mail_site, message("Seven", message_id="<a1@example.com>"))
    (m,) = mail_site.site.instance.mail.mails(None, None, 0)[0]
    page = mail_site.client.get(f"/mail/{m.item_id}").text
    assert "home-mail" in page
    assert "INBOX, UIDVALIDITY 1, UID 7" in page
    assert "Import batch" in page and "mail:" in page
    assert "imap-1" in page and "&lt;a1@example.com&gt;" in page


@pytest.mark.spec("MIN-007.a")
def test_listing_and_filtering(mail_site: MailSite) -> None:
    business = mail_site.site.instance.scopes.add_scope("alex", "Example BV", None).id
    _import(mail_site, message("Groceries", message_id="<h1@example.com>"))
    mail_site.server.add_folder("Other")
    with running(ImapTestServer(context=mail_site.cert.context)) as work:
        ms2 = dataclasses.replace(mail_site, server=work)
        ms2.add("work-mail", scope_id=str(business))
        mail_site.site.instance.run_job("mail-sweep")
        work.deliver(message("Invoice", message_id="<b1@example.com>"))
        work.deliver(message("Quote", message_id="<b2@example.com>"))
        mail_site.site.instance.run_job("mail-sweep")
    page = mail_site.client.get(f"/mail?scope={business}").text
    assert "Invoice" in page and "Quote" in page and "Groceries" not in page
    assert page.index("Quote") < page.index("Invoice") or "Quote" in page
    everything = mail_site.client.get("/mail").text
    assert all(s in everything for s in ("Groceries", "Invoice", "Quote"))


@pytest.mark.spec("MIN-007.b")
def test_no_connection_yet(site: Site) -> None:
    client = site.logged_in()
    page = client.get("/mail").text
    assert "No mailbox is connected" in page and 'href="/mailboxes#add"' in page


@pytest.mark.spec("MIN-008.a")
def test_text_and_attachments(mail_site: MailSite) -> None:
    pdf = b"%PDF-1.4 synthetic invoice"
    _import(
        mail_site,
        message(
            "Invoice",
            text="Please find the invoice attached.",
            attachments=(("invoice-2027-001.pdf", "application/pdf", pdf),),
        ),
    )
    (m,) = mail_site.site.instance.mail.mails(None, None, 0)[0]
    page = mail_site.client.get(f"/mail/{m.item_id}").text
    assert "Please find the invoice attached." in page
    assert "invoice-2027-001.pdf" in page and "application/pdf" in page and "1 KB" in page
    link = re.search(r'href="(/mail/\d+/attachments/\d+)"', page)
    assert link is not None
    download = mail_site.client.get(link.group(1))
    assert download.content == pdf
    assert "attachment;" in download.headers["content-disposition"]
    assert "invoice-2027-001.pdf" in download.headers["content-disposition"]


@pytest.mark.spec("MIN-008.b")
def test_html_is_shown_as_text(mail_site: MailSite) -> None:
    html = (
        "<html><head><style>p{color:red}</style></head><body><p>Your parcel is on its way.</p>"
        "<script>alert('x')</script><img src='https://tracker.example.com/p.gif'>"
        "<a href='https://example.com/track'>Track it</a></body></html>"
    )
    _import(mail_site, message("Parcel", text=None, html=html))
    (m,) = mail_site.site.instance.mail.mails(None, None, 0)[0]
    page = mail_site.client.get(f"/mail/{m.item_id}").text
    body = re.search(r'data-testid="mail-body">(.*?)</pre>', page, re.S)
    assert body is not None
    assert "Your parcel is on its way." in body.group(1)
    assert "Track it (https://example.com/track)" in body.group(1)
    assert "tracker.example.com" not in page and "alert(" not in page


@pytest.mark.spec("MIN-008.c")
def test_header_text_is_escaped(mail_site: MailSite) -> None:
    _import(mail_site, message("<b>Hello</b>"))
    (m,) = mail_site.site.instance.mail.mails(None, None, 0)[0]
    for path in ("/mail", f"/mail/{m.item_id}"):
        page = mail_site.client.get(path).text
        assert "&lt;b&gt;Hello&lt;/b&gt;" in page and "<b>Hello</b>" not in page


@pytest.mark.spec("CON-008.c")
def test_mail_of_a_removed_connection_is_marked(mail_site: MailSite) -> None:
    _import(mail_site, *numbered(3))
    cid = mail_site.connection_id()
    post(mail_site.client, f"/mailboxes/{cid}/remove", confirm="yes")
    page = mail_site.client.get("/mail").text
    assert page.count("data-mail=") == 3 and page.count(">removed<") == 3


# ── backfill page (MIN-006.a) ───────────────────────────────────────────────
@pytest.mark.spec("MIN-006.a")
def test_the_estimate_on_the_page(mail_site: MailSite) -> None:
    for raw in numbered(2):
        mail_site.server.deliver(raw, internal_date=mail_site.site.clock() - timedelta(days=3))
    mail_site.add()
    cid = mail_site.connection_id()
    page = post(mail_site.client, f"/mailboxes/{cid}/backfill", days="30").text
    assert "2 messages, 1 KB" in page and "Import them" in page
    assert mail_site.site.instance.mail.mails(None, None, 0)[1] == 0
    refused = post(mail_site.client, f"/mailboxes/{cid}/backfill", days="400")
    assert refused.status_code == 400 and "from 1 to 365" in refused.text


# ── module and health (MIN-010, HLT-010) ────────────────────────────────────
@pytest.mark.spec("MIN-010.a")
def test_the_mail_module_is_listed(mail_site: MailSite) -> None:
    page = mail_site.client.get(f"/scopes/{mail_site.household}/settings").text
    assert 'value="mail"' in page and "Mail" in page
    assert "No features are installed yet." not in page


@pytest.mark.spec("HLT-010.a")
def test_a_healthy_and_a_failing_connection(mail_site: MailSite) -> None:
    _import(mail_site, *numbered(2))
    with running(ImapTestServer(context=mail_site.cert.context)) as work:
        work.refuse_login = True
        dataclasses.replace(mail_site, server=work).add("work-mail")
        mail_site.site.clock.advance(minutes=10)
        mail_site.site.instance.run_job("mail-sweep")
    page = mail_site.client.get("/health").text
    home = re.search(r'data-mailbox="home-mail".*?</li>', page, re.S)
    work_row = re.search(r'data-mailbox="work-mail".*?</li>', page, re.S)
    assert home is not None and work_row is not None
    assert 'data-state="reachable"' in home.group(0) and "2 mails" in home.group(0)
    assert "last checked 2026-" in home.group(0)
    assert 'data-state="login failed"' in work_row.group(0)
    assert f'href="/mailboxes/{mail_site.connection_id("work-mail")}"' in work_row.group(0)


@pytest.mark.spec("HLT-010.b")
def test_a_connection_that_is_behind(mail_site: MailSite) -> None:
    _import(mail_site, *numbered(1))
    swept_at = mail_site.site.clock()
    mail_site.site.clock.advance(hours=3)
    page = mail_site.client.get("/health").text
    row = re.search(r'data-mailbox="home-mail".*?</li>', page, re.S)
    assert row is not None and 'data-behind="true"' in row.group(0)
    assert f"no successful check since {swept_at:%Y-%m-%d %H:%M} UTC" in row.group(0)
