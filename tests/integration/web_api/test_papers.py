"""The Papers API: folders across areas, the year switch, Just in, adding and one paper opened
(ARC-017 to ARC-021, change redesign-papers). Every file and name is synthetic."""

from __future__ import annotations

import dataclasses
import warnings
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo.adapters.web.app import create_web_app
from autodo.archive import FileSource
from autodo.core.assistant.links import CONFIRMED
from autodo.core.jobs import JobStatus
from autodo.core.reconciliation import PAYS
from autodo.core.todos.rules import FOLLOWS_UP
from autodo.ports.scopes import Outcome
from autodo.ports.todos import TodoState
from tests.fixtures.folders import folder_id
from tests.fixtures.inbox import Inboxed, inboxed
from tests.fixtures.sheet_events import follow_up
from tests.fixtures.site import ORIGIN, make_site
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tests.fixtures.synthetic.pdf import pdf

PDF = "application/pdf"
H = {"Origin": ORIGIN}


@dataclasses.dataclass
class P:
    i: Inboxed
    client: TestClient

    @property
    def instance(self) -> Any:
        return self.i.instance

    def at(self, day: str) -> None:
        self.i.rig.claimed.clock.now = datetime.fromisoformat(f"{day}T09:00:00").replace(tzinfo=UTC)

    def folder(self, scope: int, path: str) -> int:
        return folder_id(self.instance, scope, path)

    def paper(
        self, scope: int, title: str, folder: str, dated: str | None = None, **more: Any
    ) -> int:
        """A paper filed through the inbox, read by the fake model as told."""
        name = f"{title.lower().replace(' ', '-').replace(',', '')}.pdf"
        self.i.fields[name] = {
            "type": "invoice",
            "title": title,
            "date": dated or "",
            "folder": folder.replace("/", " / "),
            **more,
        }
        (got,) = self.i.upload((name, PDF, pdf("Synthetic paper", title)), scope=scope)
        (doc,) = self.instance.archive.documents_from(got.item_id)
        return doc.item_id

    def get(self, path: str, **query: Any) -> Any:
        answer = self.client.get(
            f"/api{path}", params={k: v for k, v in query.items() if v is not None}
        )
        assert answer.status_code == 200, answer.text
        return answer.json()


@pytest.fixture
def p(tmp_path: Path) -> Iterator[P]:
    with inboxed(tmp_path) as i:
        claimed = i.rig.claimed
        claimed.clock.now = datetime(2026, 12, 9, 9, 0, tzinfo=UTC)
        site = make_site(claimed.instance, claimed.clock)  # pyright: ignore[reportArgumentType]
        app = create_web_app(site.context())
        client = TestClient(
            app, base_url=ORIGIN, client=("127.0.0.1", 50000), follow_redirects=False
        )
        assert site.login(client).status_code == 200  # type: ignore[attr-defined]
        made = P(i, client)
        made.at("2026-12-09")
        yield made


# ── ARC-017 folders across areas ──────────────────────────────────────────────────
@pytest.mark.spec("ARC-017.a")
def test_the_same_folder_of_two_areas_is_one_tile(p: P) -> None:
    p.folder(p.i.household, "Bills")
    p.folder(p.i.bv, "bills")
    for n in range(3):
        p.paper(p.i.household, f"Household bill {n}", "Bills", f"2026-0{n + 1}-10")
    for n in range(2):
        p.paper(p.i.bv, f"Business bill {n}", "bills", f"2026-0{n + 4}-10")
    home = p.get("/papers", year="2026")
    bills = [t for t in home["folders"] if t["id"] == "bills"]
    assert bills == [{"id": "bills", "name": "Bills", "count": 5}]
    only = p.get("/papers", year="2026", area=p.i.bv)
    assert [t["count"] for t in only["folders"] if t["id"] == "bills"] == [2]
    inside = p.get("/papers/folders/bills", year="2026")
    assert len(inside["papers"]) == 5 and inside["parent"] is None
    assert {r["area"] for r in inside["papers"]} == {p.i.household, p.i.bv}


