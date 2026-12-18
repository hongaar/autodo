"""Tuning how sorting and extracting workloads decide (assistant/tuning), with ``example.sort``
and ``example.extract``.

TUN-001.a, TUN-003.a/b/c, TUN-004.a/b, TUN-005.a/b, TUN-006.a/b, TUN-010.a, TUN-012.a, TUN-018.a,
TUN-019.a, TUN-020.a/b, MEM-002.b.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest

from autodo.core.tuning import NONE, Stop
from tests.fixtures.scopes import events, line
from tests.fixtures.tuning import (
    ENTRIES,
    EXTRACT,
    FEW,
    JUNK,
    MANY,
    MANY_SENTENCE,
    NORMAL,
    SORT,
    URGENT,
    Extracting,
    Sorting,
    sorting,
)
from tests.unit.test_llm_redaction import make_iban


@pytest.fixture
def s(tmp_path: Path) -> Iterator[Sorting]:
    with sorting(tmp_path) as made:
        yield made


# ── stops and bars (TUN-003, TUN-012) ───────────────────────────────────────
@pytest.mark.spec("TUN-003.a")
def test_below_the_bar_the_fallback(s: Sorting) -> None:
    s.answers["Roof leaks"] = (URGENT, 0.85)
    thing = s.sort_new("Roof leaks")
    assert (thing.value, thing.reason, thing.answered) == (
        NORMAL,
        "Not sure enough for urgent",
        URGENT,
    )


@pytest.mark.spec("TUN-003.c")
def test_the_reason_in_the_instance_language(s: Sorting) -> None:
    s.instance.set_language("alex", "nl")
    s.answers["Roof leaks"] = (URGENT, 0.85)
    thing = s.sort_new("Roof leaks")
    assert (thing.value, thing.reason) == (NORMAL, "Niet zeker genoeg voor urgent")


@pytest.mark.spec("TUN-003.b")
def test_below_the_threshold_needs_review_as_before(s: Sorting) -> None:
    s.answers["Maybe"] = (URGENT, 0.6)
    thing = s.sort_new("Maybe")
    assert (thing.value, thing.review, thing.reason) == (None, "needs review", "low confidence")


@pytest.mark.spec("TUN-012.a")
def test_the_stops_sentence_goes_to_its_workload_only(s: Sorting) -> None:
    s.sort_new("Hello")
    assert (
        "Answer urgent only when you are sure; otherwise answer normal."
        in s.requests[-1]["guidance"]
    )
    s.instance.scopes.assign("job:test", "test-item", "Placed", "A synthetic text.", s.household)
    assert s.other_requests, "scope.assign was asked"
    assert "guidance" not in s.other_requests[-1]
    assert "only when you are sure" not in json.dumps(s.other_requests[-1])


# ── examples (TUN-004, TUN-005, TUN-006) ────────────────────────────────────
@pytest.mark.spec("TUN-004.a")
def test_a_correction_becomes_an_example(s: Sorting) -> None:
    s.answers["Sale ends tonight"] = (URGENT, 0.95)
    thing = s.sort_new("Sale ends tonight", "news@shop.example")
    s.correct("alex", thing.item_id, JUNK)
    [example] = s.instance.tuning.examples(s.household, SORT)
    assert example.fields == {"from": "news@shop.example", "subject": "Sale ends tonight"}
    assert (example.value, example.created_by, example.item_id) == (
        JUNK,
        "user:alex",
        thing.item_id,
    )
    memory = s.instance.scopes.memory(s.household)
    assert [e.outcome for e in memory.episodes] == ["corrected"]


@pytest.mark.spec("TUN-004.b")
def test_the_same_item_is_one_example(s: Sorting) -> None:
    thing = s.sort_new("Sale ends tonight")
    s.correct("alex", thing.item_id, JUNK)
    s.correct("alex", thing.item_id, NORMAL)
    found = s.instance.tuning.examples(s.household, SORT)
    assert [(e.item_id, e.value) for e in found] == [(thing.item_id, NORMAL)]


@pytest.mark.spec("TUN-005.a")
def test_which_examples_a_request_carries(s: Sorting) -> None:
    clock = s.rig.claimed.clock
    start = clock.now
    old = s.sort_new("Old one", "news@shop.example")
    s.correct("alex", old.item_id, JUNK)
    clock.now = start + timedelta(days=200)
    senders = (
        ["news@shop.example"] * 2
        + [f"deals{i}@shop.example" for i in range(3)]
        + [f"person{i}@other{i}.example" for i in range(7)]
    )
    for index, sender in enumerate(senders):
        clock.now = start + timedelta(days=200, minutes=index)
        thing = s.sort_new(f"Item {index}", sender)
        s.correct("alex", thing.item_id, JUNK)
    clock.now = start + timedelta(days=201)
    s.sort_new("New", "news@shop.example")
    carried = [e["subject"] for e in s.requests[-1]["examples"]]
    assert carried == [
        "Item 1",
        "Item 0",
        "Item 4",
        "Item 3",
        "Item 2",
        "Item 11",
        "Item 10",
        "Item 9",
    ]
    assert "Old one" not in carried


@pytest.mark.spec("TUN-005.b")
def test_examples_are_sent_like_the_item_itself(s: Sorting) -> None:
    iban = make_iban("FAKE", "0123456789")
    thing = s.sort_new(f"Refund to {iban}", "billing@shop.example")
    s.correct("alex", thing.item_id, URGENT)
    s.rig.model("cloud-a", s.answer)
    s.rig.choose(s.rig.add("cloud-a", "cloud"))
    s.rig.llm.set_hide_names("alex", False)
    s.sort_new("Another", "billing@shop.example")
    cloud = s.rig.factory.models["cloud-a"].received
    assert cloud, "the cloud model was asked"
    sent = cloud[-1].input_json
    assert iban not in sent and "Refund to" in sent
    [attempt] = [a for a in s.rig.attempts() if a.service_name == "cloud-a"]
    assert "examples" in attempt.fields


@pytest.mark.spec("TUN-006.a")
def test_forgetting_an_example(s: Sorting) -> None:
    thing = s.sort_new("Sale ends tonight", "news@shop.example")
    s.correct("alex", thing.item_id, JUNK)
    [example] = s.instance.tuning.examples(s.household, SORT)
    s.instance.tuning.forget("alex", example.id)
    assert s.instance.tuning.examples(s.household, SORT) == []
    s.sort_new("Next sale", "news@shop.example")
    assert "examples" not in s.requests[-1]
    assert any(e.code == "tuning.example_forgotten" for e in events(s.rig))
    assert s.things[thing.item_id].value == JUNK


@pytest.mark.spec("TUN-006.b")
def test_bringing_an_example_back(s: Sorting) -> None:
    thing = s.sort_new("Sale ends tonight", "news@shop.example")
    s.correct("alex", thing.item_id, JUNK)
    [example] = s.instance.tuning.examples(s.household, SORT)
    s.instance.tuning.forget("alex", example.id)
    s.instance.tuning.bring_back("alex", example.id)
    assert s.instance.tuning.examples(s.household, SORT) == [example]
    s.sort_new("Another sale", "news@shop.example")
    assert s.requests[-1]["examples"] == [example.line("kind")]
    assert any(e.code == "tuning.example_back" and e.actor == "user:alex" for e in events(s.rig))


# ── rules for one workload (MEM-002, TUN-010) ───────────────────────────────
@pytest.mark.spec("MEM-002.b")
def test_a_rule_for_one_workload(s: Sorting) -> None:
    s.instance.scopes.add_rule("alex", s.household, "Parcel updates are junk", SORT)
    s.sort_new("Parcel on its way")
    assert "Parcel updates are junk" in s.requests[-1]["scope_context"]
    s.instance.scopes.assign("job:test", "test-item", "Placed", "A synthetic text.", s.household)
    assert "Parcel updates are junk" not in json.dumps(s.other_requests[-1])
    [rule] = s.instance.scopes.memory(s.household).rules
    assert rule.workload == SORT


# ── extractions (TUN-019) ───────────────────────────────────────────────────
@pytest.mark.spec("TUN-019.a")
def test_dismissed_entries_become_an_example(s: Sorting) -> None:
    x = Extracting(s)
    item_id = x.add("Two things", [("Call back", "open"), ("Pay", "open")])
    tuning = s.instance.tuning
    x.correct("alex", item_id, NONE)
    (example,) = tuning.examples(s.household, EXTRACT)
    assert (example.item_id, example.value, example.created_by) == (item_id, NONE, "user:alex")
    assert all(not e.stands for e in s.listed[item_id].entries)
    x.correct("alex", item_id, NONE)
    assert len(tuning.examples(s.household, EXTRACT)) == 1


# ── the tuning of an area, read and set (TUN-001, TUN-010, TUN-018, TUN-020) ──
@pytest.mark.spec("TUN-001.a")
def test_only_opted_in_workloads_are_tunable(s: Sorting) -> None:
    tuning = s.instance.tuning
    names = [w.name for w in tuning.workloads()]
    assert SORT in names and "scope.assign" not in names
    _, tunable = tuning.workload(SORT)
    bars = {b.value: (b.stop, b.fallback) for b in tunable.bars}
    assert bars == {URGENT: (Stop.STRICT, NORMAL), JUNK: (Stop.BALANCED, NORMAL)}


@pytest.mark.spec("TUN-010.a")
def test_a_guidance_line_for_one_workload(s: Sorting) -> None:
    s.instance.tuning.add_line("alex", s.household, SORT, "Parcel updates are junk")
    (rule,) = s.instance.tuning.lines(s.household, SORT)
    assert (rule.text, rule.workload, rule.source) == ("Parcel updates are junk", SORT, "user")
    s.sort_new("Parcel on its way")
    assert "Parcel updates are junk" in s.requests[-1]["scope_context"]
    s.instance.scopes.assign("job:test", "test-item", "Placed", "A synthetic text.", s.household)
    assert "Parcel updates are junk" not in str(s.other_requests[-1])


@pytest.mark.spec("TUN-020.a")
def test_an_area_sets_and_clears_a_choice(s: Sorting) -> None:
    def shown(scope: int) -> tuple[str, str]:
        found = {c.key: c for c in s.instance.tuning.choice_settings(scope, EXTRACT)}[ENTRIES]
        return found.option, found.origin

    s.instance.tuning.set_option("alex", s.household, EXTRACT, ENTRIES, MANY)
    assert shown(s.household) == (MANY, "here")
    assert shown(s.garden) == (FEW, "default")
    s.instance.tuning.set_option("alex", s.household, EXTRACT, ENTRIES, "")
    assert shown(s.household) == (FEW, "default")
    changes = [line(e) for e in reversed(events(s.rig)) if e.code.startswith("tuning.")]
    assert changes == [
        "tuning.set area=Household key=entries new=many old=few workload=example.extract",
        "tuning.default area=Household key=entries new=few old=many workload=example.extract",
    ]


@pytest.mark.spec("TUN-020.b")
def test_a_choice_applies_from_then_on(s: Sorting) -> None:
    x = Extracting(s)
    first = x.add("Before", [("Call back", "open")])
    before = x.handle(first)
    s.instance.tuning.set_option("alex", s.household, EXTRACT, ENTRIES, MANY)
    after = x.handle(x.add("After", []))
    assert MANY_SENTENCE not in before["guidance"]
    assert MANY_SENTENCE in after["guidance"]
    assert [e.title for e in s.listed[first].entries] == ["Call back"]


@pytest.mark.spec("TUN-018.a")
def test_a_choice_reaches_its_workload(s: Sorting) -> None:
    from tests.fixtures.scopes import summaries

    s.instance.tuning.set_option("alex", s.household, EXTRACT, ENTRIES, MANY)
    choices = {c.key: c for c in s.instance.tuning.choice_settings(s.household, EXTRACT)}
    assert (choices[ENTRIES].option, choices[ENTRIES].origin) == (MANY, "here")
    x = Extracting(s)
    sent = x.handle(x.add("A list", [], scope=s.household))
    assert MANY_SENTENCE in sent["guidance"]
    s.sort_new("Sorted too", scope=s.household)
    assert MANY_SENTENCE not in str(s.requests[-1])
    assert any(
        s.startswith("tuning.set area=Household key=entries new=many old=few")
        for s in summaries(s.rig)
    )
