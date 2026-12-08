"""The assistant writes in the instance language, and eval sets cover Dutch (LNG-003, LNG-004)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest

from autodo.core.assistant.chat import CHAT_RESPOND
from autodo.core.llm.builtin import REDACT_ENTITIES
from autodo.core.llm.evals import EvalCase, packaged_eval_set
from autodo.core.llm.workloads import LANGUAGE_SENTENCES, confidence_schema
from autodo.core.mail.triage import MAIL_EXTRACT_ACTIONS, MAIL_TRIAGE
from autodo.ports.jobs import JobStatus
from autodo.ports.llm import ModelRequest
from tests.fixtures.llm import EXTRACT, Rig, by_workload, entities, make_rig

DUTCH = LANGUAGE_SENTENCES["nl"]
ENGLISH = LANGUAGE_SENTENCES["en"]


@pytest.fixture
def mail_rig(tmp_path: Path) -> Iterator[Rig]:
    made = make_rig(tmp_path / "state", builtin_modules=True)
    if made.llm.registry.get(CHAT_RESPOND.name) is None:
        made.llm.registry.register(CHAT_RESPOND)
    yield made
    made.instance.close()


def _first_input(workload: str) -> dict[str, object]:
    cases = packaged_eval_set(workload)
    assert cases
    return cases[0].input


def _chat_answer() -> dict[str, object]:
    return {"reply": "Dinsdag.", "tool_calls": [], "confidence": 0.9}


def _triage_answer() -> dict[str, object]:
    return {"category": "fyi", "reason": "Alleen ter info.", "confidence": 0.9}


@pytest.mark.spec("LNG-003.a")
def test_the_language_travels_with_the_request(mail_rig: Rig) -> None:
    rig = mail_rig
    rig.instance.set_language("alex", "nl")
    local = rig.model(
        "local-a",
        by_workload(
            chat_respond=_chat_answer(),
            mail_triage=_triage_answer(),
            redact_entities=entities(),
        ),
    )
    rig.add("local-a")
    rig.call(CHAT_RESPOND.name, _first_input(CHAT_RESPOND.name))
    rig.call(MAIL_TRIAGE.name, _first_input(MAIL_TRIAGE.name))
    rig.call(REDACT_ENTITIES.name, {"texts": ["Beste Jan Jansen"]})
    sent = {r.workload: r.instructions for r in local.received}
    assert sent[CHAT_RESPOND.name].endswith(DUTCH)
    assert sent[MAIL_TRIAGE.name].endswith(DUTCH)
    assert DUTCH not in sent[REDACT_ENTITIES.name]
    assert ENGLISH not in sent[REDACT_ENTITIES.name]
    # Every call is still measured as before (MSC-001).
    assert {a.workload for a in rig.attempts()} >= {CHAT_RESPOND.name, MAIL_TRIAGE.name}


@pytest.mark.spec("LNG-003.a")
def test_the_language_sentence_goes_through_the_egress_log(mail_rig: Rig) -> None:
    rig = mail_rig
    rig.instance.set_language("alex", "nl")
    rig.model("local-a", entities())
    rig.add("local-a")
    cloud = rig.model("small-a", _triage_answer())
    rig.add("small-a", "cloud_small")
    rig.policy(MAIL_TRIAGE.name, "cloud_only", "cloud_small")
    rig.call(MAIL_TRIAGE.name, _first_input(MAIL_TRIAGE.name))
    assert cloud.received[0].instructions.endswith(DUTCH)
    with rig.instance.store.session() as session:
        assert session.count_egress(MAIL_TRIAGE.name) == 1


@pytest.mark.spec("LNG-003.b")
def test_a_language_change_keeps_stored_texts(mail_rig: Rig) -> None:
    rig = mail_rig
    rig.instance.set_language("alex", "nl")
    local = rig.model("local-a", _triage_answer())
    rig.add("local-a")
    scope = rig.instance.scopes.add_scope("alex", "Household", None)
    rig.instance.todos.add("alex", scope.id, "Factuur betalen")
    rig.call(MAIL_TRIAGE.name, _first_input(MAIL_TRIAGE.name))
    rig.instance.set_language("alex", "en")
    rig.call(MAIL_TRIAGE.name, _first_input(MAIL_TRIAGE.name))
    assert local.received[0].instructions.endswith(DUTCH)
    assert local.received[-1].instructions.endswith(ENGLISH)
    assert [t.title for t in rig.instance.todos.todos()] == ["Factuur betalen"]
    with rig.instance.store.session() as session:
        events = [e.summary for e in session.list_events(0, 100)]
    assert any("changed the language from en to nl" in s for s in events)
    assert any("changed the language from nl to en" in s for s in events)


@pytest.mark.spec("LNG-004.a")
def test_dutch_cases_exist() -> None:
    for workload in (MAIL_TRIAGE, MAIL_EXTRACT_ACTIONS, CHAT_RESPOND, REDACT_ENTITIES):
        cases = packaged_eval_set(workload.name)
        assert cases is not None
        count = Counter(c.language for c in cases)
        assert count["nl"] >= 3, workload.name
        assert count["en"] >= 3, workload.name
        assert set(count) == {"en", "nl"}


def _triage_cases() -> list[EvalCase]:
    english = [EvalCase({"text": f"english {n}"}, {"category": "fyi"}) for n in range(3)]
    dutch = [EvalCase({"text": f"nederlands {n}"}, {"category": "fyi"}, (), "nl") for n in range(3)]
    return english + dutch


LANGUAGE_TASK = replace(
    EXTRACT,
    name="test.language",
    output_schema=confidence_schema({"category": {"type": "string"}}, ["category"]),
    eval_fields=("category",),
    writes_for_people=True,
)


@pytest.mark.spec("LNG-004.b")
def test_accuracy_per_language(rig: Rig) -> None:
    rig.llm.registry.register(LANGUAGE_TASK)
    rig.sets.clear()

    def answer(request: ModelRequest) -> dict[str, object]:
        # Right on every English case and on one of three Dutch ones, each told its own language.
        if DUTCH in request.instructions and "nederlands 0" not in request.input_json:
            return {"category": "noise", "confidence": 0.9}
        return {"category": "fyi", "confidence": 0.9}

    rig.model("local-a", answer)
    local = rig.add("local-a")
    rig.sets[LANGUAGE_TASK.name] = _triage_cases()
    outcome = rig.llm.run_evals("alex", local.id)
    assert outcome.status is JobStatus.SUCCEEDED, outcome.message
    (row,) = [r for r in rig.llm.score_rows() if r.workload == LANGUAGE_TASK.name]
    assert row.eval_accuracy_pm == 667
    assert dict(row.eval_by_language) == {"en": 1000, "nl": 333}


@pytest.mark.spec("LNG-004.c")
def test_eval_runs_respect_the_mode_in_every_language(rig: Rig) -> None:
    cloud = rig.model("small-a", {"category": "fyi", "confidence": 0.9})
    small = rig.add("small-a", "cloud_small")
    rig.sets.clear()
    rig.sets[REDACT_ENTITIES.name] = [
        c for c in packaged_eval_set(REDACT_ENTITIES.name) or [] if c.language in ("en", "nl")
    ]
    rig.llm.run_evals("alex", small.id)
    assert REDACT_ENTITIES.name not in {r.workload for r in cloud.received}