@pytest.mark.spec("ARC-017.b")
def test_a_subfolder_knows_its_parent(p: P) -> None:
    p.folder(p.i.household, "Bills/Energy")
    p.paper(p.i.household, "Example Energy bill", "Bills/Energy", "2026-11-01")
    bills = p.get("/papers/folders/bills")
    assert bills["subfolders"] == [{"id": "bills/energy", "name": "Energy", "count": 1}]
    energy = p.get("/papers/folders/bills/energy")
    assert energy["name"] == "Energy"
    assert energy["parent"] == {"id": "bills", "name": "Bills"}
    assert [r["folder"] for r in energy["papers"]] == ["Bills / Energy"]
    assert p.client.get("/api/papers/folders/nowhere").status_code == 404


# ── ARC-042 empty folders are no tiles ─────────────────────────────────────────────
@pytest.mark.spec("ARC-042.a")
def test_an_empty_folder_is_no_tile(p: P) -> None:
    p.folder(p.i.household, "Letters")
    p.folder(p.i.household, "Bills/Water")
    paper = p.paper(p.i.household, "Example Energy bill", "Bills", "2026-11-01")
    assert [t["name"] for t in p.get("/papers")["folders"]] == ["Bills"]
    assert p.get("/papers/folders/bills")["subfolders"] == []
    places = [f["path"] for f in p.get(f"/papers/{paper}")["folders"]]
    assert "Letters" in places and "Bills / Water" in places


@pytest.mark.spec("ARC-042.b")
def test_a_folder_with_papers_of_another_year_stays(p: P) -> None:
    p.folder(p.i.household, "Bills")
    p.paper(p.i.household, "Old bill", "Bills", "2025-05-01")
    folders = p.get("/papers", year="2026")["folders"]
    assert folders == [{"id": "bills", "name": "Bills", "count": 0}]


# ── ARC-018 the year switch ───────────────────────────────────────────────────────
@pytest.mark.spec("ARC-018.a")
def test_older_holds_every_year_before_last(p: P) -> None:
    p.folder(p.i.household, "Letters")
    p.at("2026-12-01")
    march = p.paper(p.i.household, "Letter of March", "Letters", "2026-03-01")
    june = p.paper(p.i.household, "Letter of June", "Letters", "2025-06-20")
    old = p.paper(p.i.household, "Old letter", "Letters", "2023-01-10")
    p.at("2026-12-08")
    undated = p.paper(p.i.household, "Undated letter", "Letters")
    p.at("2026-12-09")
    assert p.get("/papers")["years"] == ["2026", "2025", "older"]

    def ids(year: str | None) -> set[int]:
        return {int(r["id"]) for r in p.get("/papers/folders/letters", year=year)["papers"]}

    assert ids("2026") == {march, undated}
    assert ids("2025") == {june}
    assert ids("older") == {old}
    assert ids(None) == {march, june, old, undated}
    counts = {y: p.get("/papers", year=y)["folders"][0]["count"] for y in ("2026", "2025", "older")}
    assert counts == {"2026": 2, "2025": 1, "older": 1}
    assert p.client.get("/api/papers", params={"year": "2019"}).status_code == 422


# ── ARC-019 Just in ───────────────────────────────────────────────────────────────
@pytest.mark.spec("ARC-019.a")
def test_just_in_lists_the_five_newest(p: P) -> None:
    p.folder(p.i.household, "Receipts")
    p.at("2026-11-20")
    p.paper(
        p.i.household,
        "Receipt from November",
        "Receipts",
        "2026-11-20",
        amount="12.00",
        currency="EUR",
    )
    made = []
    for n in range(7):
        p.at(f"2026-12-0{n + 3}")
        made.append(
            p.paper(
                p.i.household,
                f"Receipt {n}",
                "Receipts",
                f"2026-12-0{n + 3}",
                amount="9.50",
                currency="EUR",
            )
        )
    p.at("2026-12-09")
    fresh = p.get("/papers")["just_in"]
    assert [int(r["id"]) for r in fresh] == list(reversed(made))[:5]
    assert all(r["fact"] and "9.50" in r["fact"] for r in fresh)
    assert fresh[0]["folder"] == "Receipts"


