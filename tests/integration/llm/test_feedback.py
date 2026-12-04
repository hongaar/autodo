"""User feedback, personal eval cases and the escalation pause.

MSC-007.a/b/c/d, LLM-012.a/b/c/d. MSC-006.a and ACT-007.a are in tests/integration/assistant.
"""

from __future__ import annotations

from typing import Any

import pytest

from autodo.core.llm.evals import EvalCase
from autodo.ports.assistant import ASSISTANT
from tests.fixtures.llm import SUMMARY, Rig, summary
from tests.fixtures.scopes import assigned, events


def _scopes(rig: Rig) -> tuple[int, int]:
    s = rig.instance.scopes
    return s.add_scope("alex", "Household", None).id, s.add_scope("alex", "Example BV", None).id


def _cases(rig: Rig) -> list[Any]:
    return rig.llm.personal_cases()


# ── personal eval cases (MSC-007) ───────────────────────────────────────────
@pytest.mark.spec("MSC-007.a")
def test_a_correction_becomes_a_case(rig: Rig) -> None:
    household, bv = _scopes(rig)
    rig.model("local-a", assigned(household))
    rig.add("local-a", "local")
    placed = rig.instance.scopes.assign("user:alex", "document", "Invoice", "An invoice", household)
    assert placed.scope_id == household
    rig.instance.scopes.move_item("alex", placed.id, bv)
    [case] = _cases(rig)
    assert case.workload == "scope.assign"
    assert case.expect == {"scope_id": bv}
    assert case.input["item"] == "An invoice"


def _personal(rig: Rig, n: int) -> tuple[int, int]:
    household, bv = _scopes(rig)
    with rig.instance.store.session() as session:
        for i in range(n):
            data = {"item": f"Invoice {i}", "default_scope": household, "scopes": []}
            session.add_personal_case(
                "scope.assign", data, {"scope_id": bv}, rig.claimed.clock(), 200
            )
            rig.claimed.clock.advance(seconds=1)
    return household, bv


@pytest.mark.spec("MSC-007.b")
def test_eval_runs_report_personal_accuracy(rig: Rig) -> None:
    household, bv = _personal(rig, 4)
    rig.model("local-a", assigned(bv), assigned(bv), assigned(bv), assigned(household))
    local = rig.add("local-a", "local")
    outcome = rig.llm.run_evals("alex", local.id)
    assert "scope.assign personal 0.75 over 4 cases" in outcome.message
    [row] = [r for r in rig.llm.score_rows() if r.workload == "scope.assign"]
    assert (row.personal_accuracy_pm, row.personal_cases) == (750, 4)
    assert row.eval_accuracy_pm is None


@pytest.mark.spec("MSC-007.c")
def test_at_most_200_cases(rig: Rig) -> None:
    household, bv = _personal(rig, 200)
    oldest = min(c.id for c in _cases(rig))
    rig.model("local-a", assigned(household))
    rig.add("local-a", "local")
    placed = rig.instance.scopes.assign("user:alex", "document", "Invoice", "An invoice", household)
    rig.instance.scopes.move_item("alex", placed.id, bv)
    cases = _cases(rig)
    assert len(cases) == 200
    assert oldest not in {c.id for c in cases}


@pytest.mark.spec("MSC-007.d")
def test_personal_cases_follow_the_policy(rig: Rig) -> None:
    _personal(rig, 2)
    rig.policy("scope.assign", "local_only")
    cloud_model = rig.model("cloud-a", summary())
    cloud = rig.add("cloud-a", "cloud_small", key="sk-synthetic")
    rig.sets["test.summary"] = [EvalCase({"subject": "s", "body": "b"}, {"summary": "x"})]
    rig.llm.run_evals("alex", cloud.id)
    assert all("Invoice" not in r.input_json for r in cloud_model.received)
    assert [r.workload for r in cloud_model.received] == ["test.summary"]


# ── the escalation pause (LLM-012) ──────────────────────────────────────────
def _history(rig: Rig, agree: int, total: int) -> list[str]:
    """``total`` accepted local answers of test.summary with user outcomes, oldest first."""
    rig.model("local-a", *([summary(confidence=0.95)] * total), summary(confidence=0.55))
    rig.add("local-a", "local")
    calls = [
        rig.call(SUMMARY.name, {"subject": "s", "body": f"b{i}"}).call_id for i in range(total)
    ]
    with rig.instance.store.session() as session:
        for i, call_id in enumerate(calls):
            outcome = "agree" if i >= total - agree else "disagree"
            session.set_feedback(call_id, "alex", outcome, rig.claimed.clock())
            rig.claimed.clock.advance(seconds=1)
    return calls


def _cloud(rig: Rig) -> Any:
    model = rig.model("small-a", summary(confidence=0.92))
    rig.add("small-a", "cloud_small", key="sk-synthetic")
    return model


def _row(rig: Rig) -> Any:
    return next(r for r in rig.llm.workload_rows() if r.workload.name == SUMMARY.name).graduation


@pytest.mark.spec("LLM-012.a")
def test_escalation_pauses(rig: Rig) -> None:
    _history(rig, 46, 50)
    cloud = _cloud(rig)
    answer = rig.call(SUMMARY.name, {"subject": "s", "body": "new"})
    assert answer.connection == "local-a" and not answer.low_confidence
    assert cloud.received == []
    row = _row(rig)
    assert (row.paused, row.share_pm) == (True, 920)
    latest = next(e for e in events(rig) if e.kind == "graduation")
    assert latest.actor == ASSISTANT and "paused" in latest.summary and "92%" in latest.summary


@pytest.mark.spec("LLM-012.b")
def test_the_pause_ends_when_agreement_drops(rig: Rig) -> None:
    calls = _history(rig, 46, 50)
    cloud = _cloud(rig)
    rig.call(SUMMARY.name, {"subject": "s", "body": "new"})
    with rig.instance.store.session() as session:
        for call_id in calls[-2:]:
            session.set_feedback(call_id, "alex", "disagree", rig.claimed.clock())
            rig.claimed.clock.advance(seconds=1)
    answer = rig.call(SUMMARY.name, {"subject": "s", "body": "newer"})
    assert answer.connection == "small-a"
    assert len(cloud.received) == 1
    latest = next(e for e in events(rig) if e.kind == "graduation")
    assert latest.actor == ASSISTANT and "resumed" in latest.summary


@pytest.mark.spec("LLM-012.c")
def test_invalid_output_still_escalates(rig: Rig) -> None:
    _history(rig, 46, 50)
    local = rig.factory.models["local-a"]
    local.answers[:] = [{"confidence": 0.9}]
    _cloud(rig)
    answer = rig.call(SUMMARY.name, {"subject": "s", "body": "new"})
    assert answer.connection == "small-a"


@pytest.mark.spec("LLM-012.d")
def test_too_few_outcomes(rig: Rig) -> None:
    _history(rig, 20, 20)
    cloud = _cloud(rig)
    answer = rig.call(SUMMARY.name, {"subject": "s", "body": "new"})
    assert answer.connection == "small-a" and len(cloud.received) == 1
    assert _row(rig).paused is False
