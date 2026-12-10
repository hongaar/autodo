"""The router: workloads, policies, candidates, cascade, failover, waiting, budgets, egress.

LLM-001.b/c, LLM-002.b, LLM-003, LLM-004, LLM-005, LLM-006.a, LLM-007.a/b, LLM-008.b, LLM-009,
LLM-015.a/b/c, CON-004.b, CON-006.a.
"""

from __future__ import annotations

import dataclasses
import hashlib
from datetime import UTC, datetime

import pytest

from autodo.core.llm.router import Answered, GatewayError, Waiting
from autodo.core.llm.workloads import confidence_schema
from autodo.ports.llm import ModelAnswer, ModelClass, Unreachable
from tests.fixtures.llm import SUMMARY, Rig, by_workload, entities, summary

MESSAGE = {"subject": "Synthetic subject", "body": "Synthetic body text."}


# ── LLM-001 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("LLM-001.b")
def test_undeclared_workloads_are_refused(rig: Rig) -> None:
    local = rig.model("local-a", summary())
    rig.add("local-a")
    with pytest.raises(GatewayError) as error:
        rig.call("unknown.workload", MESSAGE)
    assert error.value.kind == "unknown workload"
    assert local.received == []


@pytest.mark.spec("LLM-001.c")
def test_invalid_input_is_refused(rig: Rig) -> None:
    local = rig.model("local-a", summary())
    rig.add("local-a")
    with pytest.raises(GatewayError) as error:
        rig.call("test.summary", {"subject": "only a subject"})
    assert error.value.kind == "invalid input"
    assert "'body'" in error.value.detail
    assert local.received == []


# ── LLM-002, LLM-003 ───────────────────────────────────────────────────────
@pytest.mark.spec("LLM-002.b")
def test_a_changed_policy_applies_to_the_next_call(rig: Rig) -> None:
    rig.model("local-a", summary("local"))
    rig.model("small-a", summary("small"))
    rig.model("large-a", summary("large"))
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    rig.add("large-a", "cloud_large")
    assert rig.call("test.summary", MESSAGE).output["summary"] == "local"
    rig.policy("test.summary", "cloud_only", "cloud_large")
    outcome = rig.call("test.summary", MESSAGE)
    assert outcome.output["summary"] == "large"
    assert outcome.connection == "large-a"


@pytest.mark.spec("LLM-003.a")
def test_local_only_never_leaves_the_machine(rig: Rig) -> None:
    cloud = rig.model("small-a", summary())
    rig.add("small-a", "cloud_small")
    rig.add("local-down")  # no fake answers: unreachable
    rig.policy("test.summary", "local_only")
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Waiting)
    assert cloud.received == []


@pytest.mark.spec("LLM-003.b")
def test_cloud_only_skips_local_models_except_for_entity_redaction(rig: Rig) -> None:
    local = rig.model(
        "local-a",
        by_workload(redact_entities=entities(), test_extract={"who": "x", "confidence": 1}),
    )
    cloud = rig.model("small-a", {"who": "Synthetic team", "confidence": 0.95})
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    rig.policy("test.extract", "cloud_only", "cloud_small")
    outcome = rig.call("test.extract", {"text": "Synthetic text."})
    assert isinstance(outcome, Answered)
    assert outcome.connection == "small-a"
    assert [r.workload for r in local.received] == ["redact.entities"]
    assert len(cloud.received) == 1