# ── ARC-020 adding a paper ────────────────────────────────────────────────────────
def add(p: P, data: bytes, area: int | None, name: str = "eneco-november.pdf") -> Any:
    query: dict[str, Any] = {"name": name}
    if area is not None:
        query["area"] = area
    answer = p.client.post(
        "/api/papers", params=query, content=data, headers={"Origin": ORIGIN, "Content-Type": PDF}
    )
    assert answer.status_code == 200, answer.text
    return answer.json()


@pytest.mark.spec("ARC-020.a", "ARC-020.b")
def test_adding_reads_then_files_and_a_duplicate_is_named(p: P) -> None:
    p.folder(p.i.household, "Bills/Energy")
    p.i.fields["eneco-november.pdf"] = {
        "type": "invoice",
        "title": "Eneco, bill for November",
        "counterparty": "Eneco",
        "folder": "Bills / Energy",
    }
    data = pdf("Eneco", "Bill November 2026")
    first = add(p, data, p.i.household)
    assert first["state"] == "reading"
    filed = p.get(f"/papers/added/{first['id']}")
    assert filed["state"] == "filed"
    assert (filed["area"], filed["folder"]) == (p.i.household, "Bills / Energy")
    paper = filed["paper"]
    assert p.get(f"/papers/{paper}")["row"]["title"] == "Eneco, bill for November"

    again = add(p, data, p.i.household)
    assert again["state"] == "duplicate" and again["paper"] == paper
    assert len(p.instance.archive.documents()) == 1


def test_adding_in_all_areas_starts_in_the_default_area(p: P) -> None:
    p.i.fields["letter.pdf"] = {"type": "letter", "title": "A letter"}
    got = add(p, pdf("Example Municipality", "A letter"), None, "letter.pdf")
    filed = p.get(f"/papers/added/{got['id']}")
    assert filed["state"] == "filed" and filed["area"] == p.i.household


# ── ARC-021 a paper, opened ───────────────────────────────────────────────────────
@pytest.mark.spec("ARC-021.a")
def test_a_paper_opened_and_corrected(p: P) -> None:
    instance = p.instance
    p.folder(p.i.household, "Bills/Energy")
    name = "bill-november.pdf"
    p.i.fields[name] = {
        "type": "invoice",
        "title": "Eneco, bill for November",
        "counterparty": "Eneco",
        "amount": "142.10",
        "currency": "EUR",
        "date": "2026-12-01",
        "folder": "Bills / Energy",
    }
    at = instance.attribution("alex")
    with instance.store.session() as session:
        mail = session.add_item(p.i.household, "mail", "Mail from Eneco", "imap", "alex", at)
    data = pdf("Eneco", "Bill November 2026")
    source = FileSource(
        mail,
        "attachment-1",
        name,
        PDF,
        data,
        {"from": "Eneco", "subject": "Bill", "date": "2026-12-08", "text": ""},
    )
    instance.archive.file("alex", p.i.household, source, "the bill came with the mail from Eneco")
    (doc,) = instance.archive.documents_from(mail)
    with instance.store.session() as session:
        paid = session.add_item(
            p.i.household, "transaction", "Direct debit Eneco", "import", "alex", at
        )
        session.add_link(paid, doc.item_id, PAYS, 1000, CONFIRMED, at)

    opened = p.get(f"/papers/{doc.item_id}")
    read = {f["key"]: f["value"] for f in opened["read"]}
    assert read["amount"] == "€142.10" and read["who"] == "Eneco"
    assert opened["corrected"] == []
    assert {(x["place"], x["title"]) for x in opened["linked"]} == {
        ("mail", "Mail from Eneco"),
        ("money", "Direct debit Eneco"),
    }
    assert opened["where"] == {
        "where": "Household, Bills, Energy",
        "why": "the bill came with the mail from Eneco",
        "labels": [],
        "moved_to": None,
    }
    assert opened["kind"] == "pdf"
    shown = p.client.get(opened["file"])
    assert shown.status_code == 200 and shown.content == data
    assert shown.headers["content-type"] == PDF
    assert shown.headers["content-disposition"] == "inline; filename*=UTF-8''bill-november.pdf"

    fixed = p.client.put(
        f"/api/papers/{doc.item_id}/read/amount",
        json={"value": "124.10"},
        headers={"Origin": ORIGIN},
    )
    assert fixed.status_code == 200, fixed.text
    after = fixed.json()
    assert {f["key"]: f["value"] for f in after["read"]}["amount"] == "€124.10"
    assert after["corrected"] == ["amount"]
    assert instance.archive.document(doc.item_id).amount_minor == 12410
    with instance.store.session() as session:
        episodes = session.episodes([p.i.household], 0, 50)
    assert any(e.outcome == Outcome.CORRECTED for e in episodes)
    refused = p.client.put(
        f"/api/papers/{doc.item_id}/read/colour", json={"value": "red"}, headers={"Origin": ORIGIN}
    )
    assert refused.status_code == 422


