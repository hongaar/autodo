"""Read pytest JUnit XML results (spec SPT-005).

The input is a file produced by this project's own pytest run, not external data.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from enum import StrEnum
from pathlib import Path

_PARAMS = re.compile(r"\[.*\]$")


class Outcome(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


def load_results(path: Path) -> dict[tuple[str, str], Outcome]:
    """Return outcomes keyed by (classname, name without parameters), aggregated over params."""
    tree = ET.parse(path)  # noqa: S314 - trusted, locally produced file
    outcomes: dict[tuple[str, str], list[Outcome]] = {}
    for case in tree.iter("testcase"):
        classname = case.get("classname", "")
        name = _PARAMS.sub("", case.get("name", ""))
        if case.find("failure") is not None or case.find("error") is not None:
            outcome = Outcome.FAILED
        elif case.find("skipped") is not None:
            outcome = Outcome.SKIPPED
        else:
            outcome = Outcome.PASSED
        outcomes.setdefault((classname, name), []).append(outcome)

    aggregated: dict[tuple[str, str], Outcome] = {}
    for key, values in outcomes.items():
        if Outcome.FAILED in values:
            aggregated[key] = Outcome.FAILED
        elif Outcome.PASSED in values:
            aggregated[key] = Outcome.PASSED
        else:
            aggregated[key] = Outcome.SKIPPED
    return aggregated
