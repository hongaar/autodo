"""The steps a model writes for a todo are required (mail/triage MTR-019.c, tasks/todos
TDO-012; change ``actionable-todo-cards``)."""

from __future__ import annotations

import jsonschema
import pytest

from autodo.core.mail.triage import MAIL_EXTRACT_ACTIONS
from autodo.core.todos.how import TODO_HOW, how_input


@pytest.mark.spec("MTR-019.c")
def test_steps_are_asked_for_every_todo() -> None:
    schema = MAIL_EXTRACT_ACTIONS.output_schema
    todo = schema["properties"]["todos"]["items"]
    assert "details" in todo["required"]
    steps = todo["properties"]["details"]["properties"]["steps"]
    assert todo["properties"]["details"]["required"] == ["steps"]
    assert (steps["minItems"], steps["maxItems"]) == (1, 5)
    without = {
        "todos": [{"title": "Sign it", "due": "", "details": {}}],
        "reason": "r",
        "events": [],
    }
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**without, "confidence": 0.9}, schema)
    jsonschema.validate(
        {
            "todos": [{"title": "Sign it", "due": "", "details": {"steps": ["Open the portal."]}}],
            "events": [],
            "reason": "r",
            "confidence": 0.9,
        },
        schema,
    )


def test_the_how_request_fits_its_schema() -> None:
    data = how_input("Sign it", None, None, None, "## Scope 1: Household")
    jsonschema.validate(data, TODO_HOW.input_schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"steps": [], "confidence": 0.9}, TODO_HOW.output_schema)


@pytest.mark.spec("MTR-019.d")
def test_the_done_words_are_asked_for() -> None:
    todo = MAIL_EXTRACT_ACTIONS.output_schema["properties"]["todos"]["items"]
    assert "done_words" in todo["properties"]["details"]["properties"]
    assert "done_words" in MAIL_EXTRACT_ACTIONS.instructions


@pytest.mark.spec("MTR-054.a")
def test_when_where_and_what_to_copy_are_asked_for() -> None:
    todo = MAIL_EXTRACT_ACTIONS.output_schema["properties"]["todos"]["items"]
    details = todo["properties"]["details"]
    assert {"why", "copy"} <= set(details["properties"])
    assert not {"why", "copy"} & set(details["required"])
    assert set(details["properties"]["copy"]["items"]["required"]) == {"label", "value"}
    assert "Give why, " in MAIL_EXTRACT_ACTIONS.instructions
    assert "Give copy, " in MAIL_EXTRACT_ACTIONS.instructions