@pytest.mark.spec("WRT-003.a")
def test_the_receipt_says_how_long(p: P) -> None:
    instance = p.instance
    name = "receipt-7712045.pdf"
    p.i.fields[name] = {
        "type": "receipt",
        "title": "Coolblue, receipt 7712045",
        "counterparty": "Coolblue",
        "amount": "649.00",
        "currency": "EUR",
        "date": "2026-11-02",
        "item": "Bosch dishwasher",
        "item_kind": "appliance",
    }
    at = instance.attribution("alex")
    with instance.store.session() as session:
        mail = session.add_item(p.i.household, "mail", "Mail from Coolblue", "imap", "alex", at)
    summary = {"from": "Coolblue", "subject": "Order", "date": "2026-11-02", "text": ""}
    data = pdf("Coolblue", "Receipt 7712045")
    source = FileSource(mail, "attachment-1", name, PDF, data, summary)
    instance.archive.file("alex", p.i.household, source, "the receipt came with the mail")
    (doc,) = instance.archive.documents_from(mail)
    opened = p.get(f"/papers/{doc.item_id}")
    assert opened["warranty"] == {
        "thing": "Bosch dishwasher",
        "until": "2028-11-02",
        "by_law": True,
    }


@pytest.mark.spec("ARC-030.a")
def test_a_papers_todos_come_with_it(p: P) -> None:
    instance = p.instance
    p.folder(p.i.household, "Bills/Health")
    paper = p.paper(p.i.household, "Dentist, bill 2026-1187", "Bills/Health", "2026-11-12")
    open_one = instance.todos.add("alex", p.i.household, "Pay the dentist", due="2026-12-09")
    done_one = instance.todos.add("alex", p.i.household, "File the dentist bill")
    at = instance.attribution("alex")
    with instance.store.session() as session:
        for todo in (open_one, done_one):
            session.add_link(todo, paper, FOLLOWS_UP, 1000, CONFIRMED, at)
    instance.todos.set_state("alex", done_one, TodoState.DONE)

    opened = p.get(f"/papers/{paper}")

    assert [(c["id"], c["title"]) for c in opened["todos"]] == [
        (f"todo:{open_one}", "Pay the dentist")
    ]


