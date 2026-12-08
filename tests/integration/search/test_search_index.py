"""The search index, matching and facets (SRH-001 to SRH-004)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.fixtures.search import Searching, searching


@pytest.fixture
def s(tmp_path: Path) -> Iterator[Searching]:
    with searching(tmp_path) as found:
        yield found


# ── SRH-001, SRH-002 ───────────────────────────────────────────────────────
@pytest.mark.spec("SRH-001.a")
def test_text_in_a_documents_file_is_found(s: Searching) -> None:
    home = s.scope()
    s.document(
        home.id,
        "Invoice 2027-001",
        "Repair and boiler service",
        doc_type="invoice",
        on="2027-01-20",
        counterparty="Example Plumbing",
    )
    (hit,) = s.search("boiler").hits
    assert (hit.kind.value, hit.title, hit.scope) == ("document", "Invoice 2027-001", "Household")
    assert hit.on_date is not None and hit.on_date.isoformat() == "2027-01-20"


@pytest.mark.spec("SRH-002.a")
def test_changes_show_in_the_next_search(s: Searching) -> None:
    home = s.scope()
    todo = s.todo(home.id, "Renew the parking permit")
    lease = s.document(home.id, "Old lease")
    assert s.titles("parking") == ["Renew the parking permit"]
    s.instance.todos.edit("alex", todo, "Renew the residents permit")
    with s.instance.store.session() as session:
        session.delete_item(lease, s.instance.clock())
    assert s.titles("parking") == []
    assert s.titles("lease") == []
    assert s.titles("residents") == ["Renew the residents permit"]


@pytest.mark.spec("SRH-002.b")
def test_the_index_can_be_rebuilt(s: Searching) -> None:
    home = s.scope()
    s.document(home.id, "Insurance policy", "Policy text")
    s.todo(home.id, "Call the insurer")
    s.fact(home.id, "Bin day is Tuesday")
    s.rule(home.id, "Pay bills on Fridays")
    s.subject(home.id, "Example house")
    words = ("insurance", "insurer", "bin", "bills", "example")
    before = {w: s.titles(w) for w in words}
    assert all(before.values())
    with s.instance.store.session() as session:
        session.search_clear()
        assert session.search_count() == 0
    outcome = s.instance.run_job("search-reindex")
    assert outcome.status.value == "succeeded", outcome.message
    assert {w: s.titles(w) for w in words} == before
    assert s.rig.attempts() == []


# ── SRH-003 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-003.a")
def test_case_accents_and_prefixes(s: Searching) -> None:
    home = s.scope()
    s.subject(home.id, "Café de Hoek", "place")
    s.document(home.id, "Example Plumbing invoice")
    assert s.titles("cafe") == ["Café de Hoek"]
    assert s.titles("PLUMB") == ["Example Plumbing invoice"]


@pytest.mark.spec("SRH-003.b")
def test_amounts_and_dates_as_typed(s: Searching) -> None:
    home = s.scope()
    s.document(
        home.id,
        "Example Plumbing invoice",
        "Thank you",
        on="2027-01-20",
        amount_minor=12345,
        currency="EUR",
    )
    s.document(home.id, "Another invoice", "Thank you", on="2027-02-20", amount_minor=999)
    for typed in ("123,45", "€ 123.45", "20-01-2027", "2027-01-20", "20/01/2027"):
        assert s.titles(typed) == ["Example Plumbing invoice"], typed


@pytest.mark.spec("SRH-003.c")
def test_every_word_must_match_titles_first(s: Searching) -> None:
    home = s.scope()
    s.document(home.id, "Example Plumbing invoice", "Yearly boiler service and checks")
    s.todo(home.id, "Book the boiler service")
    s.todo(home.id, "Book a table")
    assert s.titles("boiler service") == ["Book the boiler service", "Example Plumbing invoice"]


# ── SRH-004 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-004.a")
def test_everything_about_a_subject(s: Searching) -> None:
    home = s.scope()
    house = s.subject(home.id, "Example house")
    s.subject_fact(house, "Roof checked in 2026")
    s.subject_fact(house, "", "example.expiry", "2027-03-01")
    quote = s.document(home.id, "Roof repair quote")
    call = s.todo(home.id, "Call the roofer")
    s.about(quote, house)
    s.about(call, house)
    s.document(home.id, "Roof of the shed")
    found = set(s.titles("roof", subject_id=house))
    assert found == {"Roof checked in 2026", "Roof repair quote", "Call the roofer"}
    everything = s.search("", subject_id=house)
    kinds = {h.kind.value for h in everything.hits}
    assert {"subject", "deadline", "fact", "document", "todo"} <= kinds
    assert "Roof of the shed" not in [h.title for h in everything.hits]


@pytest.mark.spec("SRH-004.b")
def test_an_area_includes_the_areas_inside_it(s: Searching) -> None:
    home = s.scope()
    garden = s.scope("Garden", home.id)
    office = s.scope("Example BV")
    s.todo(garden.id, "Water the plants")
    s.todo(office.id, "Water bill")
    assert s.titles("water", scope_id=home.id) == ["Water the plants"]


@pytest.mark.spec("SRH-004.c")
def test_counts_per_facet(s: Searching) -> None:
    home = s.scope()
    office = s.scope("Example BV")
    s.document(home.id, "Parking permit letter")
    s.document(home.id, "Permit fee receipt")
    s.todo(home.id, "Renew the permit")
    s.todo(office.id, "Office permit")
    found = s.search("permit")
    assert found.kinds == {"document": 2, "todo": 2}
    assert found.scopes == {home.id: 3, office.id: 1}
