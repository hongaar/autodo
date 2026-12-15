"""ID papers that run out: keys, deadlines, reading a scan, finding its holder (documents/identity-
documents).

IDD-001.a/b/c, IDD-002.a/b/c, IDD-003.a, IDD-004.a/b.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from autodo.archive import FileSource
from autodo.core.identity import ID_KEYS, LEAD_DAYS
from autodo.ports.llm import ModelRequest
from autodo.ports.todos import TodoState
from tests.fixtures.assistant import item, level, scope
from tests.fixtures.followups import at
from tests.fixtures.llm import SUMMARY, Rig, make_rig, summary
from tests.fixtures.synthetic.identity import number, passport, scan

EXPIRY = "id_document.passport.expiry"
NUMBER = "id_document.passport.number"


class Extract:
    """A local model that answers ``document.extract_fields`` and keeps what it was sent."""

    def __init__(self) -> None:
        self.sent: list[str] = []

    def __call__(self, request: ModelRequest) -> dict[str, Any]:
        if request.workload != "document.extract_fields":
            return {"folders": [], "confidence": 0.9}
        self.sent.append(request.input_json)
        data = json.loads(request.input_json)
        return {"confidence": 0.9, "type": "other", "title": data["file"]["name"]}


def _extracting(rig: Rig) -> Extract:
    model = Extract()
    rig.model("local-x", model)
    rig.add("local-x", "local")
    return model


@pytest.fixture
def rig(tmp_path: Path) -> Iterator[Rig]:
    made = make_rig(tmp_path / "state")
    yield made
    made.instance.close()


@pytest.fixture
def model(rig: Rig) -> Extract:
    return _extracting(rig)


def file_scan(rig: Rig, scope_id: int, text: str, name: str = "scan.jpg") -> int:
    """File a scan whose OCR text is ``text``; the document's id."""
    source_id = item(rig, scope_id, f"Upload {name}")
    summary = {"from": "alex", "subject": name, "date": "2026-12-11", "text": ""}
    source = FileSource(source_id, name, name, "image/jpeg", name.encode(), summary, text)
    rig.instance.archive.file("user:alex", scope_id, source, "a file you added", by="user:alex")
    (found,) = rig.instance.archive.documents_from(source_id)
    return found.item_id


def facts(rig: Rig, subject_id: int) -> dict[str, str]:
    with rig.instance.store.session() as session:
        return {
            f.fact_key or "": f.value or ""
            for f in session.subject_facts([subject_id], include_sensitive=True)
            if f.fact_key
        }


def names(rig: Rig) -> list[str]:
    return sorted(r.subject.name for r in rig.instance.subjects.subject_rows())


def about(rig: Rig, document_id: int) -> list[int]:
    with rig.instance.store.session() as session:
        return [
            lk.to_item
            for lk in session.links_of(document_id)
            if lk.type == "about" and lk.from_item == document_id
        ]


def subject_named(rig: Rig, name: str) -> int:
    (found,) = [r.subject for r in rig.instance.subjects.subject_rows() if r.subject.name == name]
    return found.item_id


# ── keys (IDD-001) ──────────────────────────────────────────────────────────
@pytest.mark.spec("IDD-001.a")
def test_the_keys_are_listed(rig: Rig) -> None:
    keys = {k.name: k for k in rig.instance.assistant.keys.all()}
    for paper, label in (
        ("passport", "Renew passport"),
        ("id_card", "Renew ID card"),
        ("driving_licence", "Renew driving licence"),
    ):
        expiry = keys[f"id_document.{paper}.expiry"]
        assert (expiry.value_type.value, expiry.label, expiry.lead_days) == ("date", label, 120)
        assert not expiry.sensitive
        held = keys[f"id_document.{paper}.number"]
        assert held.value_type.value == "identifier"
        assert held.sensitive and held.identifying and held.redacted
    assert len([k for k in keys if k.startswith("id_document.")]) == len(ID_KEYS) == 6


@pytest.mark.spec("IDD-001.b")
def test_a_card_on_today_four_months_ahead(rig: Rig) -> None:
    assert LEAD_DAYS == 120
    household = scope(rig)
    level(rig, household.id, "todo.create", "act_with_undo")
    rig.claimed.clock.now = at("2026-12-02")
    noor = rig.instance.subjects.create("user:alex", household.id, "Noor", "child")
    assert noor is not None
    rig.instance.id_papers.save("alex", noor, "passport", "2027-04-02")
    rig.instance.deadlines.check()
    fact = _fact_id(rig, noor, EXPIRY)
    assert rig.instance.todos.following(fact) == []
    rig.claimed.clock.now = at("2026-12-03")
    rig.instance.deadlines.check()
    (todo,) = rig.instance.todos.following(fact)
    assert todo.title == "Renew passport: Noor"
    assert todo.due == date(2027, 4, 2)


def _fact_id(rig: Rig, subject_id: int, key: str) -> int:
    with rig.instance.store.session() as session:
        (found,) = [
            f
            for f in session.subject_facts([subject_id], include_sensitive=True)
            if f.fact_key == key
        ]
    return found.item_id