@pytest.mark.spec("BRF-025.b")
def test_a_papers_question_comes_with_it(p: P) -> None:
    instance = p.instance
    p.folder(p.i.household, "Home")
    paper = p.paper(p.i.household, "Bakker Dakwerken, invoice", "Home", "2026-11-12")
    other = p.paper(p.i.household, "Eneco, bill for November", "Home", "2026-11-12")
    todo = instance.todos.add("alex", p.i.household, "Pay the roofer")
    with instance.store.session() as session:
        session.add_link(todo, paper, FOLLOWS_UP, 1000, CONFIRMED, instance.attribution("alex"))
    asked = instance.chat.raise_question(
        p.i.household, "Home or business?", paper, answers=("Home", "Business")
    )

    opened = p.get(f"/papers/{paper}")

    assert [(c["id"], c["title"]) for c in opened["questions"]] == [
        (f"question:{asked}", "Home or business?")
    ]
    assert [a["label"] for a in opened["questions"][0]["answers"]] == ["Home", "Business"]
    assert [c["id"] for c in opened["todos"]] == [f"todo:{todo}"]
    assert p.get(f"/papers/{other}")["questions"] == []


@pytest.mark.spec("BRF-025.d")
def test_a_papers_question_put_off_is_off_the_paper(p: P) -> None:
    instance = p.instance
    p.at("2026-12-09")
    p.folder(p.i.household, "Home")
    paper = p.paper(p.i.household, "Bakker Dakwerken, invoice", "Home", "2026-11-12")
    asked = instance.chat.raise_question(p.i.household, "Home or business?", paper)
    card = f"question:{asked}"
    assert [c["id"] for c in p.get(f"/papers/{paper}")["questions"]] == [card]

    instance.today.later("alex", card, "tomorrow")
    assert p.get(f"/papers/{paper}")["questions"] == []

    p.at("2026-12-10")
    assert [c.id for c in instance.today.cards()] == [card]
    assert [c.id for c in instance.today.asking(paper)] == [card]


@pytest.mark.spec("ARC-040.a")
def test_a_papers_events_come_with_it(p: P) -> None:
    p.folder(p.i.household, "School")
    paper = p.paper(p.i.household, "De Regenboog, trip form", "School", "2026-12-09")
    made = follow_up(p.instance, paper, p.i.household)

    opened = p.get(f"/papers/{paper}")

    assert [(e["id"], e["title"]) for e in opened["events"]] == [
        (str(made["museum"]), "Museum trip"),
        (str(made["dinner"]), "Christmas dinner at school"),
    ]


@pytest.mark.spec("WEB-003.c")
def test_a_paper_opens_on_its_own_page_under_its_name(p: P) -> None:
    paper = p.paper(p.i.household, "Example Energy bill", "Bills", "2026-11-01")
    answer = p.client.get(f"/api/papers/{paper}/file")
    assert answer.status_code == 200
    assert answer.headers["content-type"] == PDF
    csp = answer.headers["content-security-policy"]
    assert "default-src 'self'" in csp and "frame-ancestors 'none'" in csp
    assert answer.headers["x-frame-options"] == "DENY"
    disposition = answer.headers["content-disposition"]
    assert disposition.startswith("inline; filename*=UTF-8''") and disposition.endswith(".pdf")
    assert answer.headers["x-content-type-options"] == "nosniff"
    assert "no-store" in answer.headers["cache-control"]


@pytest.mark.spec("WEB-003.d")
@pytest.mark.parametrize(
    ("name", "mime"),
    [
        ("page.html", "text/html"),
        ("drawing.svg", "image/svg+xml"),
        ("helper.js", "text/javascript"),
        ("notes.xml", "application/xml"),
    ],
)
def test_a_paper_that_could_run_code_is_only_downloaded(p: P, name: str, mime: str) -> None:
    instance = p.instance
    p.i.fields[name] = {"type": "other", "title": "Synthetic page", "folder": "Mail"}
    at = instance.attribution("alex")
    with instance.store.session() as session:
        mail = session.add_item(p.i.household, "mail", "Mail from a stranger", "imap", "alex", at)
    data = b"<script>alert(1)</script>"
    summary = {"from": "Someone", "subject": "Look", "date": "2026-12-08", "text": ""}
    source = FileSource(mail, "attachment-1", name, mime, data, summary)
    instance.archive.file("alex", p.i.household, source, "it came with the mail")
    (doc,) = instance.archive.documents_from(mail)
    answer = p.client.get(f"/api/papers/{doc.item_id}/file")
    assert answer.status_code == 200
    assert answer.content == data
    assert answer.headers["content-type"] == "application/octet-stream"
    assert answer.headers["content-disposition"].startswith("attachment")
    csp = answer.headers["content-security-policy"]
    assert "sandbox" in csp and "frame-ancestors 'none'" in csp
    assert answer.headers["x-frame-options"] == "DENY"
    assert p.get(f"/papers/{doc.item_id}")["kind"] == "other"


