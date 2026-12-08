"""The File inbox page and where the inbox folder is shown (ingestion/file-inbox).

INB-002.a, INB-003.c, INB-005.a (the transaction page), INB-006.a/b. Synthetic files only.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.core.jobs import JobStatus
from tests.fixtures.html import attr, maybe, one, select, text
from tests.fixtures.inbox import Inboxed, inboxed
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tests.fixtures.synthetic.pdf import pdf
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]

PDF, XML = "application/pdf", "application/xml"


@dataclass
class InboxSite:
    i: Inboxed
    site: Site
    client: TestClient

    def upload(self, *files: tuple[str, bytes, str], scope: int | None = None) -> Any:
        return self.client.post(
            "/inbox",
            data={"scope_id": "" if scope is None else str(scope)},
            files=[("files", f) for f in files],
            headers={"Origin": ORIGIN},
        )


@pytest.fixture
def s(tmp_path: Path) -> Iterator[InboxSite]:
    with inboxed(tmp_path) as i:
        site = _site(i.instance, i.rig.claimed.clock)
        yield InboxSite(i, site, site.logged_in())


def two_entries(iban: str) -> bytes:
    return camt053(
        Statement(
            iban=iban,
            entries=[
                Entry("-12.00", "2027-01-03", "Example Grocer", description="Groceries"),
                Entry("50.00", "2027-01-25", "Example Customer", description="Payment 17"),
            ],
        )
    )


@pytest.mark.spec("INB-002.a")
def test_uploading_files_into_a_scope(s: InboxSite) -> None:
    i = s.i
    done = s.upload(
        ("invoice.pdf", pdf("Example Plumbing", "Invoice 2027-001"), PDF),
        ("statement.xml", two_entries(fake_iban()), XML),
        scope=i.bv,
    )
    assert done.status_code == 200, done.text
    assert "2 files were received." in done.text
    for name in ("invoice.pdf", "statement.xml"):
        row = i.row(name)
        assert (row.scope_id, row.uploaded_by) == (i.bv, "alex")
        assert i.instance.scopes.item(row.item_id).created_by == "user:alex"
    assert i.assign_requests == []


@pytest.mark.spec("INB-003.c")
def test_the_page_explains_there_is_no_folder_on_google_drive(s: InboxSite) -> None:
    s.i.connect_google()
    page = s.client.get("/inbox").text
    note = text(one(page, '[data-testid="no-inbox-folder"]'))
    assert "Google Drive shows autodo only the files it created" in note
    assert "upload form" in note
    assert maybe(page, '[data-testid="inbox-folder"]') is None
    status, message = s.i.sweep()
    assert status is JobStatus.SKIPPED and "has no inbox folder" in message


@pytest.mark.spec("INB-005.a")
def test_a_transaction_names_the_inbox_file(s: InboxSite) -> None:
    i = s.i
    iban = fake_iban()
    assert s.upload(("camt.xml", two_entries(iban), XML), scope=i.household).status_code == 200
    (account,) = i.instance.ledger.accounts()
    (tx, *_) = i.instance.ledger.transactions(account.id)
    page = s.client.get(f"/ledger/transactions/{tx.item_id}").text
    link = one(page, "[data-source-link]")
    assert text(link) == "camt.xml"
    assert attr(link, "href") == f"/inbox#file-{i.row('camt.xml').item_id}"
    assert "From the file inbox" in text(page)


@pytest.mark.spec("INB-006.a")
def test_the_page_lists_what_came_in(s: InboxSite) -> None:
    i = s.i
    i.connect_proton()
    letter = pdf("Example Municipality", "Letter 2027-03")
    s.upload(("letter.pdf", letter, PDF), scope=i.household)
    i.drop("statement.xml", two_entries(fake_iban()))
    i.rig.claimed.clock.advance(minutes=1)
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    i.rig.claimed.clock.advance(minutes=1)
    s.upload(("copy.pdf", letter, PDF), scope=i.household)
    assert attr(one(s.client.get("/documents").text, "[data-add-files]"), "href") == "/inbox"
    assert attr(one(s.client.get("/ledger").text, "[data-add-files]"), "href") == "/inbox"
    rows = select(s.client.get("/inbox").text, "[data-inbox-file]")
    assert [(attr(r, "data-inbox-file"), attr(r, "data-state")) for r in rows] == [
        ("copy.pdf", "duplicate"),
        ("statement.xml", "imported"),
        ("letter.pdf", "filed"),
    ]
    links = [attr(one(r, "[data-outcome-link]"), "href") for r in rows]
    (doc,) = i.instance.archive.documents_from(i.row("letter.pdf").item_id)
    (account,) = i.instance.ledger.accounts()
    assert links == [
        f"/inbox#file-{i.row('letter.pdf').item_id}",
        f"/ledger/accounts/{account.id}",
        f"/documents/{doc.item_id}",
    ]
    assert "uploaded by alex" in text(rows[0]) and "from the inbox folder" in text(rows[1])
    assert "Household" in text(rows[0])


@pytest.mark.spec("INB-006.b")
def test_where_the_inbox_folder_is(s: InboxSite) -> None:
    i = s.i
    client = s.client
    client.post(
        "/settings/cloud/connect",
        data={"driver": "proton_drive", "welcome": "1"},
        headers={"Origin": ORIGIN},
    )
    step = client.get("/welcome/cloud", follow_redirects=False)
    for _ in range(400):
        step = client.get("/welcome/cloud", follow_redirects=False)
        if step.status_code == 303:
            break
        time.sleep(0.025)
    assert step.headers["location"] == "/welcome/updates"
    vault = i.instance.keys.vault_id
    folder = f"/autodo/{vault}/inbox"
    for path in ("/welcome/updates", "/settings/cloud", "/inbox"):
        shown = text(one(client.get(path).text, '[data-testid="inbox-folder"]'))
        assert folder in shown, path
    inbox = client.get("/inbox").text
    assert text(one(inbox, '[data-testid="inbox-archive"]')) == f"{folder}/archive"
