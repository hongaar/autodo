"""The developer eval harness (MSC-005.a, MSC-008.a, MSC-009.a, LNG-011.b)."""

from __future__ import annotations

import dataclasses
import json
import re
import socket
from pathlib import Path
from typing import Any

import pytest

import tools.llm_eval.__main__ as harness
from autodo.adapters.names.fake import FakeNameFinder
from autodo.core.llm.evals import EvalCase, packaged_eval_set, tuning_eval_set
from autodo.core.llm.redaction import KnownValue
from tests.fixtures.llm_servers import Received, Reply, api_server, openai_reply
from tools.llm_eval.__main__ import main


def _triage_answer(wrong: set[str]) -> Any:
    """Answers each ``mail.triage`` case right, except those whose subject is in ``wrong``."""
    expected = {
        c.input["mail"]["subject"]: c.expect for c in packaged_eval_set("mail.triage") or []
    }

    def answer(request: Received) -> Reply:
        data: dict[str, Any] = json.loads(request.json["messages"][1]["content"])
        subject = data["mail"]["subject"]
        expect = expected[subject]
        category = expect.get("category", "fyi")
        record = expect.get("record", False)
        if subject in wrong:
            if "category" in expect:
                category = "noise" if category == "fyi" else "fyi"
            else:
                record = not record
        reply = {"category": category, "reason": "x", "confidence": 0.9, "record": record}
        return openai_reply(json.dumps(reply))

    return answer


def _run(server_url: str, workload: str = "mail.triage") -> int:
    return main(
        ["--workload", workload, "--base-url", f"{server_url}/v1", "--model", "small-local"]
    )


@pytest.mark.spec("MSC-005.a")
def test_harness_against_a_test_server(capsys: pytest.CaptureFixture[str]) -> None:
    cases = packaged_eval_set("mail.triage") or []
    with api_server() as server:
        answer = _triage_answer({cases[0].input["mail"]["subject"]})
        server.reply = lambda request: server.received.append(request) or answer(request)  # type: ignore[method-assign]
        code = _run(server.url)
    out = capsys.readouterr().out
    assert code == 0, out
    assert f"cases           {len(cases)}" in out
    assert f"accuracy        {(len(cases) - 1) / len(cases):.2f}" in out
    assert "schema-valid    1.00" in out
    assert "median latency" in out
    assert len(server.received) == len(cases)


@pytest.mark.spec("LNG-011.b")
def test_accuracy_per_language(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    every = packaged_eval_set("mail.triage") or []
    dutch = [c for c in every if c.language == "nl"][:3]
    english = [c for c in every if c.language == "en"]
    monkeypatch.setattr(harness, "packaged_eval_set", lambda _w: [*english, *dutch])
    with api_server() as server:
        server.reply = _triage_answer({c.input["mail"]["subject"] for c in dutch[1:]})  # type: ignore[method-assign]
        code = _run(server.url)
    out = capsys.readouterr().out
    assert code == 0, out
    assert "accuracy        " in out
    assert "English 1.00" in out
    assert "Nederlands 0.33" in out


@pytest.mark.spec("MSC-008.a")
def test_a_case_with_known_values_runs_with_and_without_them(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    case = EvalCase(
        {
            "context": "",
            "messages": [{"role": "user", "text": "What do you know about my car?"}],
            "tools": [],
            "tool_results": [],
        },
        {"tool_calls": [{"tool": "subject.find"}]},
        (KnownValue("CAR", "my car"),),
    )
    monkeypatch.setattr(harness, "packaged_eval_set", lambda _w: [case])
    # Known values are hidden only from a model not on this computer: treat the server as one.
    checked = harness.check_service
    monkeypatch.setattr(
        harness, "check_service", lambda *a: dataclasses.replace(checked(*a), local=False)
    )
    monkeypatch.setattr(harness, "SpacyNameFinder", lambda: FakeNameFinder({}))
    inputs: list[str] = []

    def answer(request: Received) -> Reply:
        content = request.json["messages"][1]["content"]
        inputs.append(content)
        calls = (
            [{"tool": "subject.find", "input": {"text": "my car"}}] if "my car" in content else []
        )
        reply = {"reply": "" if calls else "Which car?", "tool_calls": calls, "confidence": 0.9}
        return openai_reply(json.dumps(reply))

    with api_server() as server:
        server.reply = answer  # type: ignore[method-assign]
        code = _run(server.url, "chat.respond")
    out = capsys.readouterr().out
    assert code == 0, out
    assert len(inputs) == 2
    assert any("my car" in i for i in inputs)
    assert any("[CAR_1]" in i and "my car" not in i for i in inputs)
    assert "accuracy        0.00" in out


@pytest.mark.spec("MSC-005.a")
def test_harness_needs_an_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[object] = []
    monkeypatch.setattr(socket.socket, "connect", lambda *a: opened.append(a))  # pyright: ignore[reportUnknownLambdaType]
    with pytest.raises(SystemExit) as exit_:
        main(["--workload", "mail.triage"])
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