@pytest.mark.spec("WEB-003.d")
def test_a_photo_and_a_text_paper_are_still_shown(p: P) -> None:
    instance = p.instance
    at = instance.attribution("alex")
    with instance.store.session() as session:
        mail = session.add_item(p.i.household, "mail", "Mail with a note", "imap", "alex", at)
    summary = {"from": "Someone", "subject": "Note", "date": "2026-12-08", "text": ""}
    for key, name, mime in (("a", "note.txt", "text/plain"), ("b", "photo.png", "image/png")):
        p.i.fields[name] = {"type": "other", "title": f"Synthetic {key}", "folder": "Mail"}
        source = FileSource(mail, key, name, mime, b"synthetic", summary)
        instance.archive.file("alex", p.i.household, source, "it came with the mail")
    for doc in instance.archive.documents_from(mail):
        answer = p.client.get(f"/api/papers/{doc.item_id}/file")
        assert answer.headers["content-disposition"].startswith("inline; filename*=UTF-8''")
        assert answer.headers["content-type"].split(";")[0] in ("text/plain", "image/png")
        assert "frame-ancestors 'none'" in answer.headers["content-security-policy"]


# ── ARC-025 moving and removing a paper ──────────────────────────────────────────
@pytest.mark.spec("ARC-025.a")
def test_the_api_moves_a_paper_into_a_new_folder_and_back(p: P) -> None:
    p.folder(p.i.household, "Bills/Energy")
    paper = p.paper(p.i.household, "Eneco, bill for November", "Bills/Energy", "2026-12-01")
    opened = p.get(f"/papers/{paper}")
    assert {(f["path"], f["parent"], f["roomy"]) for f in opened["folders"]} == {
        ("Bills", None, True),
        ("Bills / Energy", "Bills", True),
    }
    moved = p.client.put(f"/api/papers/{paper}/folder", json={"folder": "Bills / Water"}, headers=H)
    assert moved.status_code == 200, moved.text
    assert moved.json()["came_from"] == "Bills / Energy"
    assert moved.json()["paper"]["row"]["folder"] == "Bills / Water"
    assert p.instance.archive.tree(p.i.household).find("Bills / Energy") is None
    with p.instance.store.session() as session:
        episodes = session.episodes([p.i.household], 0, 50)
    assert [e.outcome for e in episodes if e.item_id == paper] == [Outcome.CORRECTED]
    back = p.client.put(
        f"/api/papers/{paper}/folder", json={"folder": "Bills / Energy", "back": True}, headers=H
    )
    assert back.json()["paper"]["row"]["folder"] == "Bills / Energy"


def test_the_api_moves_a_paper_to_another_area_and_back(p: P) -> None:
    """ARC-027: without a folder it keeps its path; picking one puts it there; undo returns it."""
    p.folder(p.i.household, "Bills/Health")
    p.folder(p.i.bv, "Receipts/Costs")
    paper = p.paper(p.i.household, "Linde, bill 2026-1187", "Bills/Health", "2026-11-12")
    areas = {f["area"] for f in p.get(f"/papers/{paper}")["folders"]}
    assert areas == {p.i.household, p.i.bv}
    url = f"/api/papers/{paper}/folder"
    moved = p.client.put(url, json={"area": p.i.bv}, headers=H)
    assert moved.status_code == 200, moved.text
    assert (moved.json()["came_from"], moved.json()["came_from_area"]) == (
        "Bills / Health",
        p.i.household,
    )
    row = moved.json()["paper"]["row"]
    assert (row["area"], row["folder"]) == (p.i.bv, "Bills / Health")
    again = p.client.put(url, json={"area": p.i.bv, "folder": "Receipts / Costs"}, headers=H)
    assert again.json()["paper"]["row"]["folder"] == "Receipts / Costs"
    assert p.instance.archive.tree(p.i.bv).find("Bills") is None
    back = p.client.put(
        url, json={"area": p.i.household, "folder": "Bills / Health", "back": True}, headers=H
    )
    row = back.json()["paper"]["row"]
    assert (row["area"], row["folder"]) == (p.i.household, "Bills / Health")
    unknown = p.client.put(url, json={"area": 9999}, headers=H)
    assert unknown.status_code == 422
    assert unknown.json()["error"]["fields"] == {"area": "unknown"}


