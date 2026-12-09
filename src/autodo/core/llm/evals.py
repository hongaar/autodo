"""Synthetic eval sets and eval runs (MSC-002, MSC-005, MSC-008, design D10)."""

from __future__ import annotations

import json
import statistics
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from importlib import resources
from typing import Any

from autodo.core.llm.redaction import KnownValue
from autodo.core.llm.router import Answered, Gateway, GatewayError
from autodo.core.llm.workloads import ALLOWED_CLASSES, PER_MILLE, Workload
from autodo.ports.llm import Connection, EvalResult

EVAL_PACKAGE = "autodo.llm_evals"


@dataclass(frozen=True, slots=True)
class EvalCase:
    input: dict[str, Any]
    expect: dict[str, Any]
    known: tuple[KnownValue, ...] = ()
    """Known values the case runs with and without (MSC-008)."""
    language: str = "en"
    """The language of the case's input; it runs with that language's sentence (LNG-004)."""


EvalSets = Callable[[str], list[EvalCase] | None]


@dataclass(frozen=True, slots=True)
class TuningCase:
    """A case of a tuning eval set: what the generic instructions answer, and the household's
    own label (MSC-009)."""

    input: dict[str, Any]
    expect: dict[str, Any]
    generic: str


def tuning_eval_set(workload: str) -> list[TuningCase] | None:
    """The ordered tuning eval set shipped for ``workload``, if any (MSC-009)."""
    path = resources.files(EVAL_PACKAGE) / "tuning" / f"{workload}.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return [
        TuningCase(dict(c["input"]), dict(c["expect"]), str(c["generic"])) for c in data["cases"]
    ]


def packaged_eval_set(workload: str) -> list[EvalCase] | None:
    """The eval set shipped in the image for ``workload``, if any."""
    path = resources.files(EVAL_PACKAGE) / f"{workload}.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return [
        EvalCase(
            dict(c["input"]),
            dict(c["expect"]),
            tuple(KnownValue(str(k["label"]), str(k["text"])) for k in c.get("known", [])),
            str(c.get("language", "en")),
        )
        for c in data["cases"]
    ]


def _canonical(value: Any) -> Any:
    """Lists compare as multisets, so the order of found items does not matter."""
    if isinstance(value, list):
        items = [_canonical(v) for v in value]  # pyright: ignore[reportUnknownVariableType]
        return sorted(items, key=lambda v: json.dumps(v, sort_keys=True))
    if isinstance(value, dict):
        return {k: _canonical(v) for k, v in value.items()}  # pyright: ignore[reportUnknownVariableType]
    return value


PROJECTED = ("tool_calls", "todos")
"""Lists of objects compared on the fields the expected objects name; others match exactly."""


def _project(expected: Any, found: Any) -> Any:
    """A list of objects keeps only the fields the expected objects name: ``{"tool": x}`` ignores
    a tool call's input, ``{"due": d}`` a todo's title."""
    if not isinstance(expected, list) or not isinstance(found, list):
        return found
    named: set[str] = set()
    for e in expected:  # pyright: ignore[reportUnknownVariableType]
        if isinstance(e, dict):
            named.update(str(k) for k in e)  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
    return [
        {k: v for k, v in c.items() if k in named} if isinstance(c, dict) else c  # pyright: ignore[reportUnknownVariableType]
        for c in found  # pyright: ignore[reportUnknownVariableType]
    ]


def matches(expect: dict[str, Any], output: dict[str, Any]) -> bool:
    def found(key: str, wanted: Any) -> Any:
        got = output.get(key)
        return _project(wanted, got) if key in PROJECTED else got

    return all(_canonical(found(k, v)) == _canonical(v) for k, v in expect.items())


@dataclass(frozen=True, slots=True)
class CaseScore:
    valid: bool
    correct: bool
    latency_ms: int
    language: str = "en"


def _run_once(
    gateway: Gateway,
    workload: Workload,
    case: EvalCase,
    connection_id: int,
    actor: str,
    known: tuple[KnownValue, ...],
) -> CaseScore:
    try:
        outcome = gateway.call(
            workload.name,
            case.input,
            actor,
            only=connection_id,
            judge=False,
            known=known,
            language=case.language,
        )
    except GatewayError:
        return CaseScore(False, False, 0)
    if not isinstance(outcome, Answered):
        return CaseScore(False, False, 0)
    return CaseScore(True, matches(case.expect, outcome.output), outcome.latency_ms)


def run_case(
    gateway: Gateway, workload: Workload, case: EvalCase, connection_id: int, actor: str
) -> CaseScore:
    """One case; with known values it runs hidden and not, and both must match (MSC-008)."""
    first = _run_once(gateway, workload, case, connection_id, actor, case.known)
    if not case.known:
        return replace(first, language=case.language)
    second = _run_once(gateway, workload, case, connection_id, actor, ())
    return CaseScore(
        first.valid and second.valid,
        first.correct and second.correct,
        max(first.latency_ms, second.latency_ms),
        case.language,
    )


def _accuracy(scores: list[CaseScore]) -> int:
    return round(PER_MILLE * sum(s.correct for s in scores) / len(scores)) if scores else 0


def by_language(scores: list[CaseScore]) -> tuple[tuple[str, int], ...]:
    """Accuracy per language when the cases are in more than one (LNG-004.b)."""
    languages = sorted({s.language for s in scores})
    if len(languages) < 2:
        return ()
    return tuple((lang, _accuracy([s for s in scores if s.language == lang])) for lang in languages)


def score(connection_id: int, workload: str, scores: list[CaseScore], at: datetime) -> EvalResult:
    cases = len(scores)
    latencies = [s.latency_ms for s in scores if s.valid]
    return EvalResult(
        connection_id=connection_id,
        workload=workload,
        cases=cases,
        accuracy_pm=round(PER_MILLE * sum(s.correct for s in scores) / cases) if cases else 0,
        schema_valid_pm=round(PER_MILLE * sum(s.valid for s in scores) / cases) if cases else 0,
        median_latency_ms=round(statistics.median(latencies)) if latencies else 0,
        at=at,
        accuracy_by_language=by_language(scores),
    )


def evaluable(gateway: Gateway, connection: Connection, sets: EvalSets) -> list[Workload]:
    """Workloads with an eval set whose mode allows the connection's class (MSC-002.b)."""
    found: list[Workload] = []
    for workload in gateway.registry.all():
        if connection.model_class not in ALLOWED_CLASSES[gateway.policy(workload).mode]:
            continue
        if sets(workload.name):
            found.append(workload)
    return found


def run_evals(
    gateway: Gateway, connection: Connection, sets: EvalSets, actor: str
) -> list[EvalResult]:
    results: list[EvalResult] = []
    for workload in evaluable(gateway, connection, sets):
        cases = sets(workload.name) or []
        scores = [run_case(gateway, workload, c, connection.id, actor) for c in cases]
        results.append(score(connection.id, workload.name, scores, gateway.clock()))
    return results
