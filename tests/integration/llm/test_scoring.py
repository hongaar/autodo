"""Measurements, eval runs and the sampled judge (MSC-001.a, MSC-002, MSC-003)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from autodo.core.llm.evals import EvalCase
from autodo.core.llm.router import Answered
from autodo.ports.jobs import JobStatus
from tests.fixtures.llm import SUMMARY, Rig, entities, summary

MESSAGE = {"subject": "Synthetic subject", "body": "Pay NL91ABNA0417164300."}
LONG_AGO = datetime(2000, 1, 1, tzinfo=UTC)


@pytest.mark.spec("MSC-001.a")
def test_a_cascade_is_measured_per_attempt(rig: Rig) -> None:
    rig.model("local-a", summary("local", 0.5), latency_ms=40, tokens_in=50, tokens_out=10)
    rig.model("small-a", summary("small", 0.9), latency_ms=300, tokens_in=60, tokens_out=12)
    rig.add("local-a")
    rig.add("small-a", "cloud_small", price_in="1", price_out="2")
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Answered)
    attempts = rig.attempts()
    assert {a.call_id for a in attempts} == {outcome.call_id}
    local, cloud = attempts
    assert (local.outcome, local.latency_ms, local.tokens_in, local.cost_micro) == (
        "escalated",
        40,
        50,
        0,
    )
    assert (cloud.outcome, cloud.latency_ms, cloud.tokens_in, cloud.cost_micro) == (
        "accepted",
        300,
        60,
        84,
    )
    assert local.confidence_pm == 500 and cloud.confidence_pm == 900
    assert local.schema_valid and cloud.schema_valid


def _entity_cases() -> list[EvalCase]:
    return [
        EvalCase(
            {"texts": [f"Synthetic text {i} by Jan Jansen."]},
            {"entities": [{"kind": "name", "text": "Jan Jansen"}]},
        )
        for i in range(5)
    ]


@pytest.mark.spec("MSC-002.a")
def test_an_eval_run_records_accuracy(rig: Rig) -> None:
    right = entities(("name", "Jan Jansen"))
    wrong = entities(("name", "Someone Else"))
    rig.model("local-a", right, right, wrong, right, right)
    local = rig.add("local-a")
    rig.sets["redact.entities"] = _entity_cases()
    outcome = rig.llm.run_evals("alex", local.id)
    assert outcome.status is JobStatus.SUCCEEDED
    assert "redact.entities 0.80 over 5 cases" in outcome.message
    (row,) = [r for r in rig.llm.score_rows() if r.workload == "redact.entities"]
    assert row.eval_accuracy_pm == 800
    assert row.eval_at == rig.instance.clock()
    with rig.instance.store.session() as session:
        runs = [r for r in session.list_job_runs() if r.job == "llm.evals"]
    assert runs[-1].started_by == "user:alex"
    assert rig.llm.eval_runs()[0].endswith(outcome.message)


@pytest.mark.spec("MSC-002.b")
def test_eval_runs_respect_the_mode(rig: Rig) -> None:
    cloud = rig.model("small-a", summary("Synthetic summary"))
    small = rig.add("small-a", "cloud_small")
    rig.sets["redact.entities"] = _entity_cases()
    rig.sets["test.summary"] = [
        EvalCase({"subject": "s", "body": "b"}, {"summary": "Synthetic summary"})
    ]
    outcome = rig.llm.run_evals("alex", small.id)
    assert outcome.status is JobStatus.SUCCEEDED
    assert [r.workload for r in cloud.received] == ["test.summary"]
    assert "redact.entities" not in outcome.message
    rig.policy("test.summary", "cloud_only", "cloud_large")
    assert rig.llm.run_evals("alex", small.id).status is JobStatus.SUCCEEDED
    assert len(cloud.received) == 2
    rig.policy("test.summary", "local_only")
    assert rig.llm.run_evals("alex", small.id).status is JobStatus.FAILED
    assert len(cloud.received) == 2


@pytest.mark.spec("MSC-003.a")
def test_a_sampled_call_is_judged(rig: Rig) -> None:
    rig.model("local-a", summary("local", 0.95))
    judge = rig.model("large-a", {"rating": 0.9, "reason": "fine", "confidence": 1})
    local = rig.add("local-a")
    rig.add("large-a", "cloud_large")
    rig.policy("test.summary", "local_first", judge_rate="1.0")
    rig.rolls[0] = 0.5
    outcome = rig.call("test.summary", MESSAGE)
    assert outcome.connection == "local-a"
    (request,) = judge.received
    assert request.workload == "judge"
    assert "NL91ABNA0417164300" not in request.input_json
    assert "[IBAN_1]" in request.input_json and "local" in request.input_json
    (row,) = [r for r in rig.llm.score_rows() if r.workload == "test.summary"]
    assert (row.connection_id, row.judge_mean_pm, row.judgements) == (local.id, 900, 1)
    (egress,) = rig.attempts(egress_only=True)
    assert (egress.workload, egress.billed_workload) == ("judge", "test.summary")


@pytest.mark.spec("MSC-003.b")
def test_local_only_workloads_are_never_judged(rig: Rig) -> None:
    rig.model("local-a", summary())
    judge = rig.model("large-a", {"rating": 1, "confidence": 1})
    rig.add("local-a")
    rig.add("large-a", "cloud_large")
    rig.policy("test.summary", "local_only", judge_rate="1")
    rig.rolls[0] = 0.0
    for _ in range(20):
        rig.call("test.summary", MESSAGE)
    assert judge.received == []
    with rig.instance.store.session() as session:
        assert session.list_judgements(LONG_AGO) == []
    assert rig.llm.gateway.policy(SUMMARY).judge_rate_pm == 0


@pytest.mark.spec("MSC-003.c")
@pytest.mark.parametrize("situation", ["no judge", "budget"])
def test_no_judge_available(rig: Rig, situation: str) -> None:
    rig.model("local-a", summary("local", 0.95))
    rig.add("local-a")
    if situation == "budget":
        rig.model("large-a", {"rating": 1, "confidence": 1})
        rig.add("large-a", "cloud_large")
        rig.policy("test.summary", "local_first", judge_rate="1", budget="0")
    else:
        rig.policy("test.summary", "local_first", judge_rate="1")
    rig.rolls[0] = 0.0
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Answered) and outcome.output["summary"] == "local"
    with rig.instance.store.session() as session:
        (judgement,) = session.list_judgements(LONG_AGO)
    expected = "budget reached" if situation == "budget" else "no model reachable"
    assert (judgement.rating_pm, judgement.skip_reason) == (None, expected)