@pytest.mark.spec("ARC-025.b")
def test_the_api_removes_a_letter_and_undoes_it(p: P) -> None:
    paper = p.paper(p.i.household, "Road works", "Letters", "2026-12-01", type="letter")
    assert p.get(f"/papers/{paper}")["keep_until"] is None
    removed = p.client.delete(f"/api/papers/{paper}", headers=H)
    assert removed.status_code == 200, removed.text
    assert p.client.get(f"/api/papers/{paper}").status_code == 404
    assert p.instance.archive.tree(p.i.household).find("Letters") is None
    undone = p.client.post(f"/api/papers/removed/{removed.json()['action']}/undo", headers=H)
    assert undone.status_code == 200, undone.text
    assert p.get(f"/papers/{paper}")["row"]["folder"] == "Letters"


@pytest.mark.spec("ARC-025.c")
def test_a_business_record_says_until_when_it_is_kept(p: P) -> None:
    paper = p.paper(p.i.household, "Eneco, bill for November", "Bills", "2026-12-01")
    assert p.get(f"/papers/{paper}")["keep_until"] == "2033-12-31"
    refused = p.client.delete(f"/api/papers/{paper}", headers=H)
    assert refused.status_code == 409
    assert p.get(f"/papers/{paper}")["row"]["folder"] == "Bills"


@pytest.mark.spec("ARC-025.d")
def test_the_api_refuses_a_move_to_no_possible_place(p: P) -> None:
    paper = p.paper(p.i.household, "Eneco, bill for November", "Bills", "2026-12-01")
    wrong = p.client.put(f"/api/papers/{paper}/folder", json={"folder": "Pets / Dogs"}, headers=H)
    assert wrong.status_code == 422
    assert p.get(f"/papers/{paper}")["row"]["folder"] == "Bills"


# ── ARC-026, ARC-028 Inbox folder files that need a look ──────────────────────────
def broken_statement() -> bytes:
    entries = [Entry("-12.00", "2026-12-03", "Example Grocer", description="Groceries")]
    return camt053(Statement(iban=fake_iban(), entries=entries, closing="9999.99"))


def at_hour(p: P, day: str, hour: int) -> None:
    p.i.rig.claimed.clock.now = datetime.fromisoformat(f"{day}T{hour:02}:00:00").replace(tzinfo=UTC)


def inbox_world(p: P) -> dict[str, int]:
    """ARC-026.a's Inbox folder files, all into Household; today is 2026-12-09."""
    i = p.i
    i.connect_proton()
    p.folder(i.household, "Letters")
    at_hour(p, "2026-12-01", 9)
    i.drop("Old statement.xml", broken_statement())
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    at_hour(p, "2026-12-07", 9)
    i.drop("Statement Q4.xml", broken_statement())
    fine = pdf("Example Supplier", "Fine")
    i.drop("fine.pdf", fine)
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    i.drop("fine again.pdf", fine)
    at_hour(p, "2026-12-08", 10)
    i.places["Scan 10 Dec.pdf"] = (i.bv, 0.3)
    i.fields["Scan 10 Dec.pdf"] = {"type": "letter", "title": "Parking permit", "folder": "Letters"}
    i.drop("Scan 10 Dec.pdf", pdf("Example Municipality", "Parking permit"))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    at_hour(p, "2026-12-08", 12)
    chosen = i.rig.pause()
    i.drop("quote.pdf", pdf("Example Builder", "Quote"))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    i.rig.resume(chosen)
    i.upload(("upload.xml", "application/xml", broken_statement()), scope=i.household)
    p.at("2026-12-09")
    return {
        name: i.row(name).item_id for name in ("Statement Q4.xml", "Scan 10 Dec.pdf", "quote.pdf")
    }


