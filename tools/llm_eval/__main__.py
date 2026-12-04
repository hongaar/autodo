"""``uv run python -m tools.llm_eval --workload W --base-url U --model M [--kind K]``.

Runs the eval set shipped with the app against the endpoint given on the command line, outside
the app, in a throwaway encrypted database. Only synthetic eval cases are sent. Not part of the
gate or CI (MSC-005, design D10). Used by the local-model spike (issue #26).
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
from autodo.core.llm.builtin import default_registry
from autodo.core.llm.connections import ConnectionRejected, check_connection, is_local_host
from autodo.core.llm.evals import packaged_eval_set, run_case, score
from autodo.core.llm.router import Gateway
from autodo.core.llm.workloads import ratio_text
from autodo.ports.store import Attribution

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
    args = parser.parse_args(argv)

    registry = default_registry()
    workload = registry.get(args.workload)
    cases = packaged_eval_set(args.workload)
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


if __name__ == "__main__":
    sys.exit(main())
