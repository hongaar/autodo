"""The model First run picks as a good start: cheap and able to do every AI task (CFG-025.d).

Each service kind names one family of small models. The newest of that family in the service's own
list is the suggestion, so a new release is suggested as soon as the service lists it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

FAMILIES = {
    "anthropic": re.compile(r"^claude-haiku-(\d+(?:-\d+)?)$"),
    "openai_compatible": re.compile(r"^gpt-(\d+(?:\.\d+)?)-luna$"),
}
"""A family's model ids, without dated snapshots; the group is the version."""


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.split(r"[-.]", text))


def suggested_model(kind: str, model_ids: Iterable[str]) -> str | None:
    """The newest model of ``kind``'s small family in ``model_ids``, or ``None``."""
    family = FAMILIES.get(kind)
    if family is None:
        return None
    found = [(m.group(1), i) for i in model_ids if (m := family.match(i))]
    if not found:
        return None
    return max(found, key=lambda pair: _version(pair[0]))[1]