def looks(p: P, area: int | None = None) -> list[tuple[str, str]]:
    return [(x["name"], x["kind"]) for x in p.get("/papers", area=area)["inbox"]]


@pytest.mark.spec("ARC-026.a")
def test_what_needs_a_look(p: P) -> None:
    ids = inbox_world(p)
    home = p.get("/papers")["inbox"]
    assert [(x["name"], x["kind"]) for x in home] == [
        ("quote.pdf", "waiting"),
        ("Scan 10 Dec.pdf", "check"),
        ("Statement Q4.xml", "not_added"),
    ]
    waiting, check, statement = home
    assert (waiting["id"], waiting["area"], waiting["paper"]) == (
        str(ids["quote.pdf"]),
        p.i.household,
        None,
    )
    (doc,) = p.instance.archive.documents_from(ids["Scan 10 Dec.pdf"])
    assert (check["paper"], check["folder"]) == (str(doc.item_id), "Letters")
    assert (statement["statement"], check["statement"]) == (True, False)
    assert looks(p, p.i.bv) == []


def answer(p: P, file: int, area: int, undo: str | None = None) -> Any:
    got = p.client.put(
        f"/api/papers/inbox/{file}/area", json={"area": area, "undo": undo}, headers=H
    )
    assert got.status_code == 200, got.text
    return got.json()


@pytest.mark.spec("ARC-028.a")
def test_yes_keeps_it_where_it_is(p: P) -> None:
    scan = inbox_world(p)["Scan 10 Dec.pdf"]
    (doc,) = p.instance.archive.documents_from(scan)
    done = answer(p, scan, p.i.household)
    assert done["came_from"] == p.i.household
    scopes = p.instance.scopes
    assert (scopes.item(scan).scope_id, scopes.item(doc.item_id).scope_id) == (p.i.household,) * 2
    assert ("Scan 10 Dec.pdf", "check") not in looks(p)
    again = p.client.put(f"/api/papers/inbox/{scan}/area", json={"area": p.i.household}, headers=H)
    assert again.status_code == 409
    answer(p, scan, done["came_from"], undo=done["mark"])
    assert ("Scan 10 Dec.pdf", "check") in looks(p)


@pytest.mark.spec("ARC-028.b")
def test_another_area_moves_it_with_its_paper(p: P) -> None:
    scan = inbox_world(p)["Scan 10 Dec.pdf"]
    (doc,) = p.instance.archive.documents_from(scan)
    archive, scopes = p.instance.archive, p.instance.scopes
    assert archive.tree(p.i.bv).find("Letters") is None
    done = answer(p, scan, p.i.bv)
    assert (scopes.item(scan).scope_id, scopes.item(doc.item_id).scope_id) == (p.i.bv,) * 2
    moved = archive.document(doc.item_id)
    assert archive.tree(p.i.bv).path(moved.folder_id) == "Letters"
    assert ("Scan 10 Dec.pdf", "check") not in looks(p)
    answer(p, scan, done["came_from"], undo=done["mark"])
    back = archive.document(doc.item_id)
    assert (scopes.item(scan).scope_id, back.scope_id) == (p.i.household,) * 2
    assert archive.tree(p.i.household).path(back.folder_id) == "Letters"
    assert ("Scan 10 Dec.pdf", "check") in looks(p)
    unknown = p.client.put(f"/api/papers/inbox/{scan}/area", json={"area": 9999}, headers=H)
    assert unknown.status_code == 422
