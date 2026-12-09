"""The developer eval harness (MSC-005.a, MSC-009.a)."""

from __future__ import annotations

import json
import re
import socket
from pathlib import Path
from typing import Any

import pytest

from autodo.core.llm.evals import packaged_eval_set, tuning_eval_set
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


def _tuning_answer(sent: list[dict[str, Any]]) -> Any:
    """A model that answers the generic category, unless an example of the same kind of mail
    from the same sender says otherwise; it records each request's input."""
    generic = {
        (c.input["mail"]["from"], c.input["mail"]["subject"]): c.generic
        for c in tuning_eval_set("mail.triage") or []
    }

    def answer(request: Received) -> Reply:
        data: dict[str, Any] = json.loads(request.json["messages"][1]["content"])
        sent.append(data)
        mail = data["mail"]
        category = generic[(mail["from"], mail["subject"])]
        kind = category
        for example in data.get("examples", []):
            same = generic.get((example["from"], example["subject"])) == kind
            if example["from"] == mail["from"] and same:
                category = example["category"]
                break
        reply = {"category": category, "reason": "synthetic", "confidence": 0.9}
        return openai_reply(json.dumps(reply))

    return answer


@pytest.mark.spec("MSC-009.a")
def test_tuning_eval_set_with_and_without_examples(capsys: pytest.CaptureFixture[str]) -> None:
    cases = tuning_eval_set("mail.triage") or []
    differ = [c for c in cases if c.expect["category"] != c.generic]
    assert cases and len(differ) * 4 >= len(cases)
    sent: list[dict[str, Any]] = []
    with api_server() as server:
        server.reply = _tuning_answer(sent)  # type: ignore[method-assign]
        code = main(
            [
                "--workload",
                "mail.triage",
                "--tuning",
                "--base-url",
                f"{server.url}/v1",
                "--model",
                "small-local",
            ]
        )
    out = capsys.readouterr().out
    assert code == 0, out
    assert f"cases           {len(cases)} ({len(differ)} where the household differs)" in out
    without = re.search(r"without examples\s+accuracy ([\d.]+), where it differs ([\d.]+)", out)
    with_ = re.search(r"with examples\s+accuracy ([\d.]+), where it differs ([\d.]+)", out)
    assert without and with_, out
    assert float(without[2]) == 0.0
    assert float(with_[1]) > float(without[1]) and float(with_[2]) > 0.0
    assert len(sent) == 2 * len(cases)
    assert not any("examples" in d for d in sent[: len(cases)])
    second = sent[len(cases) :]
    assert any("examples" in d for d in second)
    order = [(c.input["mail"]["from"], c.input["mail"]["subject"]) for c in cases]
    for position, data in enumerate(second):
        assert order[position] == (data["mail"]["from"], data["mail"]["subject"])
        examples = data.get("examples", [])
        assert len(examples) <= 8
        earlier = set(order[:position])
        assert all((e["from"], e["subject"]) in earlier for e in examples)
