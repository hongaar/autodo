"""The ``autodo`` command-line entry point: ``run`` and ``healthcheck`` (spec CTR-002, CTR-007).

Everything else is done in the web UI (constitution P14).
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from collections.abc import Sequence

from autodo import running_version
from autodo.adapters.container.layout import ContainerLayout
from autodo.config import DataDirInsideRepoError, checked_data_dir
from autodo.core.redaction import SecretRedactingFilter

EXIT_OK = 0
EXIT_USAGE = 2
PRIVATE_UMASK = 0o077
"""Everything autodo creates is private to the owner."""


def install_log_masking() -> None:
    """Show ``[secret]`` for vault material in everything autodo logs (VLT-004.b)."""
    targets: list[logging.Filterer] = [logging.getLogger("autodo"), *logging.getLogger().handlers]
    for target in targets:
        if not any(isinstance(f, SecretRedactingFilter) for f in target.filters):
            target.addFilter(SecretRedactingFilter())


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="autodo", description=__doc__)
    parser.add_argument("--version", action="store_true", help="print the version and exit")
    commands = parser.add_subparsers(dest="command")
    run = commands.add_parser("run", help="run the instance: HTTPS dashboard and jobs")
    run.add_argument("--port", type=int, default=8443, help=argparse.SUPPRESS)
    healthcheck = commands.add_parser("healthcheck", help="exit 0 when the instance is healthy")
    healthcheck.add_argument("--port", type=int, default=8443, help=argparse.SUPPRESS)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI. The data-dir guard runs before any command (GRD-005)."""
    os.umask(PRIVATE_UMASK)
    args = _parser().parse_args(argv)
    try:
        data_dir = checked_data_dir()
    except DataDirInsideRepoError as exc:
        print(f"autodo: error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if args.version:
        print(f"autodo {running_version()}")
        return EXIT_OK
    if args.command is None:
        print(f"autodo {running_version()} (data dir: {data_dir})")
        return EXIT_OK

    from autodo import runtime

    install_log_masking()
    layout = ContainerLayout.from_env()
    if args.command == "run":
        return runtime.run(layout, args.port)
    return runtime.healthcheck(layout, args.port)
