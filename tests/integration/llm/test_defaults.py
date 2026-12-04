"""The defaults every task uses, hiding names first, and being told about it.

LLM-014.b, LLM-016.c, RED-004.b, RED-004.c.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest

from autodo.adapters.llm.fake import FakeModel
from autodo.core.llm.router import Answered
from autodo.core.llm.workloads import Mode, Policy, Thinking
from autodo.ports.llm import ModelClass
from tests.fixtures.llm import SUMMARY, Rig, by_workload, entities, make_rig, summary
from tests.fixtures.scopes import summaries

TEXT = {"text": "Jan Jansen pays to NL91ABNA0417164300."}


@pytest.fixture
def bare(tmp_path: Path) -> Iterator[Rig]:
    """A rig whose defaults were never saved."""
    made = make_rig(tmp_path / "state", defaults=False)
    yield made
    made.instance.close()


def _models(rig: Rig, who: str = "nobody") -> tuple[FakeModel, FakeModel]:
    local = rig.model(
        "local-test",
        by_workload(
            redact_entities=entities(("name", "Jan Jansen")),
            test_extract={"who": who, "confidence": 0.95},
            test_summary=summary(),
        ),
    )
    cloud = rig.model(
        "cloud-small",
        by_workload(test_extract={"who": "[NAME_1]", "confidence": 0.95}, test_summary=summary()),
    )
    rig.add("local-test")
    rig.add("cloud-small", "cloud_small")
    return local, cloud


@pytest.mark.spec("LLM-014.b")
def test_told_when_names_are_hidden(rig: Rig) -> None:
    _models(rig)
    rig.policy("test.extract", "cloud_only", "cloud_small", hide="on")
    seen: list[tuple[str, object]] = []
    rig.llm.gateway.call(
        "test.extract",
        TEXT,
        "user:alex",
        progress=lambda name, c: seen.append((name, c)),
        redacting=lambda name: seen.append(("redacting", name)),
    )
    assert seen == [("redacting", "local-test"), ("cloud-small", ModelClass.CLOUD_SMALL)]


@pytest.mark.spec("LLM-016.c")
def test_recommended_defaults_before_the_first_save(bare: Rig) -> None:
    declared = replace(
        SUMMARY,
        name="test.declared",
        default_policy=Policy(Mode.LOCAL_ONLY, threshold_pm=900, judge_rate_pm=0),
    )
    bare.llm.registry.register(declared)
    policy = bare.llm.gateway.policy(declared)
    assert (policy.mode, policy.threshold_pm) == (Mode.LOCAL_FIRST, 700)
    assert policy.thinking is Thinking.OFF
    local = bare.model("local-test", summary("local", 0.75))
    bare.add("local-test")
    outcome = bare.call("test.declared", {"subject": "s", "body": "b"})
    assert isinstance(outcome, Answered) and outcome.connection == "local-test"
    assert not outcome.low_confidence
    assert len(local.received) == 1


@pytest.mark.spec("RED-004.b")
def test_hiding_names_turned_off_in_the_defaults(rig: Rig) -> None:
    local, cloud = _models(rig)
    rig.policy("test.extract", "cloud_only", "cloud_small", hide="off")
    outcome = rig.call("test.extract", TEXT)
    assert isinstance(outcome, Answered)
    assert local.received == []
    sent = cloud.received_text()
    assert "Jan Jansen" in sent and "NL91ABNA0417164300" not in sent and "[IBAN_1]" in sent
    assert any("changed the defaults" in e and "hide names first off" in e for e in summaries(rig))


@pytest.mark.spec("RED-004.c")
def test_hiding_names_is_on_before_the_defaults_are_saved(bare: Rig) -> None:
    local, cloud = _models(bare)
    bare.llm.set_policy("alex", "test.summary", "cloud_only")
    bare.call("test.summary", {"subject": "Synthetic", "body": "Jan Jansen wrote"})
    assert [r.workload for r in local.received] == ["redact.entities"]
    assert "Jan Jansen" not in cloud.received[0].input_json