@pytest.mark.spec("LLM-003.c")
def test_better_scoring_models_come_first(rig: Rig) -> None:
    for name in ("small-low", "small-high", "small-new"):
        rig.model(name, summary(name))
    low = rig.add("small-low", "cloud_small")
    high = rig.add("small-high", "cloud_small")
    rig.add("small-new", "cloud_small")
    from autodo.ports.llm import EvalResult

    now = rig.instance.clock()
    with rig.instance.store.session() as session:
        session.add_eval_result(EvalResult(low.id, "test.summary", 10, 700, 1000, 50, now), None)
        session.add_eval_result(EvalResult(high.id, "test.summary", 10, 900, 1000, 80, now), None)
    rig.policy("test.summary", "cloud_only", "cloud_small")
    order = rig.llm.gateway.candidates("test.summary", (ModelClass.CLOUD_SMALL,))
    assert [c.name for c in order[ModelClass.CLOUD_SMALL]] == [
        "small-high",
        "small-low",
        "small-new",
    ]
    assert rig.call("test.summary", MESSAGE).connection == "small-high"


# ── LLM-004, LLM-005 ───────────────────────────────────────────────────────
@pytest.mark.spec("LLM-004.a")
def test_low_confidence_escalates(rig: Rig) -> None:
    rig.model("local-a", summary("local", 0.55))
    rig.model("small-a", summary("small", 0.92))
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Answered)
    assert outcome.output["summary"] == "small"
    assert not outcome.low_confidence
    attempts = rig.attempts()
    assert [(a.connection_name, a.outcome, a.escalated) for a in attempts] == [
        ("local-a", "escalated", True),
        ("small-a", "accepted", False),
    ]


@pytest.mark.spec("LLM-004.b")
def test_invalid_output_escalates(rig: Rig) -> None:
    rig.model("local-a", {"confidence": 0.99})  # no summary
    rig.model("small-a", summary("small"))
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    outcome = rig.call("test.summary", MESSAGE)
    assert outcome.output["summary"] == "small"
    assert [a.outcome for a in rig.attempts()] == ["invalid", "accepted"]


@pytest.mark.spec("LLM-004.c")
def test_top_of_the_cascade_returns_low_confidence(rig: Rig) -> None:
    rig.model("local-a", summary("local", 0.55))
    rig.add("local-a")
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Answered)
    assert outcome.low_confidence
    assert outcome.output["summary"] == "local"
    assert [a.outcome for a in rig.attempts()] == ["low confidence"]


@pytest.mark.spec("LLM-004.d")
def test_no_valid_answer_anywhere(rig: Rig) -> None:
    rig.model("local-a", "not json")
    rig.model("small-a", {"summary": 3, "confidence": 1})
    rig.model("large-a", {"confidence": 1})
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    rig.add("large-a", "cloud_large")
    with pytest.raises(GatewayError) as error:
        rig.call("test.summary", MESSAGE)
    assert error.value.kind == "no valid output"
    assert [a.outcome for a in rig.attempts()] == ["invalid", "invalid", "invalid"]


# ── LLM-015 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("LLM-015.a")
def test_an_answer_cut_off_at_the_output_limit(rig: Rig) -> None:
    rig.model("local-a", ModelAnswer('{"summary": "A synth', 40, 1024, 5, b"", truncated=True))
    rig.add("local-a")
    rig.policy("test.summary", "local_only")
    with pytest.raises(GatewayError) as error:
        rig.call("test.summary", MESSAGE)
    assert error.value.kind == "no valid output"
    assert "local-a" in str(error.value)
    assert "cut off at the output limit" in str(error.value)


@pytest.mark.spec("LLM-015.c")
@pytest.mark.parametrize(("given", "accepted"), [(95, 0.95), (100, 1.0), (150, None)])
def test_a_confidence_given_as_a_percentage(rig: Rig, given: int, accepted: float | None) -> None:
    rig.model("local-a", summary(confidence=given))
    rig.add("local-a")
    rig.policy("test.summary", "local_only")
    if accepted is None:
        with pytest.raises(GatewayError) as error:
            rig.call("test.summary", MESSAGE)
        assert "wrong shape at confidence" in str(error.value)
        return
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Answered)
    assert outcome.output["confidence"] == accepted


