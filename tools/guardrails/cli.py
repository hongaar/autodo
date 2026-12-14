"""``python -m tools.guardrails check [files...]`` and ``python -m tools.guardrails selfcheck``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from tools.guardrails.lint import check_paths
from tools.guardrails.selfcheck import selfcheck


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="guardrails", description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser(
        "check",
        help="lint files for data leaks and unknown requirement IDs (default: all tracked files)",
    )
    check.add_argument("files", nargs="*")
    sub.add_parser("selfcheck", help="verify deny rules, pre-commit hooks and CI workflow")
    args = parser.parse_args(argv)
    root: Path = args.root.resolve()

    if args.command == "check":
        violations = check_paths(root, list(args.files))
        for violation in violations:
            print(violation, file=sys.stderr)
        if violations:
            print(f"guardrails: {len(violations)} violation(s)", file=sys.stderr)
            return 1
        return 0

    problems = selfcheck(root)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        print(f"guardrails selfcheck: {len(problems)} problem(s)", file=sys.stderr)
        return 1
    print("guardrails selfcheck: OK")
    return 0
