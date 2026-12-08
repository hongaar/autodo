"""List the problems of LNG-002.a: ``python -m tools.ui_texts [file …]`` (all files by default)."""

from __future__ import annotations

import sys
from pathlib import Path

from tools.ui_texts import (
    WEB,
    Problem,
    all_problems,
    code_paths,
    python_problems,
    table_problems,
    template_problems,
    used_keys,
)


def main(argv: list[str]) -> int:
    if argv:
        from autodo.adapters.web.texts import TEXTS

        problems: list[Problem] = []
        for name in argv:
            path = Path(name).resolve()
            if path.suffix == ".html":
                problems += template_problems(path)
            elif path.suffix == ".py" and path.parent == WEB:
                problems += python_problems(path)
        wanted = {str(Path(n).resolve()) for n in argv}
        used = used_keys(code_paths())
        problems += [
            p
            for p in table_problems(TEXTS, used)
            if "is not in texts.py" in p.what and str(Path(p.file).resolve()) in wanted
        ]
    else:
        problems = all_problems()
    for problem in sorted(problems):
        print(problem)
    print(f"{len(problems)} problem(s)", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
