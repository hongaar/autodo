"""Keep the Backlog ranking issue to open Backlog issues (ADR 0016, "The Backlog ranking").

The ranking issue's body holds an ordered list of issue references between two markers, in the
same format as the Todo queue. The coordinator ranks it and adds new Backlog issues; this module
only drops the issues that left Backlog (moved to Todo or further, or closed). It is pure:
`__main__` does the GitHub calls.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

START = "<!-- ranking:start -->"
END = "<!-- ranking:end -->"
REF_RE = re.compile(r"#(\d+)\b")


def parse_body(body: str) -> list[int]:
    """Return the ranked issue numbers in order (empty if the markers are missing)."""
    ranking: list[int] = []
    if START in body and END in body:
        section = body.split(START, 1)[1].split(END, 1)[0]
        for line in section.splitlines():
            match = REF_RE.search(line)
            if match and int(match.group(1)) not in ranking:
                ranking.append(int(match.group(1)))
    return ranking


def render_body(body: str, ranking: Sequence[int]) -> str:
    """Rewrite the list between the markers, keeping the rest of the body."""
    listing = "\n".join(f"{i}. #{n}" for i, n in enumerate(ranking, 1))
    if START in body and END in body:
        head, rest = body.split(START, 1)
        tail = rest.split(END, 1)[1]
        return f"{head}{START}\n{listing}\n{END}{tail}"
    return f"{body.rstrip()}\n\n{START}\n{listing}\n{END}\n"


def prune(ranking: Sequence[int], backlog: Iterable[int]) -> list[int]:
    """Keep the ranked issues that are open with status Backlog, in their order."""
    keep = set(backlog)
    return [n for n in ranking if n in keep]
