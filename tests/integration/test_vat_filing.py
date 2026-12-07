"""VAT lines stored from the extraction when a mail's invoice is filed (accounting/vat-reporting).

VAT-005.a, VAT-006.a/b. Every value is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from autodo.core.jobs import JobStatus
from autodo.ports.archive import Document
from autodo.ports.assistant import ASSISTANT, State
from autodo.vat import SET_LINES
from tests.fixtures.synthetic.pdf import pdf
from tests.fixtures.triage import Triaged, triaged

PDF = "application/pdf"
SALE: dict[str, Any] = {
    "type": "invoice",
    "title": "Invoice 2027-101",
    "date": "2027-01-20",
    "counterparty": "Example Customer",
    "amount": "121.00",
    "currency": "EUR",
    "direction": "sales",
    "vat_lines": [{"rate": "21%", "kind": "domestic", "net": "100.00", "vat": "21.00"}],
}


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as found:
        found.add(tidy=False)
        assert found.instance.assistant  # declares the modules (SCP-004)
        found.instance.scopes.set_modules("alex", found.bv, False, ["vat"])
        yield found


def _file(t: Triaged, subject: str, name: str, fields: dict[str, Any], scope: int) -> Document:
    t.places[subject] = scope
    t.decisions[subject] = ("document", 0.9, "a document to keep")
    t.fields[name] = fields
    t.deliver(subject, attachments=((name, PDF, pdf(subject, "Total 121.00")),))
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    (found,) = t.instance.archive.documents_from(t.mail(subject).item_id)
    return found


def _set_lines(t: Triaged) -> list[Any]:
    with t.instance.store.session() as session:
        found = session.actions(states=[State.APPLIED], limit=200)
    return [a for a in found if a.tool == SET_LINES]


@pytest.mark.spec("VAT-005.a")
def test_lines_from_the_extraction(t: Triaged) -> None:
    found = _file(t, "Sale", "invoice-2027-101.pdf", SALE, t.bv)
    with t.instance.store.session() as session:
        state = session.vat_state(found.item_id)
    assert state is not None and state.direction == "sales" and state.review is None
    assert [(x.rate_bp, x.net, x.vat) for x in state.lines] == [(2100, 10000, 2100)]
    (action,) = _set_lines(t)
    assert action.actor == ASSISTANT
    workloads = [r.workload for r in t.rig.factory.models["local-a"].received]
    filing = [w for w in workloads if w.startswith(("document.", "vat."))]
    assert filing == ["document.extract_fields"]


@pytest.mark.spec("VAT-006.a")
def test_an_unsure_or_inconsistent_answer_stores_nothing(t: Triaged) -> None:
    unsure = _file(t, "Unsure", "unsure.pdf", {**SALE, "confidence": 0.3}, t.bv)
    odd = _file(
        t,
        "Odd",
        "odd.pdf",
        {
            **SALE,
            "amount": "121.00",
            "vat_lines": [
                {"rate": "21%", "kind": "domestic", "net": "99.17", "vat": "20.83"},
            ],
        },
        t.bv,
    )
    for document in (unsure, odd):
        with t.instance.store.session() as session:
            state = session.vat_state(document.item_id)
        assert state is not None and state.lines == () and state.review
    assert _set_lines(t) == []


@pytest.mark.spec("VAT-006.b")
def test_nothing_stored_outside_a_filing_scope(t: Triaged) -> None:
    found = _file(t, "Sale", "invoice-2027-101.pdf", SALE, t.household)
    assert found.scope_id == t.household
    with t.instance.store.session() as session:
        assert session.vat_state(found.item_id) is None
    assert _set_lines(t) == []
