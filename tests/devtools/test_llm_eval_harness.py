"""The developer eval harness (MSC-005.a)."""

from __future__ import annotations

import json
import socket
from pathlib import Path
from typing import Any

import pytest

from autodo.core.llm.evals import packaged_eval_set
from tests.fixtures.llm_servers import Received, Reply, api_server, openai_reply
from tools.llm_eval.__main__ import main


def _answer_from_case(request: Received) -> Reply:
    """Answers every case correctly, except the ones mentioning 'Daan'."""
    texts: list[str] = json.loads(request.json["messages"][1]["content"])["texts"]
    for case in packaged_eval_set("redact.entities") or []:
        if case.input["texts"] == texts:
            found: Any = case.expect["entities"]
            if "Daan" in texts[0]:
                found = []
            return openai_reply(json.dumps({"entities": found, "confidence": 0.9}))
    return openai_reply("{}")


@pytest.mark.spec("MSC-005.a")
def test_harness_against_a_test_server(capsys: pytest.CaptureFixture[str]) -> None:
    with api_server() as server:
        server.reply = lambda request: server.received.append(request) or _answer_from_case(request)  # type: ignore[method-assign]
        code = main(
            [
                "--workload",
                "redact.entities",
                "--base-url",
                f"{server.url}/v1",
                "--model",
                "small-local",
            ]
        )
    out = capsys.readouterr().out
    assert code == 0
    cases = len(packaged_eval_set("redact.entities") or [])
    assert f"cases           {cases}" in out
    assert f"accuracy        {(cases - 1) / cases:.2f}" in out
    assert "schema-valid    1.00" in out
    assert "median latency" in out
    assert len(server.received) == cases


@pytest.mark.spec("MSC-005.a")
def test_harness_needs_an_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[object] = []
    monkeypatch.setattr(socket.socket, "connect", lambda *a: opened.append(a))  # pyright: ignore[reportUnknownLambdaType]
    with pytest.raises(SystemExit) as exit_:
        main(["--workload", "redact.entities"])
    assert exit_.value.code != 0
    assert opened == []


def test_harness_is_not_in_the_gate() -> None:
    gate = Path(__file__).parents[2] / "tools" / "gate"
    assert not any("llm_eval" in f.read_text() for f in gate.glob("*.py"))