@pytest.mark.spec("LLM-015.b")
def test_a_wrong_shape_is_named_by_its_path(rig: Rig) -> None:
    tools = dataclasses.replace(
        SUMMARY,
        name="test.tools",
        output_schema=confidence_schema(
            {
                "tool_calls": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"tool": {"type": "string"}, "input": {"type": "object"}},
                        "required": ["tool", "input"],
                    },
                }
            },
            ["tool_calls"],
        ),
    )
    rig.llm.registry.register(tools)
    marker = "synthetic-marker-7f3a"
    rig.model(
        "local-a",
        {"tool_calls": [{"tool": "example.search", "input": marker}], "confidence": 0.9},
    )
    rig.add("local-a")
    with pytest.raises(GatewayError) as error:
        rig.call("test.tools", MESSAGE)
    assert "wrong shape at tool_calls/0/input" in str(error.value)
    assert marker not in str(error.value)


@pytest.mark.spec("LLM-005.a")
def test_failover_within_a_class(rig: Rig) -> None:
    rig.model("small-a", Unreachable("the model could not connect"))
    rig.model("small-b", summary("second"))
    rig.add("small-a", "cloud_small")
    rig.add("small-b", "cloud_small")
    rig.policy("test.summary", "cloud_only", "cloud_small")
    outcome = rig.call("test.summary", MESSAGE)
    assert outcome.connection == "small-b"
    attempts = rig.attempts()
    assert [(a.connection_name, a.outcome, a.escalated) for a in attempts] == [
        ("small-a", "unreachable", False),
        ("small-b", "accepted", False),
    ]


# ── LLM-006, LLM-007 ───────────────────────────────────────────────────────
@pytest.mark.spec("LLM-006.a")
def test_nothing_reachable_waits(rig: Rig) -> None:
    rig.add("local-down")
    rig.add("small-down", "cloud_small")
    outcome = rig.call("test.summary", MESSAGE)
    assert isinstance(outcome, Waiting)
    assert outcome.reason == "no model reachable"
    with rig.instance.store.session() as session:
        waits = session.waits_since(datetime(2000, 1, 1, tzinfo=UTC))
    assert waits["test.summary"].count == 1


@pytest.mark.spec("LLM-007.a")
def test_send_goes_out_with_pattern_rules_only(rig: Rig) -> None:
    cloud = rig.model("small-a", {"who": "Jan Jansen", "confidence": 0.95})
    rig.add("small-a", "cloud_small")
    rig.policy("test.extract", "local_first", without="send")
    text = "Jan Jansen pays to NL91ABNA0417164300."
    outcome = rig.call("test.extract", {"text": text})
    assert isinstance(outcome, Answered)
    sent = cloud.received_text()
    assert "Jan Jansen" in sent
    assert "NL91ABNA0417164300" not in sent
    assert "[IBAN_1]" in sent
    egress = rig.attempts(egress_only=True)
    assert egress[0].entities_redacted is False
    page = rig.instance.llm.egress(None, None, 0, 10)[0]
    assert page[0].entities_redacted is False


@pytest.mark.spec("LLM-009.d")
def test_the_count_of_masked_values(rig: Rig) -> None:
    from tests.fixtures.synthetic.camt import fake_iban

    rig.model("small-a", {"who": "x", "confidence": 0.95})
    rig.add("small-a", "cloud_small")
    rig.policy("test.extract", "local_first", without="send")
    first, second = fake_iban(), fake_iban()
    rig.call("test.extract", {"text": f"Pay to {first}, not to {second}, nor {first}."})
    (entry,) = rig.attempts(egress_only=True)
    assert entry.masked == 2
    with rig.instance.store.session() as session:
        rows = session.c.exec_driver_sql("SELECT * FROM llm_attempt").fetchall()
    assert first not in str(rows) and second not in str(rows)


@pytest.mark.spec("LLM-007.b")
def test_wait_holds_the_call(rig: Rig) -> None:
    cloud = rig.model("small-a", {"who": "x", "confidence": 0.95})
    rig.add("small-a", "cloud_small")
    rig.policy("test.extract", "local_first", without="wait")
    outcome = rig.call("test.extract", {"text": "Jan Jansen pays."})
    assert isinstance(outcome, Waiting)
    assert outcome.reason == "no local redaction"
    assert cloud.received == []


