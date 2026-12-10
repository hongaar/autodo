"""Tuning how sorting workloads decide, per area (assistant/tuning), with ``example.sort``.

TUN-003.a/b, TUN-004.a/b, TUN-005.a/b, TUN-006.a, TUN-008.a, TUN-009.a, TUN-012.a, TUN-013.a,
TUN-016.a, TUN-019.a, MEM-002.b. Labelling recent items has no screen in the app; it is tested here
untagged.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest

from autodo.core.tuning import NONE, Stop
from autodo.scopes import ActionRefused
from tests.fixtures.scopes import events
from tests.fixtures.tuning import (
    ENTRIES,
    EXTRACT,
    FEW,
    JUNK,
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


def _set(s: Sorting, value: str, stop: str, scope: int = 0) -> None:
    s.instance.tuning.set_stop("alex", scope or s.household, SORT, value, stop)


def _wait(s: Sorting, preview_id: str) -> None:
    found = s.instance.tuning.preview(preview_id)
    assert found is not None and found.done and found.error is None, found


def _inline(work):  # pyright: ignore[reportMissingParameterType, reportUnknownParameterType]
    work()  # pyright: ignore[reportUnknownVariableType]


# ── stops and bars (TUN-003, TUN-012) ───────────────────────────────────────
@pytest.mark.spec("TUN-003.a")
def test_below_the_bar_the_fallback(s: Sorting) -> None:
    _set(s, URGENT, "strict")
    s.answers["Roof leaks"] = (URGENT, 0.85)
    thing = s.sort_new("Roof leaks")
    assert (thing.value, thing.reason, thing.answered) == (
        NORMAL,
        "Not sure enough for urgent",
        URGENT,
    )
    [shown] = [r for r in s.instance.tuning.recent(s.household, SORT) if r.item_id == thing.item_id]
    assert shown.answered == URGENT


@pytest.mark.spec("TUN-003.b")
def test_below_the_threshold_needs_review_as_before(s: Sorting) -> None:
    _set(s, URGENT, "strict")
    s.answers["Maybe"] = (URGENT, 0.6)
    thing = s.sort_new("Maybe")
    assert (thing.value, thing.review, thing.reason) == (None, "needs review", "low confidence")


@pytest.mark.spec("TUN-012.a")
def test_the_stops_sentence_goes_to_its_workload_only(s: Sorting) -> None:
    _set(s, URGENT, "strict")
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
    s.instance.tuning.change("alex", SORT, thing.item_id, JUNK)
    [example] = s.instance.tuning.examples(s.household, SORT)
    assert example.fields == {"from": "news@shop.example", "subject": "Sale ends tonight"}
    assert (example.value, example.created_by, example.item_id) == (
        JUNK,
        "user:alex",
        thing.item_id,
    )
    memory = s.instance.scopes.memory(s.household)
    assert [e.outcome for e in memory.episodes] == ["corrected"]
    assert [(c.workload, c.expect) for c in s.rig.llm.personal_cases()] == [(SORT, {"kind": JUNK})]
    with s.instance.store.session() as session:
        feedback = session.c.exec_driver_sql(
            "SELECT user_name, outcome FROM model_feedback WHERE call_id = ?", (thing.call_id,)
        ).all()
    assert [tuple(r) for r in feedback] == [("alex", "disagree")]


@pytest.mark.spec("TUN-004.b")
def test_the_same_item_is_one_example(s: Sorting) -> None:
    thing = s.sort_new("Sale ends tonight")
    s.instance.tuning.change("alex", SORT, thing.item_id, JUNK)
    s.instance.tuning.change("alex", SORT, thing.item_id, NORMAL)
    found = s.instance.tuning.examples(s.household, SORT)
    assert [(e.item_id, e.value) for e in found] == [(thing.item_id, NORMAL)]


@pytest.mark.spec("TUN-005.a")
def test_which_examples_a_request_carries(s: Sorting) -> None:
    clock = s.rig.claimed.clock
    start = clock.now
    old = s.sort_new("Old one", "news@shop.example")
    s.instance.tuning.change("alex", SORT, old.item_id, JUNK)
    clock.now = start + timedelta(days=200)
    senders = (
        ["news@shop.example"] * 2
        + [f"deals{i}@shop.example" for i in range(3)]
        + [f"person{i}@other{i}.example" for i in range(7)]
    )
    for index, sender in enumerate(senders):
        clock.now = start + timedelta(days=200, minutes=index)
        thing = s.sort_new(f"Item {index}", sender)
        s.instance.tuning.change("alex", SORT, thing.item_id, JUNK)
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
    s.instance.tuning.change("alex", SORT, thing.item_id, URGENT)
    s.rig.model("cloud-a", s.answer)
    s.rig.add("cloud-a", "cloud_small")
    s.rig.policy(SORT, "cloud_only", threshold="0.7", hide="off")
    s.sort_new("Another", "billing@shop.example")
    cloud = s.rig.factory.models["cloud-a"].received
    assert cloud, "the cloud model was asked"
    sent = cloud[-1].input_json
    assert iban not in sent and "Refund to" in sent
    [attempt] = [a for a in s.rig.attempts() if a.connection_name == "cloud-a"]
    assert "examples" in attempt.fields


@pytest.mark.spec("TUN-006.a")
def test_forgetting_an_example(s: Sorting) -> None:
    thing = s.sort_new("Sale ends tonight", "news@shop.example")
    s.instance.tuning.change("alex", SORT, thing.item_id, JUNK)
    [example] = s.instance.tuning.examples(s.household, SORT)
    s.instance.tuning.forget("alex", example.id)
    assert s.instance.tuning.examples(s.household, SORT) == []
    s.sort_new("Next sale", "news@shop.example")
    assert "examples" not in s.requests[-1]
    assert any("alex forgot the example" in e.summary for e in events(s.rig))
    assert s.things[thing.item_id].value == JUNK


# ── labelling (TUN-007) ─────────────────────────────────────────────────────
def test_approving_and_changing_from_the_list(s: Sorting) -> None:
    s.answers["First"] = (URGENT, 0.95)
    s.answers["Second"] = (URGENT, 0.95)
    first = s.sort_new("First")
    second = s.sort_new("Second")
    listed = s.instance.tuning.recent(s.household, SORT)
    assert [r.item_id for r in listed] == [second.item_id, first.item_id]
    s.instance.tuning.right("alex", SORT, first.item_id)
    s.instance.tuning.change("alex", SORT, second.item_id, NORMAL)
    found = {e.item_id: e.value for e in s.instance.tuning.examples(s.household, SORT)}
    assert found == {first.item_id: URGENT, second.item_id: NORMAL}
    assert s.things[second.item_id].value == NORMAL
    episodes = s.instance.scopes.memory(s.household).episodes
    assert [e.item_id for e in episodes] == [second.item_id]
    with s.instance.store.session() as session:
        rows = session.c.exec_driver_sql("SELECT call_id FROM model_feedback").all()
    assert [r[0] for r in rows] == [second.call_id]


# ── preview (TUN-008, TUN-013) and saving (TUN-009) ─────────────────────────
def _twenty(s: Sorting) -> list[int]:
    ids: list[int] = []
    for index in range(20):
        subject = f"Item {index}"
        if index < 9:
            s.answers[subject] = (URGENT, 0.95)
        ids.append(s.sort_new(subject).item_id)
    for index in range(4, 9):
        s.answers[f"Item {index}"] = (URGENT, 0.85)
    return ids


@pytest.mark.spec("TUN-008.a")
def test_before_and_after(s: Sorting) -> None:
    _twenty(s)
    assert s.instance.tuning.plan(s.household, SORT, 20)[0] == 20
    preview = s.instance.tuning.start_preview(
        "alex", s.household, SORT, {URGENT: "strict"}, 20, run=_inline
    )
    _wait(s, preview.id)
    before, after = preview.counts()
    assert (before[URGENT], after[URGENT]) == (9, 4)
    assert sorted(r.title for r in preview.changed) == [f"Item {i}" for i in range(4, 9)]
    assert all((r.before, r.after) == (URGENT, NORMAL) for r in preview.changed)
    assert s.instance.tuning.stops(s.household, SORT)[URGENT] is Stop.BALANCED


@pytest.mark.spec("TUN-013.a")
def test_a_preview_changes_nothing(s: Sorting) -> None:
    ids = _twenty(s)
    values = {i: s.things[i].value for i in ids}
    with s.instance.store.session() as session:
        counts = {
            table: session.c.exec_driver_sql(f"SELECT COUNT(*) FROM {table}").scalar_one()  # noqa: S608 - fixed names
            for table in ("episode", "tuning_example", "model_feedback", "action")
        }
    cases = s.rig.llm.personal_cases()
    attempts = len(s.rig.attempts())
    preview = s.instance.tuning.start_preview(
        "alex", s.household, SORT, {URGENT: "strict"}, 20, run=_inline
    )
    _wait(s, preview.id)
    assert {i: s.things[i].value for i in ids} == values
    with s.instance.store.session() as session:
        for table, count in counts.items():
            assert session.c.exec_driver_sql(f"SELECT COUNT(*) FROM {table}").scalar_one() == count  # noqa: S608 - fixed names
    assert s.rig.llm.personal_cases() == cases
    marked = [a for a in s.rig.attempts()[attempts:] if a.actor.startswith("preview:")]
    assert len(marked) == 20 and all(a.workload == SORT for a in marked)


@pytest.mark.spec("TUN-009.a")
def test_saving_applies_to_new_items(s: Sorting) -> None:
    s.answers["Same answer"] = (URGENT, 0.85)
    first = s.sort_new("Same answer")
    assert first.value == URGENT
    _set(s, URGENT, "strict")
    second = s.sort_new("Same answer")
    assert (s.things[first.item_id].value, second.value) == (URGENT, NORMAL)
    assert any(
        "set urgent of example.sort in Household from Balanced to Strict" in e.summary
        for e in events(s.rig)
    )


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


# ── extractions (TUN-016, TUN-019) ──────────────────────────────────────────
@pytest.mark.spec("TUN-019.a")
def test_none_needed_becomes_an_example(s: Sorting) -> None:
    x = Extracting(s)
    item_id = x.add("Two things", [("Call back", "open"), ("Pay", "open")])
    tuning = s.instance.tuning
    assert [r.value for r in tuning.recent(s.household, EXTRACT)] == ["Call back; Pay"]
    tuning.change("alex", EXTRACT, item_id, NONE)
    (example,) = tuning.examples(s.household, EXTRACT)
    assert (example.item_id, example.value, example.created_by) == (item_id, NONE, "user:alex")
    assert all(not e.stands for e in s.listed[item_id].entries)
    tuning.change("alex", EXTRACT, item_id, NONE)
    assert len(tuning.examples(s.household, EXTRACT)) == 1
    with pytest.raises(ActionRefused):
        tuning.change("alex", EXTRACT, item_id, "Call back")


@pytest.mark.spec("TUN-016.a")
def test_before_and_after_for_an_extraction(s: Sorting) -> None:
    x = Extracting(s)
    ids = [
        x.add("One", [("Read one", "dismissed")]),
        x.add("Two", [("Read two", "dismissed")]),
        x.add("Three", [("Read three", "dismissed")]),
        x.add("Four", [("Pay four", "done")]),
        x.add("Five", [("Check five", "open")]),
    ]
    s.entries["Four"] = ["Pay four"]
    tuning = s.instance.tuning
    assert tuning.plan(s.household, EXTRACT, 20)[0] == 5
    preview = tuning.start_preview(
        "alex", s.household, EXTRACT, {}, 20, run=_inline, options={ENTRIES: FEW}
    )
    _wait(s, preview.id)
    assert preview.entry_counts() == (5, 1)
    assert preview.gone("dismissed") == (3, 3)
    assert preview.gone("done") == (0, 1)
    assert sorted(r.item_id for r in preview.changed) == sorted(i for i in ids if i != ids[3])
    assert all(r.after == NONE for r in preview.changed)
    assert tuning.examples(s.household, EXTRACT) == []


# ── the tuning of an area, read and set (TUN-001, TUN-008, TUN-010, TUN-017, TUN-018) ──
@pytest.mark.spec("TUN-001.a")
def test_only_opted_in_workloads_are_tunable(s: Sorting) -> None:
    tuning = s.instance.tuning
    names = [w.name for w in tuning.workloads()]
    assert SORT in names and "scope.assign" not in names
    sliders = {x.value: (x.stop.value, x.origin) for x in tuning.settings(s.household, SORT)}
    assert sliders == {URGENT: ("balanced", "default"), JUNK: ("balanced", "default")}


@pytest.mark.spec("TUN-008.b")
def test_the_preview_says_what_it_will_send(s: Sorting) -> None:
    s.rig.model("cloud-a", s.answer)
    s.rig.add("cloud-a", "cloud_small")
    for index in range(50):
        s.sort_new(f"Item {index}")
    before = len(s.requests)
    assert s.instance.tuning.plan(s.household, SORT, 50) == (50, True)
    assert len(s.requests) == before, "nothing runs before the user confirms"
    assert s.instance.tuning.stops(s.household, SORT)[URGENT].value == "balanced"


@pytest.mark.spec("TUN-010.a")
def test_a_guidance_line_for_one_workload(s: Sorting) -> None:
    s.instance.tuning.add_line("alex", s.household, SORT, "Parcel updates are junk")
    (rule,) = s.instance.tuning.lines(s.household, SORT)
    assert (rule.text, rule.workload, rule.source) == ("Parcel updates are junk", SORT, "user")
    s.sort_new("Parcel on its way")
    assert "Parcel updates are junk" in s.requests[-1]["scope_context"]
    s.instance.scopes.assign("job:test", "test-item", "Placed", "A synthetic text.", s.household)
    assert "Parcel updates are junk" not in str(s.other_requests[-1])


@pytest.mark.spec("TUN-017.a")
def test_an_area_sets_and_clears_its_own_tuning(s: Sorting) -> None:
    def shown(scope: int) -> tuple[str, str]:
        found = {x.value: x for x in s.instance.tuning.settings(scope, SORT)}[URGENT]
        return found.stop.value, found.origin

    _set(s, URGENT, "strict")
    assert shown(s.household) == ("strict", "here")
    assert shown(s.garden) == ("balanced", "default")
    _set(s, URGENT, "")
    assert shown(s.household) == ("balanced", "default")
    changes = [
        e.summary for e in reversed(events(s.rig)) if "of example.sort in Household" in e.summary
    ]
    assert changes == [
        "alex set urgent of example.sort in Household from Balanced to Strict",
        "alex set urgent of example.sort in Household from Strict to Balanced (default)",
    ]


@pytest.mark.spec("TUN-018.a")
def test_a_choice_reaches_its_workload(s: Sorting) -> None:
    from tests.fixtures.scopes import summaries
    from tests.fixtures.tuning import MANY, MANY_SENTENCE

    s.instance.tuning.set_option("alex", s.household, EXTRACT, ENTRIES, MANY)
    choices = {c.key: c for c in s.instance.tuning.choice_settings(s.household, EXTRACT)}
    assert (choices[ENTRIES].option, choices[ENTRIES].origin) == (MANY, "here")
    x = Extracting(s)
    sent = x.handle(x.add("A list", [], scope=s.household))
    assert MANY_SENTENCE in sent["guidance"]
    s.sort_new("Sorted too", scope=s.household)
    assert MANY_SENTENCE not in str(s.requests[-1])
    assert "alex set Entries of example.extract in Household from Few to Many" in summaries(s.rig)