@pytest.mark.spec("IDD-001.c")
def test_a_number_never_reaches_a_model(rig: Rig) -> None:
    household = scope(rig)
    held = number(7)
    noor = rig.instance.subjects.create("user:alex", household.id, "Noor", "person")
    assert noor is not None
    rig.instance.id_papers.save("alex", noor, "passport", "2027-04-02", held)
    cloud = rig.model("cloud-a", summary())
    rig.add("cloud-a", "cloud", key="sk-synthetic")
    rig.call(SUMMARY.name, {"subject": "Form", "body": f"Passport {held} for the trip"})
    read = rig.instance.assistant.read(
        "subject.read", household.id, {"subject_id": noor}, "assistant"
    )
    rig.call(SUMMARY.name, {"subject": "Subject", "body": json.dumps(read)})
    sent = [r.input_json for r in cloud.received]
    assert len(sent) == 2
    assert all(held not in s for s in sent)
    body = json.loads(sent[0])["body"]
    assert body.startswith("Passport [") and body.endswith("] for the trip")


# ── a scan (IDD-002, IDD-003) ───────────────────────────────────────────────
@pytest.mark.spec("IDD-002.a")
def test_a_scan_of_a_new_holder(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    held = number(1)
    doc = file_scan(rig, household.id, scan(passport("Visser", "Noor", date(2027, 4, 2), held)))
    assert names(rig) == ["Noor Visser"]
    noor = subject_named(rig, "Noor Visser")
    assert rig.instance.subjects.subject(noor).kind == "person"
    assert facts(rig, noor) == {EXPIRY: "2027-04-02", NUMBER: held}
    assert about(rig, doc) == [noor]
    with rig.instance.store.session() as session:
        (stored,) = session.actions(tool="id_paper.store")
    assert "machine-readable lines" in stored.reason
    assert held not in json.dumps(rig.instance.assistant.describe(stored))


@pytest.mark.spec("IDD-002.b")
def test_a_renewed_passport(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    level(rig, household.id, "todo.create", "act_with_undo")
    rig.claimed.clock.now = at("2027-01-10")
    file_scan(rig, household.id, scan(passport("Visser", "Noor", date(2027, 4, 2), number(1))))
    noor = subject_named(rig, "Noor Visser")
    (old,) = rig.instance.todos.following(_fact_id(rig, noor, EXPIRY))
    assert old.title == "Renew passport: Noor Visser"
    new = number(2)
    file_scan(
        rig, household.id, scan(passport("Visser", "Noor", date(2037, 3, 20), new)), "new.jpg"
    )
    assert names(rig) == ["Noor Visser"]
    assert facts(rig, noor) == {EXPIRY: "2037-03-20", NUMBER: new}
    assert rig.instance.todos.todo(old.item_id).state is TodoState.DONE


@pytest.mark.spec("IDD-002.c")
def test_a_bad_check_digit(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    zone = passport("Visser", "Noor", date(2027, 4, 2), number(1), wrong=True)
    doc = file_scan(rig, household.id, scan(zone))
    assert names(rig) == []
    assert about(rig, doc) == []
    with rig.instance.store.session() as session:
        assert session.actions(tool="id_paper.store") == []


@pytest.mark.spec("IDD-003.a")
def test_the_extraction_never_sees_the_lines(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    held = number(1)
    zone = passport("Visser", "Noor", date(2027, 4, 2), held)
    file_scan(rig, household.id, scan(zone, "Kingdom of the Netherlands"))
    (sent,) = model.sent
    text = json.loads(sent)["file"]["text"]
    assert "Kingdom of the Netherlands" in text
    assert held not in sent and "<<" not in sent


# ── the holder (IDD-004) ────────────────────────────────────────────────────
@pytest.mark.spec("IDD-004.a")
def test_a_first_name_already_known(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    noor = rig.instance.subjects.create("user:alex", household.id, "Noor", "child")
    assert noor is not None
    held = number(1)
    file_scan(rig, household.id, scan(passport("Visser", "Noor", date(2027, 4, 2), held)))
    assert names(rig) == ["Noor"]
    assert facts(rig, noor) == {EXPIRY: "2027-04-02", NUMBER: held}


@pytest.mark.spec("IDD-004.b")
def test_the_full_name_wins_and_two_matches_make_a_new_one(rig: Rig, model: Extract) -> None:
    household = scope(rig)
    subjects = rig.instance.subjects
    for name in ("Noor", "Noor Visser", "Sam", "Sam"):
        subjects.create("user:alex", household.id, name, "person")
    file_scan(rig, household.id, scan(passport("Visser", "Noor", date(2027, 4, 2), number(1))))
    file_scan(
        rig, household.id, scan(passport("Jansen", "Sam", date(2030, 1, 5), number(2))), "b.jpg"
    )
    assert EXPIRY in facts(rig, subject_named(rig, "Noor Visser"))
    assert names(rig) == ["Noor", "Noor Visser", "Sam", "Sam", "Sam Jansen"]
    assert facts(rig, subject_named(rig, "Sam Jansen"))[EXPIRY] == "2030-01-05"
