"""``uv run python -m tools.llm_eval --workload W --base-url U --model M [--kind K] [--tuning]``.

Runs the eval set shipped with the app against the endpoint given on the command line, outside
the app, in a throwaway encrypted database. Only synthetic eval cases are sent. Not part of the
gate or CI (MSC-005, design D10). Used by the local-model spike (issue #8).

With ``--tuning`` it runs the workload's tuning eval set twice, without and with the examples the
app would send from the earlier cases, and prints both accuracies (MSC-009).
"""

from __future__ import annotations

import argparse
import os
import secrets
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from autodo.adapters.llm.factory import SdkFactory
from autodo.adapters.sqlite.store import SqliteStore
from autodo.archive import WORKLOADS as ARCHIVE_WORKLOADS
from autodo.core.llm.builtin import default_registry
from autodo.core.llm.connections import ConnectionRejected, check_connection, is_local_host
from autodo.core.llm.evals import (
    CaseScore,
    EvalCase,
    TuningCase,
    packaged_eval_set,
    run_case,
    score,
    tuning_eval_set,
)
from autodo.core.llm.router import Gateway
from autodo.core.llm.workloads import PER_MILLE, Workload, ratio_text
from autodo.core.tuning import examples_before
from autodo.mail import WORKLOADS as MAIL_WORKLOADS
from autodo.ports.store import Attribution
from autodo.scopes import WORKLOADS as SCOPE_WORKLOADS

INSTANCE = "llm-eval-harness"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.llm_eval", description=__doc__)
    parser.add_argument("--workload", required=True)
    parser.add_argument(
        "--base-url", required=True, help="the endpoint, e.g. http://127.0.0.1:11434/v1"
    )
    parser.add_argument("--model", required=True)
    parser.add_argument(
        "--kind", default="openai_compatible", choices=["openai_compatible", "anthropic"]
    )
    parser.add_argument(
        "--api-key-env", default="", help="name of an environment variable holding the key"
    )
    parser.add_argument(
        "--tuning",
        action="store_true",
        help="run the tuning eval set without and with examples (MSC-009)",
    )
    args = parser.parse_args(argv)

    registry = default_registry()
    for workload in (*SCOPE_WORKLOADS, *MAIL_WORKLOADS, *ARCHIVE_WORKLOADS):
        registry.register(workload)
    workload = registry.get(args.workload)
    tuning_cases = tuning_eval_set(args.workload) if args.tuning else None
    cases = (
        [EvalCase(c.input, c.expect) for c in tuning_cases]
        if tuning_cases
        else (None if args.tuning else packaged_eval_set(args.workload))
    )
    if args.tuning and (workload is None or workload.tuning is None or not tuning_cases):
        print(f"no tuning eval set for workload {args.workload!r}", file=sys.stderr)
        return 2
    if workload is None or not cases:
        print(f"no eval set for workload {args.workload!r}", file=sys.stderr)
        return 2
    base_url: str = args.base_url
    host = urlsplit(base_url.strip()).hostname or ""
    model_class = "local" if is_local_host(host) else "cloud_small"
    try:
        fields = check_connection(
            "harness", args.kind, args.base_url, args.model, model_class, "", ""
        )
    except ConnectionRejected as exc:
        print(f"invalid endpoint: {exc}", file=sys.stderr)
        return 2
    if fields.model_class not in workload.default_policy.classes:
        print(f"{workload.name} may not run on a {model_class} model", file=sys.stderr)
        return 2
    key = os.environ.get(args.api_key_env) if args.api_key_env else None

    with tempfile.TemporaryDirectory(prefix="llm-eval-") as folder:
        store = SqliteStore.open(Path(folder) / "eval.db", secrets.token_bytes(32))
        try:
            by = Attribution("job:llm-eval-harness", INSTANCE, datetime.now(UTC))
            with store.session() as session:
                tied = INSTANCE if model_class == "local" else None
                connection_id = session.add_connection(fields, key, tied, by)
            # The harness forces this one connection, whatever the workload's policy says.
            gateway = Gateway(
                registry, store, SdkFactory(), lambda: INSTANCE, lambda: datetime.now(UTC)
            )
            if tuning_cases:
                return _tuning(gateway, workload, tuning_cases, connection_id, args.model)
            scores = [
                run_case(gateway, workload, c, connection_id, "job:llm-eval-harness") for c in cases
            ]
        finally:
            store.close()
    result = score(connection_id, workload.name, scores, datetime.now(UTC))
    print(f"workload        {workload.name}")
    print(f"model           {args.model} at {fields.host} ({model_class})")
    print(f"cases           {result.cases}")
    print(f"accuracy        {ratio_text(result.accuracy_pm)}")
    print(f"schema-valid    {ratio_text(result.schema_valid_pm)}")
    print(f"median latency  {result.median_latency_ms} ms")
    return 0


def _tuning(
    gateway: Gateway, workload: Workload, cases: list[TuningCase], connection_id: int, model: str
) -> int:
    """Each case without examples, then with those TUN-005 would choose from the earlier ones."""
    tunable = workload.tuning
    assert tunable is not None  # noqa: S101 - checked by the caller
    field = tunable.field
    sequence = [(c.input, str(c.expect[field])) for c in cases]
    now = datetime.now(UTC)
    actor = "job:llm-eval-harness"
    without = [
        run_case(gateway, workload, EvalCase(c.input, c.expect), connection_id, actor)
        for c in cases
    ]
    with_examples: list[CaseScore] = []
    for index, c in enumerate(cases):
        examples = examples_before(tunable, sequence, index, now)
        data = {**c.input, "examples": examples} if examples else c.input
        with_examples.append(
            run_case(gateway, workload, EvalCase(data, c.expect), connection_id, actor)
        )
    differ = [i for i, c in enumerate(cases) if str(c.expect[field]) != c.generic]

    def ratio(scores: list[CaseScore], only: list[int] | None = None) -> str:
        chosen = [scores[i] for i in (only if only is not None else range(len(scores)))]
        if not chosen:
            return "-"
        return ratio_text(round(PER_MILLE * sum(s.correct for s in chosen) / len(chosen)))

    print(f"workload        {workload.name} (tuning eval set)")
    print(f"model           {model}")
    print(f"cases           {len(cases)} ({len(differ)} where the household differs)")
    print(f"without examples  accuracy {ratio(without)}, where it differs {ratio(without, differ)}")
    print(
        f"with examples     accuracy {ratio(with_examples)}, "
        f"where it differs {ratio(with_examples, differ)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
