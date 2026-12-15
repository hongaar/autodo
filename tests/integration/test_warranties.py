"""Warranties and receipts: a purchase that lasts becomes a thing with its proof of purchase and
the day its warranty ends (documents/warranties).

WRT-001.a/b, WRT-002.a/b/c, WRT-003.a, WRT-004.a, WRT-005.a/b, WRT-006.a, ARC-032.a, CFG-042.a/b,
CFG-043.a/b.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from autodo.archive import FileSource
from autodo.core.warranties import BOUGHT_ON, UNTIL
from autodo.ports.llm import ModelRequest
from tests.fixtures.assistant import item, level, scope
from tests.fixtures.followups import at
from tests.fixtures.llm import Rig, make_rig


class Extract:
    """A local model that answers ``document.extract_fields`` per file name, and keeps what the
    chat's model is sent."""

    def __init__(self) -> None:
        self.answers: dict[str, dict[str, Any]] = {}
        self.sent: list[str] = []

    def __call__(self, request: ModelRequest) -> dict[str, Any]:
        self.sent.append(request.input_json)
        if request.workload != "document.extract_fields":
            return {"folders": [], "confidence": 0.9}
        data = json.loads(request.input_json)
        name = data["file"]["name"]
        return {"confidence": 0.9, "title": name, **self.answers.get(name, {"type": "other"})}


@pytest.fixture
def rig(tmp_path: Path) -> Iterator[Rig]:
    made = make_rig(tmp_path / "state")
    yield made
    made.instance.close()


@pytest.fixture
def model(rig: Rig) -> Extract:
    found = Extract()
    rig.model("local-x", found)
    rig.add("local-x", "local")
    return found


def receipt(day: str, amount: str, item_name: str = "", **more: str) -> dict[str, Any]:
    answer: dict[str, Any] = {
        "type": "receipt",
        "date": day,
        "counterparty": "Coolblue",
        "amount": amount,
        "currency": "EUR",
    }
    if item_name:
        answer["item"] = item_name
    return answer | more


def file(rig: Rig, model: Extract, scope_id: int, name: str, answer: dict[str, Any]) -> int:
    """File a PDF that the model reads as ``answer``; the document's id."""
    model.answers[name] = answer
    source_id = item(rig, scope_id, f"Mail with {name}")
    summary = {"from": "shop@example.com", "subject": name, "date": "2026-11-02", "text": ""}
    data = name.encode()
    source = FileSource(source_id, name, name, "application/pdf", data, summary, "a receipt")
    rig.instance.archive.file("assistant", scope_id, source, "a paper came with a mail")
    (found,) = rig.instance.archive.documents_from(source_id)
    return found.item_id


def facts(rig: Rig, subject_id: int) -> dict[str, str]:
    with rig.instance.store.session() as session:
        return {
            f.fact_key or "": f.value or ""
            for f in session.subject_facts([subject_id], include_sensitive=True)
            if f.fact_key
        }


def subjects(rig: Rig) -> dict[str, tuple[int, str]]:
    return {
        r.subject.name: (r.subject.item_id, r.subject.kind)
        for r in rig.instance.subjects.subject_rows()
    }


def about(rig: Rig, document_id: int) -> list[int]:
    with rig.instance.store.session() as session:
        return [
            lk.to_item
            for lk in session.links_of(document_id)
            if lk.type == "about" and lk.from_item == document_id
        ]


def track_actions(rig: Rig) -> list[Any]:
    with rig.instance.store.session() as session:
        found = session.actions(tool="warranty.track")
    return sorted(found, key=lambda a: a.id)


# ── keys (WRT-001) ──────────────────────────────────────────────────────────
@pytest.mark.spec("WRT-001.a")
def test_the_keys_are_listed(rig: Rig) -> None:
    keys = {k.name: k for k in rig.instance.assistant.keys.all()}
    for name, label in ((BOUGHT_ON, "Bought on"), (UNTIL, "Under warranty until")):
        key = keys[name]
        assert (key.value_type.value, key.label, key.lead_days) == ("date", label, None)
        assert not (key.sensitive or key.identifying or key.redacted)


