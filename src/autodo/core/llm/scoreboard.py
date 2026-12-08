"""The scoreboard per workload and model (MSC-004)."""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from datetime import datetime

from autodo.core.llm.router import ESCALATED
from autodo.core.llm.workloads import PER_MILLE
from autodo.ports.llm import Attempt, Connection, EvalResult, Judgement


@dataclass(frozen=True, slots=True)
class ScoreRow:
    workload: str
    connection_id: int
    connection: str
    removed: bool
    calls: int
    schema_valid_pm: int | None
    median_latency_ms: int | None
    escalation_pm: int | None
    judge_mean_pm: int | None
    judgements: int
    cost_month_micro: int
    eval_accuracy_pm: int | None
    eval_at: datetime | None
    eval_by_language: tuple[tuple[str, int], ...] = ()
    """Eval accuracy per language when the set has cases in both (LNG-004.b)."""
    agreements: int = 0
    outcomes: int = 0
    """User feedback on accepted answers: ``agree`` outcomes of all outcomes (MSC-006)."""
    personal_accuracy_pm: int | None = None
    personal_cases: int = 0
    personal_at: datetime | None = None

    @property
    def agreement_pm(self) -> int | None:
        return _rate(self.agreements, self.outcomes)


def _rate(part: int, whole: int) -> int | None:
    return round(PER_MILLE * part / whole) if whole else None


def score_rows(
    attempts: list[Attempt],
    evals: dict[tuple[int, str], EvalResult],
    judgements: list[Judgement],
    connections: list[Connection],
    month_start: datetime,
    votes: dict[tuple[str, int], tuple[int, int]] | None = None,
    personal: dict[tuple[int, str], tuple[int, int, datetime]] | None = None,
) -> list[ScoreRow]:
    """``attempts`` and ``judgements`` cover the last 30 days; costs only count this month.

    ``votes`` maps (workload, connection) to (agreements, outcomes) (MSC-006); ``personal`` maps
    (connection, workload) to (accuracy, cases, time) (MSC-007).
    """
    names = {c.id: c for c in connections}
    keys: set[tuple[str, int]] = {(a.workload, a.connection_id) for a in attempts}
    keys |= {(workload, cid) for cid, workload in evals}
    keys |= {(j.workload, j.connection_id) for j in judgements if j.rating_pm is not None}
    votes = votes or {}
    personal = personal or {}
    keys |= set(votes)
    keys |= {(workload, cid) for cid, workload in personal}
    rows: list[ScoreRow] = []
    for workload, cid in sorted(
        keys, key=lambda k: (k[0], names[k[1]].name if k[1] in names else "")
    ):
        mine = [a for a in attempts if a.workload == workload and a.connection_id == cid]
        answered = [a for a in mine if a.outcome != "unreachable"]
        ratings = [
            j.rating_pm
            for j in judgements
            if j.workload == workload and j.connection_id == cid and j.rating_pm is not None
        ]
        result = evals.get((cid, workload))
        agreed, voted = votes.get((workload, cid), (0, 0))
        own = personal.get((cid, workload))
        connection = names.get(cid)
        latencies = [a.latency_ms for a in answered]
        rows.append(
            ScoreRow(
                workload=workload,
                connection_id=cid,
                connection=connection.name
                if connection
                else (mine[0].connection_name if mine else str(cid)),
                removed=connection is None or connection.removed_at is not None,
                calls=len(mine),
                schema_valid_pm=_rate(sum(a.schema_valid for a in answered), len(answered)),
                median_latency_ms=round(statistics.median(latencies)) if latencies else None,
                escalation_pm=_rate(
                    sum(a.escalated or a.outcome == ESCALATED for a in answered), len(answered)
                ),
                judge_mean_pm=round(statistics.mean(ratings)) if ratings else None,
                judgements=len(ratings),
                cost_month_micro=sum(a.cost_micro for a in mine if a.at >= month_start),
                eval_accuracy_pm=None if result is None else result.accuracy_pm,
                eval_by_language=() if result is None else result.accuracy_by_language,
                eval_at=None if result is None else result.at,
                agreements=agreed,
                outcomes=voted,
                personal_accuracy_pm=None if own is None else own[0],
                personal_cases=0 if own is None else own[1],
                personal_at=None if own is None else own[2],
            )
        )
    return rows