# ── LLM-008 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("LLM-008.b")
def test_a_reached_budget_keeps_work_off_the_cloud(rig: Rig) -> None:
    low = {"who": "x", "confidence": 0.4}
    rig.model("local-a", by_workload(test_summary=summary("local", 0.4), test_extract=low))
    cloud = rig.model(
        "small-a",
        by_workload(test_summary=summary("small"), test_extract={"who": "y", "confidence": 0.9}),
        tokens_in=500_000,
        tokens_out=0,
    )
    rig.add("local-a")
    rig.add("small-a", "cloud_small", price_in="1.00", price_out="0")
    rig.policy("test.summary", "local_first", budget="1.00", hide="off")
    assert rig.call("test.summary", MESSAGE).connection == "small-a"  # spends 0.50
    assert rig.call("test.extract", {"text": "t"}).connection == "small-a"  # 0.50 more
    assert len(cloud.received) == 2
    second = rig.call("test.summary", MESSAGE)
    assert isinstance(second, Answered)
    assert second.connection == "local-a"
    assert second.low_confidence
    assert len(cloud.received) == 2
    rig.policy("test.summary", "cloud_only", "cloud_small", budget="1.00", hide="off")
    third = rig.call("test.summary", MESSAGE)
    assert isinstance(third, Waiting)
    assert third.reason == "budget reached"
    assert len(cloud.received) == 2


# ── LLM-009 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("LLM-009.a")
def test_a_cloud_call_is_logged(rig: Rig) -> None:
    cloud = rig.model("cloud-small", summary(), tokens_in=1234, tokens_out=567)
    rig.add("cloud-small", "cloud_small", price_in="0.15", price_out="0.60")
    rig.policy("test.summary", "cloud_only", "cloud_small")
    rig.call("test.summary", MESSAGE, actor="job:test")
    (entry,) = rig.attempts(egress_only=True)
    assert entry.connection_name == "cloud-small"
    assert entry.host == "cloud-small.example.com"
    assert entry.model == "cloud-small-model"
    assert entry.workload == "test.summary"
    assert entry.fields == ("subject", "body")
    from autodo.adapters.llm.fake import request_body

    assert entry.body_sha256 == hashlib.sha256(request_body(cloud.received[0])).hexdigest()
    assert (entry.tokens_in, entry.tokens_out, entry.cost_micro) == (1234, 567, 526)
    assert entry.outcome == "accepted"
    assert entry.actor == "job:test"
    assert entry.instance_id == rig.instance.instance_id


@pytest.mark.spec("LLM-009.b")
def test_no_payloads_are_kept(rig: Rig) -> None:
    rig.model("small-a", summary("synthetic-marker-7f3a"))
    rig.add("small-a", "cloud_small")
    rig.policy("test.summary", "cloud_only", "cloud_small")
    rig.call("test.summary", {"subject": "synthetic-marker-7f3a", "body": "synthetic-marker-7f3a"})
    with rig.instance.store.session() as session:
        tables = [
            r[0]
            for r in session.c.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table'")
        ]
        dump = "\n".join(
            repr(row)
            for table in tables
            for row in session.c.exec_driver_sql(f'SELECT * FROM "{table}"')  # noqa: S608 - names from sqlite_master
        )
    assert "llm_attempt" in tables
    assert "synthetic-marker-7f3a" not in dump
    page = rig.llm.egress(None, None, 0, 50)[0]
    assert "synthetic-marker-7f3a" not in repr(page)


@pytest.mark.spec("LLM-009.c")
def test_local_calls_are_not_egress(rig: Rig) -> None:
    rig.model("local-a", summary())
    rig.add("local-a")
    rig.call("test.summary", MESSAGE)
    assert rig.attempts(egress_only=True) == []
    assert [a.connection_name for a in rig.attempts()] == ["local-a"]


