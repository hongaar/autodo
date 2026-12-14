"""Links, subjects, well-known keys, subject facts, item context and known subjects.

LNK-001.a, LNK-002.a/b/c, LNK-003.a/b, SBJ-001.a/b, SBJ-002.b/c, SBJ-003.a, SBJ-004.a, SBJ-005.a/b,
SBJ-006.a/b/c, SBJ-011.a, SBJ-008.a/b, SBJ-009.a/b/c, MEM-008.b/c, MEM-007.d.
"""

from __future__ import annotations

import json
import re
from typing import Any

import pytest

from autodo.core.assistant.keys import FactKey, KeyRejected, ValueType
from autodo.core.scopes.modules import Module
from autodo.ports.assistant import ASSISTANT, State
from autodo.ports.scopes import Outcome, Source
from autodo.scopes import ActionRefused
from autodo.subjects import SubjectService
from tests.fixtures.assistant import actions, item, level, scope, svc
from tests.fixtures.llm import SUMMARY, Rig, summary
from tests.fixtures.scopes import episode, events, line


def subjects(rig: Rig) -> SubjectService:
    return rig.instance.subjects


def subject(rig: Rig, scope_id: int, name: str, kind: str, *facts: dict[str, Any]) -> int:
    made = subjects(rig).create("user:alex", scope_id, name, kind, list(facts))
    assert made is not None
    return made


def expiry(value: str) -> dict[str, Any]:
    return {"key": "example.expiry", "value": value}


def plate(value: str) -> dict[str, Any]:
    return {"key": "example.plate", "value": value}


def links(rig: Rig, item_id: int) -> list[tuple[int, int, str, str]]:
    with rig.instance.store.session() as session:
        return [(lk.from_item, lk.to_item, lk.type, lk.state) for lk in session.links_of(item_id)]


def passport() -> str:
    """A passport-like number in the RED-001 document pattern, built at runtime."""
    letters = "".join(chr(ord("A") + i) for i in (1, 2))
    return f"{letters}{'X' * 3}{4 * 111}{9}"


# ── links (LNK) ─────────────────────────────────────────────────────────────
@pytest.mark.spec("LNK-001.a")
def test_link_types_are_checked(rig: Rig) -> None:
    household = scope(rig)
    fact = rig.instance.scopes.add_fact("alex", household.id, "Bin day is Tuesday")
    jan = subject(rig, household.id, "Jan Jansen", "person")
    with pytest.raises(ActionRefused, match="owns link cannot start at a fact"):
        subjects(rig).link("user:alex", fact, jan, "owns")
    with pytest.raises(ActionRefused, match="no link type likes"):
        subjects(rig).link("user:alex", fact, jan, "likes")
    assert links(rig, fact) == []


@pytest.mark.spec("LNK-002.a", "LNK-002.b")
def test_links_cross_scopes_without_duplicates(rig: Rig) -> None:
    household = scope(rig)
    bv = scope(rig, "Example BV")
    letter = item(rig, household.id)
    supplier = subject(rig, bv.id, "Example Supplies", "company")
    first = subjects(rig).link(ASSISTANT, letter, supplier, "about", "The letter names it.")
    second = subjects(rig).link(ASSISTANT, letter, supplier, "about", "The letter names it.")
    assert first == second
    assert links(rig, letter) == [(letter, supplier, "about", "confirmed")]
    assert rig.instance.scopes.item(letter).scope_id == household.id
    assert rig.instance.scopes.item(supplier).scope_id == bv.id


