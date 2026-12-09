"""Eval matching for tool calls, and the packaged ``chat.respond`` set (assistant-core task 7.9)."""

from __future__ import annotations

from autodo.core.assistant.chat import CHAT_RESPOND
from autodo.core.llm.evals import matches, packaged_eval_set


def test_tool_calls_match_on_the_fields_named() -> None:
    expect = {"tool_calls": [{"tool": "memory.search"}]}
    assert matches(expect, {"tool_calls": [{"tool": "memory.search", "input": {"text": "x"}}]})
    assert not matches(expect, {"tool_calls": [{"tool": "subject.read", "input": {}}]})
    assert not matches(expect, {"tool_calls": []})
    assert matches({"tool_calls": []}, {"tool_calls": []})
    exact = {"tool_calls": [{"tool": "memory.search", "input": {"text": "x"}}]}
    assert not matches(exact, {"tool_calls": [{"tool": "memory.search", "input": {"text": "y"}}]})


def test_other_fields_still_match_exactly() -> None:
    expect = {"entities": [{"kind": "name", "text": "Jan Jansen"}]}
    found = {"entities": [{"kind": "name", "text": "Jan Jansen", "extra": 1}]}
    assert not matches(expect, found)


def test_the_chat_set_is_valid_input() -> None:
    import jsonschema

    cases = packaged_eval_set(CHAT_RESPOND.name)
    assert cases and len(cases) >= 8
    for case in cases:
        jsonschema.validate(case.input, CHAT_RESPOND.input_schema)
        assert set(case.expect) <= {"tool_calls", "known"} and "tool_calls" in case.expect
        offered = {t["name"] for t in case.input["tools"]}
        assert {c["tool"] for c in case.expect["tool_calls"]} <= offered
