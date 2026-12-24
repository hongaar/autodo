"""The assistant writes in the instance language, and eval sets cover Dutch (LNG-003, LNG-011)."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.assistant.chat import CHAT_RESPOND
from autodo.core.llm.evals import packaged_eval_set
from autodo.core.llm.workloads import LANGUAGE_SENTENCES, MAIL_NAMES, instructions_for
from autodo.core.mail.triage import MAIL_EXTRACT_ACTIONS, MAIL_TRIAGE
from autodo.core.memory.update import MEMORY_UPDATE
from autodo.core.scopes.workloads import SCOPE_ASSIGN
from tests.fixtures.llm import Rig, by_workload, make_rig
from tests.fixtures.scopes import assigned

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


@pytest.mark.spec("LNG-013.b")
@pytest.mark.parametrize("language", ["en", "nl"])
def test_the_assistant_uses_the_names_of_the_mail_page(language: str) -> None:
    said = MAIL_NAMES[language]
    texts = json.loads(Path(f"frontend/src/screens/mail/texts/{language}.json").read_text("utf-8"))
    for folder in ("needs_you", "for_reading", "put_away"):
        assert texts[f"mail.folder.{folder}"].casefold() in said.casefold()
    for workload in (CHAT_RESPOND, MAIL_TRIAGE, MAIL_EXTRACT_ACTIONS, MEMORY_UPDATE):
        assert said in instructions_for(workload, language)
    assert said not in instructions_for(SCOPE_ASSIGN, language)


@pytest.mark.spec("LNG-003.a")
def test_the_language_travels_with_the_request(mail_rig: Rig) -> None:
    rig = mail_rig
    rig.instance.set_language("alex", "nl")
    household = rig.instance.scopes.default_area().id
    local = rig.model(
        "local-a",
        by_workload(
            chat_respond=_chat_answer(),
            mail_triage=_triage_answer(),
            scope_assign=assigned(household),
        ),
    )
    rig.add("local-a")
    rig.call(CHAT_RESPOND.name, _first_input(CHAT_RESPOND.name))
    rig.call(MAIL_TRIAGE.name, _first_input(MAIL_TRIAGE.name))
    rig.instance.scopes.assign("user:alex", "document", "Brief", "Een brief", household)
    sent = {r.workload: r.instructions for r in local.received}
    assert sent[CHAT_RESPOND.name].endswith(DUTCH)
    assert sent[MAIL_TRIAGE.name].endswith(DUTCH)
    assert DUTCH not in sent["scope.assign"]
    assert ENGLISH not in sent["scope.assign"]
    # Every call is still measured as before (MSC-010).
    assert {a.workload for a in rig.attempts()} >= {CHAT_RESPOND.name, MAIL_TRIAGE.name}


@pytest.mark.spec("LNG-003.a")
def test_the_language_sentence_goes_through_the_egress_log(mail_rig: Rig) -> None:
    rig = mail_rig
    rig.instance.set_language("alex", "nl")
    cloud = rig.model("small-a", _triage_answer())
    rig.add("small-a", "cloud")
    rig.call(MAIL_TRIAGE.name, _first_input(MAIL_TRIAGE.name))
    assert cloud.received[0].instructions.endswith(DUTCH)
    with rig.instance.store.session() as session:
        assert session.count_egress(MAIL_TRIAGE.name) == 1


@pytest.mark.spec("LNG-015.a")
def test_the_language_comes_first_in_the_answer(mail_rig: Rig) -> None:
    rig = mail_rig
    rig.instance.set_language("alex", "nl")
    household = rig.instance.scopes.default_area().id
    local = rig.model(
        "local-a",
        by_workload(
            mail_triage={"language": "nl", **_triage_answer()}, scope_assign=assigned(household)
        ),
    )
    rig.add("local-a")
    rig.call(MAIL_TRIAGE.name, _first_input(MAIL_TRIAGE.name))
    rig.instance.scopes.assign("user:alex", "document", "Brief", "Een brief", household)
    asked = {r.workload: r.output_schema for r in local.received}
    assert next(iter(asked[MAIL_TRIAGE.name]["properties"])) == "language"
    assert "language" in asked[MAIL_TRIAGE.name]["required"]
    assert "language" not in asked["scope.assign"]["properties"]


@pytest.mark.spec("LNG-003.b")
def test_a_language_change_keeps_stored_texts(mail_rig: Rig) -> None:
    rig = mail_rig
    rig.instance.set_language("alex", "nl")
    local = rig.model("local-a", _triage_answer())
    rig.add("local-a")
    scope = rig.instance.scopes.default_area()
    rig.instance.todos.add("alex", scope.id, "Factuur betalen")
    rig.call(MAIL_TRIAGE.name, _first_input(MAIL_TRIAGE.name))
    rig.instance.set_language("alex", "en")
    rig.call(MAIL_TRIAGE.name, _first_input(MAIL_TRIAGE.name))
    assert local.received[0].instructions.endswith(DUTCH)
    assert local.received[-1].instructions.endswith(ENGLISH)
    assert [t.title for t in rig.instance.todos.todos()] == ["Factuur betalen"]
    with rig.instance.store.session() as session:
        events = [(e.code, e.facts) for e in session.list_events(0, 100)]
    assert ("language.set", {"old": "en", "language": "nl"}) in events
    assert ("language.set", {"old": "nl", "language": "en"}) in events


@pytest.mark.spec("LNG-011.a")
def test_dutch_cases_exist() -> None:
    for workload in (MAIL_TRIAGE, MAIL_EXTRACT_ACTIONS, CHAT_RESPOND):
        cases = packaged_eval_set(workload.name)
        assert cases is not None
        count = Counter(c.language for c in cases)
        assert count["nl"] >= 3, workload.name
        assert count["en"] >= 3, workload.name
        assert set(count) == {"en", "nl"}