@pytest.mark.spec("LNK-002.c")
def test_undoing_a_link(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    jan = subject(rig, household.id, "Jan Jansen", "person")
    subjects(rig).link(ASSISTANT, letter, jan, "about", "The letter is for Jan.")
    [view] = actions(rig, tool="link.create")
    svc(rig).undo("alex", view.action.id)
    assert links(rig, letter) == []


@pytest.mark.spec("LNK-003.a")
def test_a_user_confirms_a_proposed_link(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    jan = subject(rig, household.id, "Jan Jansen", "person")
    link_id = subjects(rig).link(ASSISTANT, letter, jan, "about", "Maybe Jan.", 0.5, 0.7)
    assert links(rig, letter) == [(letter, jan, "about", "proposed")]
    subjects(rig).confirm("alex", link_id or 0)
    assert links(rig, letter) == [(letter, jan, "about", "confirmed")]
    latest = events(rig)[0]
    assert (latest.actor, line(latest)) == (
        "user:alex",
        f"link.confirmed link={link_id} type=about",
    )


@pytest.mark.spec("LNK-003.b")
def test_a_matcher_confirms_a_link(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id, "An exact letter")
    jan = subject(rig, household.id, "Jan Jansen", "person")
    with rig.instance.store.session() as session:
        link_id = session.add_link(
            letter, jan, "about", 500, "proposed", rig.instance.attribution(ASSISTANT)
        )
    assert subjects(rig).run_matchers(link_id) == "example.exact"
    with rig.instance.store.session() as session:
        found = session.get_link(link_id)
    assert found is not None and (found.state, found.matcher) == ("confirmed", "example.exact")


# ── subjects (SBJ) ──────────────────────────────────────────────────────────
@pytest.mark.spec("SBJ-001.a")
def test_a_user_creates_a_subject(rig: Rig) -> None:
    household = scope(rig)
    jan = subject(rig, household.id, "Jan Jansen", "person")
    [row] = subjects(rig).subject_rows()
    assert (row.subject.item_id, row.subject.name, row.subject.kind, row.scope) == (
        jan,
        "Jan Jansen",
        "person",
        "Household",
    )
    with rig.instance.store.session() as session:
        assert session.kind_by_name("PERSON") is not None
    [view] = actions(rig, tool="subject.create")
    assert (view.action.actor, view.action.state) == ("user:alex", State.APPLIED)


@pytest.mark.spec("SBJ-001.b")
def test_kind_names_carry_no_behaviour(rig: Rig) -> None:
    household = scope(rig)
    texts: list[str] = []
    dates: list[list[tuple[str, str, bool]]] = []
    for kind in ("car", "kind 2"):
        car = subject(rig, household.id, "Family car", kind, expiry("2026-12-20"))
        letter = item(rig, household.id, "A letter about the car")
        subjects(rig).link("user:alex", letter, car, "about")
        text = subjects(rig).item_context(letter, 1000).text
        texts.append(re.sub(rf"Subject {car}|\({re.escape(kind)}\)", "", text))
        dates.append(
            [
                (d.subject_name, d.due.isoformat(), d.overdue)
                for d in rig.instance.deadlines.deadlines()
                if d.subject_id == car
            ]
        )
    assert texts[0] == texts[1]
    assert dates[0] == dates[1] == [("Family car", "2026-12-20", False)]


@pytest.mark.spec("SBJ-002.b")
def test_values_must_parse(rig: Rig) -> None:
    household = scope(rig)
    car = subject(rig, household.id, "Family car", "car")
    with pytest.raises(ActionRefused, match="not a date"):
        subjects(rig).add_fact("alex", car, "", "example.expiry", "next spring")
    assert subjects(rig).subject_page(car).facts == []


@pytest.mark.spec("SBJ-002.c")
def test_identifiers_are_always_sensitive(rig: Rig) -> None:
    bad = FactKey("bad.number", ValueType.IDENTIFIER, sensitive=False)
    with pytest.raises(KeyRejected, match="identifiers, which are always sensitive"):
        svc(rig).declare(Module("bad", "Bad.", keys=(bad,)))
    svc(rig).declare(
        Module("ids", "Ids.", keys=(FactKey("ids.number", ValueType.IDENTIFIER, sensitive=True),))
    )
    household = scope(rig)
    jan = subject(rig, household.id, "Jan Jansen", "person")
    subjects(rig).add_fact("alex", jan, "", "ids.number", "NUMBER-1")
    assert subjects(rig).subject_page(jan).facts[0].sensitive


@pytest.mark.spec("SBJ-003.a")
def test_a_new_value_replaces_the_current_one(rig: Rig) -> None:
    household = scope(rig)
    car = subject(rig, household.id, "XX-99-ZZ", "car", expiry("2027-03-01"))
    subjects(rig).add_fact("alex", car, "", "example.expiry", "2028-03-01")
    page = subjects(rig).subject_page(car)
    assert [f.value for f in page.facts] == ["2028-03-01"]
    assert [(f.value, f.replaced_by is not None) for f in page.history] == [("2027-03-01", True)]


@pytest.mark.spec("SBJ-004.a")
def test_sensitive_subject_facts_never_enter_a_prompt(rig: Rig) -> None:
    household = scope(rig)
    number = passport()
    jan = subject(rig, household.id, "Jan Jansen", "person")
    subjects(rig).add_fact("alex", jan, f"Passport number {number}", sensitive=True)
    subjects(rig).add_fact("alex", jan, "Prefers mail in Dutch")
    letter = item(rig, household.id)
    subjects(rig).link("user:alex", letter, jan, "about")
    local = rig.model("local-a", summary())
    rig.add("local-a", "local")
    context = subjects(rig).item_context(letter, SUMMARY.context_tokens)
    rig.call(SUMMARY.name, {"subject": "Letter", "body": context.text})
    read = svc(rig).read("subject.read", household.id, {"subject_id": jan}, ASSISTANT)
    rig.call(SUMMARY.name, {"subject": "Subject", "body": json.dumps(read)})
    sent = [r.input_json for r in local.received]
    assert len(sent) == 2
    assert all(number not in s for s in sent)
    assert all("Prefers mail in Dutch" in s for s in sent)


@pytest.mark.spec("SBJ-005.a")
def test_an_identifying_fact_resolves(rig: Rig) -> None:
    household = scope(rig)
    car = subject(rig, household.id, "Family car", "car", plate("XX-99-ZZ"))
    again = subjects(rig).create(
        ASSISTANT, household.id, "Car", "car", [plate("xx 99 zz")], "The letter names a plate."
    )
    assert again == car
    assert [r.subject.name for r in subjects(rig).subject_rows()] == ["Family car"]


@pytest.mark.spec("SBJ-005.b")
def test_a_name_match_is_only_flagged(rig: Rig) -> None:
    household = scope(rig)
    jan = subject(rig, household.id, "Jan Jansen", "person")
    level(rig, household.id, "subject.create", "act")
    twin = subjects(rig).create(ASSISTANT, household.id, "jan jansen", "person", [], "Named.")
    assert twin is not None and twin != jan
    row = next(r for r in subjects(rig).subject_rows() if r.subject.item_id == twin)
    assert (row.subject.possible_duplicate_of, row.duplicate_of, row.recent) == (
        jan,
        "Jan Jansen",
        True,
    )


@pytest.mark.spec("SBJ-011.a")
def test_not_the_same_and_back(rig: Rig) -> None:
    household = scope(rig)
    jan = subject(rig, household.id, "Jan Jansen", "person")
    subjects(rig).add_fact("alex", jan, "Prefers mail in Dutch")
    level(rig, household.id, "subject.create", "act")
    twin = subjects(rig).create(ASSISTANT, household.id, "jan jansen", "person", [], "Named.")
    assert twin is not None
    subjects(rig).add_fact("alex", twin, "Plays tennis")
    other = subjects(rig).not_same("alex", twin)
    assert other == jan
    assert subjects(rig).subject(twin).possible_duplicate_of is None
    assert [f.text for f in subjects(rig).subject_page(twin).facts] == ["Plays tennis"]
    assert [f.text for f in subjects(rig).subject_page(jan).facts] == ["Prefers mail in Dutch"]
    latest = events(rig)[0]
    assert latest.actor == "user:alex"
    assert line(latest) == "subject.not_same name=jan jansen other=Jan Jansen"
    subjects(rig).same_again("alex", twin, jan)
    assert subjects(rig).subject(twin).possible_duplicate_of == jan
    assert line(events(rig)[0]) == "subject.not_same_undone name=jan jansen other=Jan Jansen"


def _two_jans(rig: Rig) -> tuple[int, int, int, int]:
    household = scope(rig)
    j = subject(rig, household.id, "J. Jansen", "person")
    jan = subject(rig, household.id, "Jan Jansen", "person")
    subjects(rig).add_fact("alex", j, "Plays tennis")
    subjects(rig).add_fact("alex", jan, "Prefers mail in Dutch")
    letter = item(rig, household.id)
    subjects(rig).link("user:alex", letter, j, "about")
    return household.id, j, jan, letter


@pytest.mark.spec("SBJ-006.a")
def test_merging(rig: Rig) -> None:
    _household, j, jan, letter = _two_jans(rig)
    subjects(rig).merge("alex", j, jan)
    page = subjects(rig).subject_page(jan)
    assert sorted(f.text for f in page.facts) == ["Plays tennis", "Prefers mail in Dutch"]
    assert page.subject.aliases == ("J. Jansen",)
    assert links(rig, letter) == [(letter, jan, "about", "confirmed")]
    assert subjects(rig).live(j).item_id == jan
    with rig.instance.store.session() as session:
        assert session.subjects() == [s for s in session.subjects() if s.item_id != j]


@pytest.mark.spec("SBJ-006.b")
def test_undoing_a_merge(rig: Rig) -> None:
    _household, j, jan, letter = _two_jans(rig)
    subjects(rig).merge("alex", j, jan)
    [view] = actions(rig, tool="subject.merge")
    svc(rig).undo("alex", view.action.id)
    assert [f.text for f in subjects(rig).subject_page(j).facts] == ["Plays tennis"]
    assert [f.text for f in subjects(rig).subject_page(jan).facts] == ["Prefers mail in Dutch"]
    assert links(rig, letter) == [(letter, j, "about", "confirmed")]
    assert subjects(rig).subject(jan).aliases == ()
    assert subjects(rig).live(j).item_id == j


@pytest.mark.spec("SBJ-006.c")
def test_moving_a_subject(rig: Rig) -> None:
    household = scope(rig)
    bv = scope(rig, "Example BV")
    car = subject(rig, household.id, "Family car", "car")
    fact = subjects(rig).add_fact("alex", car, "Winter tyres in the shed")
    letter = item(rig, household.id)
    subjects(rig).link("user:alex", letter, car, "about")
    subjects(rig).move("alex", car, bv.id)
    items = rig.instance.scopes
    assert (items.item(car).scope_id, items.item(fact).scope_id) == (bv.id, bv.id)
    assert items.item(letter).scope_id == household.id
    [view] = actions(rig, tool="subject.move_scope")
    assert view.undoable
    svc(rig).undo("alex", view.action.id)
    assert (items.item(car).scope_id, items.item(fact).scope_id) == (household.id, household.id)


def _car_document(rig: Rig) -> tuple[int, int, int, int]:
    household = scope(rig)
    rig.instance.scopes.set_charter("alex", household.id, "Family of four")
    car = subject(rig, household.id, "Family car", "car", expiry("2027-03-01"))
    jan = subject(rig, household.id, "Jan Jansen", "person")
    subjects(rig).link("user:alex", jan, car, "owns")
    letter = item(rig, household.id, "Insurance letter")
    subjects(rig).link("user:alex", letter, car, "about")
    return household.id, car, jan, letter


@pytest.mark.spec("SBJ-008.a")
def test_subjects_in_context(rig: Rig) -> None:
    household, car, _jan, letter = _car_document(rig)
    text = subjects(rig).item_context(letter, 1000).text
    scope_text = rig.instance.scopes.context(household).text
    assert text.startswith(scope_text)
    assert text[len(scope_text) :] == (
        f"\n\n## Subject {car}: Family car (car)\nFacts:\n- example.expiry: 2027-03-01"
        "\nRelated:\n- Jan Jansen (person, owns)"
    )


@pytest.mark.spec("SBJ-008.b")
def test_over_budget(rig: Rig) -> None:
    household, car, _jan, letter = _car_document(rig)
    from autodo.core.scopes.context import tokens

    scope_text = rig.instance.scopes.context(household).text
    block = f"## Subject {car}: Family car (car)\nFacts:\n- example.expiry: 2027-03-01"
    built = subjects(rig).item_context(letter, tokens(f"{scope_text}\n\n{block}"))
    assert "example.expiry: 2027-03-01" in built.text
    assert "Jan Jansen" not in built.text
    assert built.left_out_subjects == ("Jan Jansen",)


@pytest.mark.spec("MEM-008.b")
def test_a_fact_anchored_to_a_subject(rig: Rig) -> None:
    household = scope(rig)
    car = subject(rig, household.id, "Family car", "car")
    fact = subjects(rig).add_fact("alex", car, "Winter tyres in the shed")
    found = rig.instance.scopes._memory_item(fact)[1]  # pyright: ignore[reportPrivateUsage]
    assert (found.anchor_kind, found.anchor_id, found.scope_id) == (  # type: ignore[union-attr]
        "subject",
        car,
        household.id,
    )
    assert [f.text for f in subjects(rig).subject_page(car).facts] == ["Winter tyres in the shed"]


@pytest.mark.spec("MEM-008.c")
def test_merged_and_missing_subjects(rig: Rig) -> None:
    _household, j, jan, _letter = _two_jans(rig)
    subjects(rig).merge("alex", j, jan)
    fact = subjects(rig).add_fact("alex", j, "Likes cycling")
    assert subjects(rig).subject_page(jan).facts[-1].item_id == fact
    before = len(rig.instance.scopes.memory(_household).subjects)
    with rig.instance.store.session() as session:
        count = len(session.items())
    with pytest.raises(ActionRefused, match="no such subject"):
        subjects(rig).add_fact("alex", 9999, "Nobody")
    with rig.instance.store.session() as session:
        assert len(session.items()) == count
    assert len(rig.instance.scopes.memory(_household).subjects) == before


# ── known subjects feed redaction (SBJ-009) ─────────────────────────────────
def _cloud_only(rig: Rig) -> Any:
    cloud = rig.model("cloud-a", summary())
    rig.add("cloud-a", "cloud", key="sk-synthetic")
    return cloud


def _sent(model: Any) -> str:
    return json.loads(model.received[0].input_json)["body"]


@pytest.mark.spec("SBJ-009.a")
def test_names_are_replaced_with_placeholders(rig: Rig) -> None:
    household = scope(rig)
    subject(rig, household.id, "Jan Jansen", "person")
    cloud = _cloud_only(rig)
    rig.call(SUMMARY.name, {"subject": "Post", "body": "Letter for Jan Jansen"})
    assert _sent(cloud) == "Letter for [PERSON_1]"


@pytest.mark.spec("SBJ-009.b")
def test_kinds_that_give_no_valid_label(rig: Rig) -> None:
    household = scope(rig)
    subject(rig, household.id, "Rex", "\N{DOG}")
    cloud = _cloud_only(rig)
    rig.call(SUMMARY.name, {"subject": "Pet", "body": "Rex needs a vaccination"})
    assert _sent(cloud) == "[SUBJECT_1] needs a vaccination"


@pytest.mark.spec("SBJ-009.c")
def test_identifying_values_are_replaced(rig: Rig) -> None:
    household = scope(rig)
    subject(rig, household.id, "Family car", "car", plate("XX-99-ZZ"))
    cloud = _cloud_only(rig)
    rig.call(SUMMARY.name, {"subject": "Fine", "body": "Parking fine for XX-99-ZZ"})
    body = _sent(cloud)
    assert body.startswith("Parking fine for [CAR_") and "XX-99-ZZ" not in body


# ── memory proposals as actions (MEM-005.a, MEM-007.d) ──────────────────────
RULE = "Invoices from example.com belong to Example BV"


def _proposing(rig: Rig) -> int:
    bv = scope(rig, "Example BV")
    first = episode(rig, bv.id)
    rig.model(
        "local-a",
        {
            "proposals": [
                {"op": "add_rule", "text": RULE, "reason": "Seen", "episode_ids": [first]}
            ],
            "confidence": 0.9,
        },
    )
    rig.add("local-a", "local")
    return bv.id


@pytest.mark.spec("MEM-005.a")
def test_memory_change_waits_at_suggest(rig: Rig) -> None:
    bv = _proposing(rig)
    row = next(r for r in svc(rig).levels(bv) if r.tool.name == "memory.change")
    assert (row.level.value, row.origin) == ("suggest", "default")
    rig.instance.run_job("memory-update")
    view = rig.instance.scopes.memory(bv)
    [proposal] = view.proposals
    assert proposal.proposal.action_id is not None
    assert view.rules == []
    [queued] = actions(rig, states=[State.PROPOSED])
    assert queued.action.id == proposal.proposal.action_id


@pytest.mark.spec("MEM-007.d")
def test_under_act_proposals_are_applied_and_undoable(rig: Rig) -> None:
    bv = _proposing(rig)
    level(rig, bv, "memory.change", "act")
    rig.instance.run_job("memory-update")
    view = rig.instance.scopes.memory(bv)
    [rule] = view.rules
    assert (rule.text, rule.source) == (RULE, Source.MEMORY_UPDATE)
    [done] = actions(rig, tool="memory.change")
    svc(rig).undo("alex", done.action.id)
    view = rig.instance.scopes.memory(bv)
    assert view.rules == []
    assert view.episodes[0].outcome is Outcome.UNDONE
