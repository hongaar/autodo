"""Print the voice problems of the frontend's text catalogues: ``python -m tools.voice``."""

from __future__ import annotations

import sys

from tools.voice import check


def main() -> int:
    problems = check()
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
