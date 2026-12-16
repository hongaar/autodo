"""Cards from mail: bookings with what to have at hand, and bills or receipts in the mail's text.

MTR-036.a/b/c, MTR-037.a/b/c.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from autodo.core.jobs import JobStatus
from autodo.core.llm.evals import packaged_eval_set
from autodo.ports.events import AtHand
from autodo.settings.region import TIME_ZONE_SETTING
from tests.fixtures.followups import invoice_pdf
from tests.fixtures.triage import Triaged, triaged

PDF = "application/pdf"


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/Amsterdam")
        made.add(tidy=False)
        yield made


def _sweep(t: Triaged) -> None:
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text


def _stay(**more: Any) -> dict[str, Any]:
    return {
        "title": "Casa Example, Lisbon",
        "day": "2026-12-19",
        "last_day": "2026-12-26",
        "start": "",
        "end": "",
        "change": "new",
        "confidence": 0.9,
    } | more


# ── bookings (MTR-036) ──────────────────────────────────────────────────────
@pytest.mark.spec("MTR-036.a")
def test_a_stay_from_a_booking_mail(t: Triaged) -> None:
    subject = "Booking confirmed"
    t.gists[subject] = "Your stay in Lisbon from 19 to 26 December is confirmed."
    t.events[subject] = [
        _stay(
            copy=[{"label": "Booking reference", "value": "5531907"}],
            link="https://stays.example.com/trips",
            link_label="Open the booking",
        )
    ]
    t.deliver(subject)
    _sweep(t)
    (found,) = t.instance.events.events()
    assert (found.when.day.isoformat(), found.when.last_day.isoformat()) == (
        "2026-12-19",
        "2026-12-26",
    )
    assert found.at_hand == AtHand(
        None,
        (("Booking reference", "5531907"),),
        "https://stays.example.com/trips",
        "Open the booking",
    )
    assert t.instance.events.sources(found.item_id) == [t.mail(subject).item_id]


@pytest.mark.spec("MTR-036.b")
def test_a_bad_detail_is_left_out(t: Triaged) -> None:
    subject = "Your parcel arrives Wednesday"
    t.gists[subject] = "Your washing machine comes on Wednesday 9 December."
    t.events[subject] = [
        {
            "title": "Washing machine delivery",
            "day": "2026-12-09",
            "start": "13:00",
            "end": "17:00",
            "change": "new",
            "confidence": 0.9,
            "link": "javascript:alert(1)",
            "link_label": "Track it",
            "copy": [{"label": "Tracking code", "value": "EX1234567890"}],
        }
    ]
    t.deliver(subject)
    _sweep(t)
    (found,) = t.instance.events.events()
    assert found.at_hand.copy == (("Tracking code", "EX1234567890"),)
    assert found.at_hand.link is None and found.at_hand.link_label is None


@pytest.mark.spec("MTR-036.c")
def test_the_eval_set_covers_bookings() -> None:
    cases = packaged_eval_set("mail.extract_actions") or []
    bookings = [
        c
        for c in cases
        if any(
            e.get("last_day") or c.input["mail"]["subject"] in BOOKINGS
            for e in c.expect.get("events", [])
        )
    ]
    assert len(bookings) >= 8
    assert {c.language for c in bookings} >= {"en", "nl"}
    assert any(e.get("last_day") for c in bookings for e in c.expect["events"])
    assert any("Tracking code" in c.input["mail"]["text"] for c in bookings)
    assert any(len(c.expect["events"]) == 2 for c in bookings)  # a flight, one event per leg


BOOKINGS = {
    "Booking confirmed",
    "Your e-ticket",
    "Your train tickets",
    "Your car is reserved",
    "Your parcel arrives Thursday",
    "Your tickets",
    "Bevestiging van je verblijf",
    "Je e-ticket",
    "Je pakket komt morgen",
}


# ── bills and receipts in the mail's text (MTR-037) ─────────────────────────
@pytest.mark.spec("MTR-037.a")
def test_an_order_confirmation_in_the_text(t: Triaged) -> None:
    subject = "Your order 4471"
    t.records.add(subject)
    t.fields[f"{subject}.txt"] = {
        "type": "receipt",
        "title": "Order 4471",
        "date": "2026-11-02",
        "counterparty": "Example Shop",
        "amount": "649.00",
        "currency": "EUR",
        "item": "Bosch dishwasher",
        "item_kind": "appliance",
    }
    t.deliver(subject, text="Order 4471: Bosch dishwasher, EUR 649.00. Paid.")
    _sweep(t)
    (paper,) = t.instance.archive.documents_from(t.mail(subject).item_id)
    assert paper.item_id
    names = {r.subject.name for r in t.instance.subjects.subject_rows()}
    assert "Bosch dishwasher" in names


@pytest.mark.spec("MTR-037.b")
def test_an_attachment_goes_first(t: Triaged) -> None:
    subject = "Invoice 2026-118"
    t.decisions[subject] = ("action", 0.9, "a bill to pay")
    t.records.add(subject)
    t.deliver(subject, attachments=(("invoice.pdf", PDF, invoice_pdf()),))
    _sweep(t)
    (paper,) = t.instance.archive.documents_from(t.mail(subject).item_id)
    assert t.file_requests[-1]["file"]["name"] == "invoice.pdf"
    assert paper.item_id


@pytest.mark.spec("MTR-037.c")
def test_not_a_record(t: Triaged) -> None:
    subject = "Your order has shipped"
    t.deliver(subject)
    _sweep(t)
    assert t.instance.archive.documents_from(t.mail(subject).item_id) == []
    assert any(
        c.expect.get("record") is True for c in packaged_eval_set("mail.triage") or []
    )