@pytest.mark.spec("WRT-001.b")
def test_no_card_on_today(rig: Rig) -> None:
    household = scope(rig)
    level(rig, household.id, "todo.create", "act_with_undo")
    rig.claimed.clock.now = at("2027-01-01")
    thing = rig.instance.subjects.create("user:alex", household.id, "Bosch dishwasher", "thing")
    assert thing is not None
    rig.instance.warranties.save("alex", thing, "2025-01-10", "2027-01-10")
    rig.instance.deadlines.check()
    assert rig.instance.todos.todos() == []


# ── a filed paper (WRT-002, WRT-005, WRT-006, ARC-032) ──────────────────────
@pytest.mark.spec("WRT-002.a", "ARC-032.a")
def test_a_dishwasher(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    doc = file(
        rig,
        model,
        household.id,
        "receipt-7712045.pdf",
        receipt("2026-11-02", "649.00", "Bosch dishwasher", item_kind="appliance"),
    )
    found = subjects(rig)
    thing, kind = found["Bosch dishwasher"]
    assert kind == "appliance"
    assert about(rig, doc) == [thing]
    assert facts(rig, thing) == {BOUGHT_ON: "2026-11-02", UNTIL: "2028-11-02"}
    (action,) = track_actions(rig)
    assert "proof of purchase" in (action.reason or "")


@pytest.mark.spec("ARC-032.a")
def test_a_date_that_does_not_parse_is_left_out(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    file(
        rig,
        model,
        household.id,
        "r.pdf",
        receipt("2026-11-02", "120.00", "Gazelle bike", warranty_until="someday"),
    )
    thing, kind = subjects(rig)["Gazelle bike"]
    assert kind == "thing"
    assert facts(rig, thing)[UNTIL] == "2028-11-02"


@pytest.mark.spec("WRT-002.b")
def test_small_and_passing_things_make_nothing(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    file(rig, model, household.id, "kettle.pdf", receipt("2026-11-02", "49.99", "Kettle"))
    file(rig, model, household.id, "trains.pdf", receipt("2026-11-02", "84.20"))
    assert subjects(rig) == {}
    assert track_actions(rig) == []


@pytest.mark.spec("WRT-002.c")
def test_undo(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    doc = file(
        rig, model, household.id, "d.pdf", receipt("2026-11-02", "649.00", "Bosch dishwasher")
    )
    thing, _ = subjects(rig)["Bosch dishwasher"]
    (action,) = track_actions(rig)
    rig.instance.assistant.undo("alex", action.id)
    assert subjects(rig) == {}
    assert facts(rig, thing) == {}
    assert about(rig, doc) == []
    assert rig.instance.archive.documents_from(rig.instance.archive.document(doc).source_item)


@pytest.mark.spec("WRT-005.a")
def test_two_years_by_law(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    file(rig, model, household.id, "a.pdf", receipt("2026-11-02", "649.00", "Bosch dishwasher"))
    file(rig, model, household.id, "b.pdf", receipt("2028-02-29", "300.00", "Miele vacuum"))
    found = subjects(rig)
    assert facts(rig, found["Bosch dishwasher"][0]) == {
        BOUGHT_ON: "2026-11-02",
        UNTIL: "2028-11-02",
    }
    assert facts(rig, found["Miele vacuum"][0]) == {BOUGHT_ON: "2028-02-29", UNTIL: "2030-02-28"}


@pytest.mark.spec("WRT-005.b")
def test_a_stated_warranty_wins(rig: Rig, model: Extract) -> None:
    business = scope(rig, "Business")
    file(
        rig,
        model,
        business.id,
        "laptop.pdf",
        receipt("2026-11-02", "1149.00", "Lenovo laptop", warranty_until="2029-11-02"),
    )
    thing, _ = subjects(rig)["Lenovo laptop"]
    assert facts(rig, thing)[UNTIL] == "2029-11-02"


@pytest.mark.spec("WRT-006.a")
def test_the_manual_joins_the_dishwasher(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    file(rig, model, household.id, "r.pdf", receipt("2026-11-02", "649.00", "Bosch dishwasher"))
    thing, _ = subjects(rig)["Bosch dishwasher"]
    before = facts(rig, thing)
    manual = file(
        rig,
        model,
        household.id,
        "manual.pdf",
        {"type": "manual", "item": "bosch dishwasher", "warranty_until": "2040-01-01"},
    )
    assert list(subjects(rig)) == ["Bosch dishwasher"]
    assert about(rig, manual) == [thing]
    assert facts(rig, thing) == before


# ── looking it up (WRT-003, WRT-004) ────────────────────────────────────────
@pytest.mark.spec("WRT-003.a")
def test_the_receipt_says_how_long(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    doc = file(
        rig, model, household.id, "r.pdf", receipt("2026-11-02", "649.00", "Bosch dishwasher")
    )
    found = rig.instance.warranties.of_thing(doc)
    assert found is not None
    thing, warranty = found
    assert (thing, warranty.until, warranty.by_law) == ("Bosch dishwasher", date(2028, 11, 2), True)


@pytest.mark.spec("WRT-004.a")
def test_the_chat_reads_the_warranty(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    file(rig, model, household.id, "r.pdf", receipt("2026-11-02", "649.00", "Bosch dishwasher"))
    thing, _ = subjects(rig)["Bosch dishwasher"]
    read = rig.instance.assistant.read(
        "subject.read", household.id, {"subject_id": thing}, "assistant"
    )
    assert "2028-11-02" in json.dumps(read)


# ── by hand (CFG-042, CFG-043) ──────────────────────────────────────────────
@pytest.mark.spec("CFG-042.a")
def test_the_warranty_part(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    doc = file(
        rig, model, household.id, "r.pdf", receipt("2026-11-02", "649.00", "Bosch dishwasher")
    )
    thing, _ = subjects(rig)["Bosch dishwasher"]
    found = rig.instance.warranties.warranty(thing)
    assert found is not None
    assert (found.bought_on, found.until, found.by_law) == (
        date(2026, 11, 2),
        date(2028, 11, 2),
        True,
    )
    assert (found.paper_id, found.shop, found.amount_minor, found.currency) == (
        doc,
        "Coolblue",
        64900,
        "EUR",
    )


@pytest.mark.spec("CFG-042.b")
def test_a_thing_without_a_warranty(rig: Rig) -> None:
    household = scope(rig)
    eneco = rig.instance.subjects.create("user:alex", household.id, "Eneco", "supplier")
    assert eneco is not None
    assert rig.instance.warranties.warranty(eneco) is None


@pytest.mark.spec("CFG-043.a")
def test_a_longer_warranty_from_the_maker(rig: Rig) -> None:
    household = scope(rig)
    thing = rig.instance.subjects.create("user:alex", household.id, "Bosch dishwasher", "thing")
    assert thing is not None
    rig.instance.warranties.save("alex", thing, "2026-11-02")
    assert rig.instance.warranties.warranty(thing).by_law  # type: ignore[union-attr]
    rig.instance.warranties.save("alex", thing, "2026-11-02", "2031-11-02")
    found = rig.instance.warranties.warranty(thing)
    assert found is not None
    assert (found.until, found.by_law) == (date(2031, 11, 2), False)
    last = track_actions(rig)[-1]
    assert last.actor == "user:alex"


@pytest.mark.spec("CFG-043.b")
def test_empty_means_by_law(rig: Rig) -> None:
    household = scope(rig)
    bike = rig.instance.subjects.create("user:alex", household.id, "Gazelle bike", "bike")
    assert bike is not None
    rig.instance.warranties.save("alex", bike, "2026-05-31", "")
    assert facts(rig, bike) == {BOUGHT_ON: "2026-05-31", UNTIL: "2028-05-31"}
