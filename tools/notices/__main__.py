"""`uv run python -m tools.notices [--check]`: write or check THIRD_PARTY_NOTICES (spec GRD-011)."""

from __future__ import annotations

import sys

from tools.notices import NOTICES, ROOT, check, generate


def main(argv: list[str]) -> int:
    if "--check" in argv:
        problems = check(ROOT)
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1 if problems else 0
    (ROOT / NOTICES).write_text(generate(ROOT), encoding="utf-8")
    print(f"wrote {NOTICES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
