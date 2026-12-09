"""Filing documents from mail: fields, idempotence, undo, contracts, pages (documents/archive).

ARC-001.a, ARC-002.a/b, ARC-003.a/b/c/e, ARC-004.a, ARC-005.a/b, ARC-013.a/b/c, MIN-010.c.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.archive import Filed, FileSource
from autodo.core.archive.fields import CONTRACT_END, FILE, FILED_FROM
from autodo.core.jobs import JobStatus
from autodo.core.llm.evals import packaged_eval_set
from autodo.core.objects import ObjectStore, object_name
from autodo.ports.archive import Document
from autodo.ports.assistant import State
from autodo.ports.scopes import Outcome
from tests.fixtures.followups import at, episodes, feedback, invoice_pdf
from tests.fixtures.synthetic.pdf import pdf
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]

PDF = "application/pdf"
INVOICE = {
    "type": "invoice",
    "title": "Invoice 2027-001",
    "date": "2027-01-20",
    "counterparty": "Example Plumbing",
    "amount": "123.45",
    "currency": "EUR",
}


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


@dataclass
class ArchiveSite:
    t: Triaged
    site: Site
    client: TestClient

    def file(self, subject: str, name: str, content: bytes, fields: dict[str, Any]) -> Document:
        """Deliver a ``document`` mail with one PDF and return what was filed from it."""
        t = self.t
        t.decisions[subject] = ("document", 0.9, "a document to keep")
        t.fields[name] = fields
        t.deliver(subject, attachments=((name, PDF, content),))
        status, text = t.sweep()
        assert status is JobStatus.SUCCEEDED, text
        (found,) = t.instance.archive.documents_from(t.mail(subject).item_id)
        return found


@pytest.fixture
def s(tmp_path: Path) -> Iterator[ArchiveSite]:
    with triaged(tmp_path) as t:
        t.add(tidy=False)
        site = _site(t.instance, t.rig.claimed.clock)
        yield ArchiveSite(t, site, site.logged_in())


def _filed_from(s: ArchiveSite, item_id: int) -> list[int]:
    with s.t.instance.store.session() as session:
        return [
            link.to_item
            for link in session.links_of(item_id)
            if link.type == FILED_FROM and link.from_item == item_id
        ]


def _filing(s: ArchiveSite, document: Document) -> int:
    with s.t.instance.store.session() as session:
        found = session.actions(states=[State.APPLIED], limit=100)
    (action,) = [
        a for a in found if a.tool == FILE and (a.result or {}).get("item_id") == document.item_id
    ]
    return action.id


# ── a filed document (ARC-001) ──────────────────────────────────────────────
@pytest.mark.spec("ARC-001.a")
def test_a_filed_invoice(s: ArchiveSite) -> None:
    found = s.file("Invoice", "invoice-2027-001.pdf", invoice_pdf(), INVOICE)
    assert (found.doc_type, found.amount_minor, found.currency) == ("invoice", 12345, "EUR")
    assert found.counterparty == "Example Plumbing"
    assert found.date is not None and found.date.isoformat() == "2027-01-20"
    assert found.finance_candidate and found.scope_id == s.t.household
    instance = s.t.instance
    store = ObjectStore(instance.backend, instance.keys)
    assert store.get(found.object_sha) == invoice_pdf()
    blob = instance.backend.get(object_name(instance.keys, found.object_sha))
    assert b"Example Plumbing" not in blob and b"%PDF" not in blob


# ── idempotence and undo (ARC-002) ──────────────────────────────────────────
@pytest.mark.spec("ARC-002.a")
def test_filing_twice_files_once(s: ArchiveSite) -> None:
    found = s.file("Invoice", "invoice-2027-001.pdf", invoice_pdf(), INVOICE)
    mail_id = s.t.mail("Invoice").item_id
    again = FileSource(mail_id, found.file_key, found.filename, PDF, invoice_pdf(), {})
    state, _ = s.t.instance.archive.file("assistant", s.t.household, again, "again", ())
    assert state is Filed.DONE
    assert [d.item_id for d in s.t.instance.archive.documents_from(mail_id)] == [found.item_id]
    assert _filed_from(s, found.item_id) == [mail_id]


@pytest.mark.spec("ARC-002.b")
def test_undo_removes_the_document_not_the_file(s: ArchiveSite) -> None:
    found = s.file("Invoice", "invoice-2027-001.pdf", invoice_pdf(), INVOICE)
    action_id = _filing(s, found)
    assert s.t.instance.assistant.action(action_id).state is State.APPLIED
    s.t.instance.assistant.undo("alex", action_id)
    assert s.t.instance.archive.documents() == []
    assert "Invoice 2027-001" not in s.client.get("/documents").text
    store = ObjectStore(s.t.instance.backend, s.t.instance.keys)
    assert store.get(found.object_sha) == invoice_pdf()


# ── the workload (ARC-003) ──────────────────────────────────────────────────
@pytest.mark.spec("ARC-003.a")
def test_fields_from_the_answer(s: ArchiveSite) -> None:
    found = s.file("Invoice", "invoice-2027-001.pdf", invoice_pdf(), INVOICE)
    assert (found.amount_minor, found.currency, found.review) == (12345, "EUR", None)
    (request,) = s.t.file_requests
    assert "Total: EUR 123.45" in request["file"]["text"]
    assert request["file"]["name"] == "invoice-2027-001.pdf"
    sent = "\n".join(r.input_json for r in s.t.rig.factory.models["local-a"].received)
    assert "%PDF" not in sent and "/Helvetica" not in sent


@pytest.mark.spec("ARC-003.b")
def test_an_unsure_answer_files_without_fields(s: ArchiveSite) -> None:
    unsure = s.file("Unsure", "unsure.pdf", invoice_pdf(), {**INVOICE, "confidence": 0.3})
    odd = s.file("Odd", "odd.pdf", pdf("Total 12,3.4"), {**INVOICE, "amount": "12,3.4"})
    for found in (unsure, odd):
        assert (found.doc_type, found.amount_minor, found.currency) == ("other", None, None)
        assert (found.counterparty, found.date, found.end_date) == (None, None, None)
        assert found.review
    page = s.client.get(f"/documents/{odd.item_id}").text
    assert "data-review" in page


@pytest.mark.spec("ARC-003.e")
def test_amounts_use_the_currency_decimals(s: ArchiveSite) -> None:
    yen = s.file("Yen", "yen.pdf", invoice_pdf(), {**INVOICE, "amount": "1500", "currency": "JPY"})
    dinar = s.file(
        "Dinar", "kwd.pdf", invoice_pdf(), {**INVOICE, "amount": "12.345", "currency": "KWD"}
    )
    assert (yen.amount_minor, yen.currency, yen.review) == (1500, "JPY", None)
    assert (dinar.amount_minor, dinar.currency, dinar.review) == (12345, "KWD", None)
    assert 'value="1500"' in s.client.get(f"/documents/{yen.item_id}").text
    assert 'value="12.345"' in s.client.get(f"/documents/{dinar.item_id}").text
    excess = s.file("Excess", "excess.pdf", invoice_pdf(), {**INVOICE, "amount": "1.234"})
    unknown = s.file("Unknown", "xyz.pdf", invoice_pdf(), {**INVOICE, "currency": "XYZ"})
    for found in (excess, unknown):
        assert (found.doc_type, found.amount_minor, found.currency) == ("other", None, None)
        assert found.review


@pytest.mark.spec("ARC-003.c")
def test_the_eval_set_covers_every_type(s: ArchiveSite) -> None:
    cases = packaged_eval_set("document.extract_fields")
    assert cases is not None
    for doc_type in ("invoice", "receipt", "contract", "statement", "policy", "letter", "other"):
        assert sum(c.expect.get("type") == doc_type for c in cases) >= 2
    assert "@example.com" in json.dumps([c.input for c in cases])
    s.t.rig.sets["document.extract_fields"] = cases
    (local,) = s.t.rig.llm.connections()
    outcome = s.t.rig.llm.run_evals("alex", local.id)
    assert outcome.status is JobStatus.SUCCEEDED, outcome.message
    assert "document.extract_fields" in outcome.message, outcome.message


# ── VAT lines in the extraction (ARC-013) ───────────────────────────────────
SALE = {
    **INVOICE,
    "amount": "121.00",
    "direction": "sales",
    "vat_lines": [{"rate": "21%", "kind": "domestic", "net": "100.00", "vat": "21.00"}],
}


@pytest.mark.spec("ARC-013.a")
def test_direction_and_vat_lines_from_the_answer(s: ArchiveSite) -> None:
    s.t.places["Sale"] = s.t.bv
    found = s.file("Sale", "invoice-2027-101.pdf", pdf("Invoice 2027-101", "Total 121.00"), SALE)
    assert found.scope_id == s.t.bv
    with s.t.instance.store.session() as session:
        kept = session.extracted_vat(found.item_id)
    assert kept == {
        "direction": "sales",
        "lines": [{"rate_bp": 2100, "kind": "domestic", "net": 10000, "vat": 2100}],
    }
    (request,) = s.t.file_requests
    assert "Dutch BV, quarterly BTW" in request["scope_context"]


@pytest.mark.spec("ARC-013.c")
def test_vat_lines_use_the_document_currency_decimals(s: ArchiveSite) -> None:
    yen_line = {"rate": "10%", "kind": "domestic", "net": "1100", "vat": "110"}
    yen = s.file(
        "Yen VAT",
        "yen-vat.pdf",
        invoice_pdf(),
        {**SALE, "amount": "1210", "currency": "JPY", "vat_lines": [yen_line]},
    )
    excess_line = {"rate": "21%", "kind": "domestic", "net": "100.00", "vat": "21.005"}
    excess = s.file(
        "Excess VAT", "excess-vat.pdf", invoice_pdf(), {**SALE, "vat_lines": [excess_line]}
    )
    with s.t.instance.store.session() as session:
        kept_yen = session.extracted_vat(yen.item_id)
        kept_excess = session.extracted_vat(excess.item_id)
    assert yen.amount_minor == 1210
    assert kept_yen == {
        "direction": "sales",
        "lines": [{"rate_bp": 1000, "kind": "domestic", "net": 1100, "vat": 110}],
    }
    assert kept_excess is not None
    assert "lines" not in kept_excess
    assert "21.005" in kept_excess["error"]


@pytest.mark.spec("ARC-013.b")
def test_the_eval_set_covers_every_vat_kind() -> None:
    cases = packaged_eval_set("document.extract_fields")
    assert cases is not None
    for direction in ("sales", "purchase"):
        for kind in ("domestic", "reverse charge", "EU", "outside EU"):
            found = [
                c
                for c in cases
                if c.expect.get("direction") == direction
                and any(line["kind"] == kind for line in c.expect.get("vat_lines") or [])
            ]
            assert len(found) >= 2, (direction, kind)


# ── contracts (ARC-004) ─────────────────────────────────────────────────────
@pytest.mark.spec("ARC-004.a")
def test_a_contract_with_an_end_date(s: ArchiveSite) -> None:
    s.site.clock.now = at("2027-01-15")
    s.client = s.site.logged_in()
    contract = {"type": "contract", "title": "Energy contract", "end_date": "2027-03-01"}
    text = pdf("Energy contract", "End date: 1 March 2027")
    found = s.file("Your energy contract", "energy-contract.pdf", text, contract)
    with s.t.instance.store.session() as session:
        facts = [f for f in session.keyed_facts() if f.fact_key == CONTRACT_END]
    (fact,) = facts
    assert (fact.scope_id, fact.value) == (s.t.household, "2027-03-01")
    with s.t.instance.store.session() as session:
        assert session.document_fact(found.item_id) == fact.item_id
        item = session.get_item(fact.item_id)
    assert item is not None and item.source == f"document:{found.item_id}"
    page = s.client.get("/deadlines").text
    row = re.search(rf'data-deadline="{fact.item_id}" data-state="([a-z]+)"', page)
    assert row is not None and row[1] == "upcoming"
    following = s.t.instance.todos.following(fact.item_id)
    assert [t.title for t in following] == ["Decide on renewal: Energy contract"]
    (todo,) = following
    assert todo.due is not None and todo.due.isoformat() == "2027-03-01"
    assert sorted(s.t.instance.todos.followed_items(todo.item_id)) == sorted(
        [fact.item_id, found.item_id]
    )
    assert [t.item_id for t in s.t.instance.todos.following(found.item_id)] == [todo.item_id]


@pytest.mark.spec("TDO-004.b")
def test_the_contract_is_shown_inline(s: ArchiveSite) -> None:
    s.site.clock.now = at("2027-01-15")
    s.client = s.site.logged_in()
    contract = {
        "type": "contract",
        "title": "Energy contract",
        "date": "2026-03-01",
        "end_date": "2027-03-01",
    }
    found = s.file("Your energy contract", "energy-contract.pdf", pdf("Energy contract"), contract)
    (todo,) = s.t.instance.todos.following(found.item_id)
    page = s.client.get(f"/todos/{todo.item_id}").text
    block = re.search(rf'data-followed="{found.item_id}".*?</section>', page, re.S)
    assert block is not None
    shown = " ".join(re.sub(r"<[^>]+>", " ", block[0]).split())
    assert "Energy contract" in shown and "contract" in shown and "2026-03-01" in shown
    assert f'href="/documents/{found.item_id}"' in block[0]


# ── the pages (ARC-005) ─────────────────────────────────────────────────────
@pytest.mark.spec("ARC-005.a")
def test_listing_and_filtering(s: ArchiveSite) -> None:
    s.file("Invoice", "invoice.pdf", invoice_pdf(), INVOICE)
    s.file("Contract", "contract.pdf", pdf("A contract"), {"type": "contract", "title": "Lease"})
    s.file("Letter", "letter.pdf", pdf("A letter"), {"type": "letter", "title": "Road works"})
    every = s.client.get("/documents").text
    assert sorted(re.findall(r"data-document-title>([^<]*)<", every)) == [
        "Invoice 2027-001",
        "Lease",
        "Road works",
    ]
    finance = s.client.get("/documents?type=finance").text
    assert re.findall(r"data-document-title>([^<]*)<", finance) == ["Invoice 2027-001"]
    letters = s.client.get(f"/documents?type=letter&scope={s.t.household}").text
    assert re.findall(r"data-document-title>([^<]*)<", letters) == ["Road works"]


@pytest.mark.spec("ARC-005.b")
def test_correcting_a_field(s: ArchiveSite) -> None:
    found = s.file("Invoice", "invoice.pdf", invoice_pdf(), INVOICE)
    assert found.call_id is not None
    page = s.client.get(f"/documents/{found.item_id}").text
    assert 'value="123.45"' in page and "data-download" in page and "data-source-link" in page
    form = {**INVOICE, "amount": "123.40", "end_date": ""}
    assert post(s.client, f"/documents/{found.item_id}", **form).status_code == 200
    now = s.t.instance.archive.document(found.item_id)
    assert (now.amount_minor, now.currency) == (12340, "EUR")
    found_episodes = [
        e for e in episodes(s.t.instance, s.t.household) if e.item_id == found.item_id
    ]
    assert [e.outcome for e in found_episodes] == [Outcome.CORRECTED]
    assert feedback(s.t.instance, found.call_id) == [("alex", "disagree")]
    cases = s.t.rig.llm.personal_cases()
    assert [(c.workload, c.expect.get("amount")) for c in cases] == [
        ("document.extract_fields", "123.40")
    ]
    download = s.client.get(f"/documents/{found.item_id}/file")
    assert download.status_code == 200 and download.content == invoice_pdf()


# ── the workloads on the AI tasks page (MIN-010.c) ──────────────────────────
@pytest.mark.spec("MIN-010.c")
def test_the_modules_workloads(s: ArchiveSite) -> None:
    page = s.client.get("/workloads").text
    for name in ("mail.triage", "mail.extract_actions", "document.extract_fields"):
        assert f'data-workload="{name}"' in page
    llm = s.t.instance.llm
    for name, module in (
        ("mail.triage", "mail"),
        ("mail.extract_actions", "mail"),
        ("document.extract_fields", "archive"),
    ):
        assert llm.registry.get(name) is not None
        declared = s.t.instance.scopes.modules.modules[module]
        assert name in [w.name for w in declared.workloads]