# ── CON-004.b, CON-006.a ───────────────────────────────────────────────────
@pytest.mark.spec("CON-004.b")
def test_portable_connections_of_another_instance_are_used(rig: Rig) -> None:
    rig.model("other-small", summary("portable"))
    rig.model("other-local", summary("tied"))
    _add_foreign(rig, "other-small", "cloud_small", tied=None)
    _add_foreign(rig, "other-local", "local", tied="instance-elsewhere")
    outcome = rig.call("test.summary", MESSAGE)
    assert outcome.connection == "other-small"
    assert rig.factory.models["other-local"].received == []


@pytest.mark.spec("CON-006.a")
def test_a_changed_class_is_used_by_the_next_call(rig: Rig) -> None:
    rig.model("cloud-a", summary("a"))
    made = rig.add("cloud-a", "cloud_small")
    rig.policy("test.summary", "cloud_only", "cloud_large")
    assert isinstance(rig.call("test.summary", MESSAGE), Waiting)
    rig.llm.update_connection(
        "alex",
        made.id,
        "cloud-a",
        "openai_compatible",
        made.base_url,
        made.model,
        "cloud_large",
        "",
        "",
        "",
    )
    outcome = rig.call("test.summary", MESSAGE)
    assert outcome.connection == "cloud-a"
    assert outcome.model_class.value == "cloud_large"


def _add_foreign(rig: Rig, name: str, model_class: str, tied: str | None) -> None:
    from autodo.core.llm.connections import check_connection
    from autodo.ports.store import Attribution

    url = (
        "http://192.168.1.30:11434/v1"
        if model_class == "local"
        else f"https://{name}.example.com/v1"
    )
    fields = check_connection(name, "openai_compatible", url, f"{name}-model", model_class, "", "")
    by = Attribution("user:sam", "instance-elsewhere", rig.instance.clock())
    with rig.instance.store.session() as session:
        session.add_connection(fields, None, tied, by)


# ── LLM-013, LLM-014 ───────────────────────────────────────────────────────
@pytest.mark.spec("LLM-013.a")
def test_a_named_model_does_not_escalate(rig: Rig) -> None:
    rig.model("local-test", summary("local", 0.3))
    cloud = rig.model("small-a", summary("small", 0.95))
    local = rig.add("local-test")
    rig.add("small-a", "cloud_small")
    rig.policy("test.summary", "local_first", threshold="0.8")
    outcome = rig.llm.gateway.call("test.summary", MESSAGE, "user:alex", only=local.id)
    assert isinstance(outcome, Answered)
    assert outcome.connection == "local-test"
    assert cloud.received == []


@pytest.mark.spec("LLM-013.b")
def test_a_named_model_outside_the_mode_waits(rig: Rig) -> None:
    cloud = rig.model("cloud-small", summary("small", 0.95))
    small = rig.add("cloud-small", "cloud_small")
    rig.policy("test.summary", "local_only")
    outcome = rig.llm.gateway.call("test.summary", MESSAGE, "user:alex", only=small.id)
    assert isinstance(outcome, Waiting)
    assert outcome.reason == "no model reachable"
    assert cloud.received == []


@pytest.mark.spec("LLM-014.a")
def test_progress_names_each_model_as_it_is_tried(rig: Rig) -> None:
    rig.model("local-a", summary("local", 0.55))
    rig.model("small-a", summary("small", 0.92))
    rig.add("local-a")
    rig.add("small-a", "cloud_small")
    seen: list[tuple[str, ModelClass]] = []
    rig.llm.gateway.call(
        "test.summary", MESSAGE, "user:alex", progress=lambda n, c: seen.append((n, c))
    )
    assert seen == [("local-a", ModelClass.LOCAL), ("small-a", ModelClass.CLOUD_SMALL)]
