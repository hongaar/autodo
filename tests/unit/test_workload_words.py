"""Every task the AI service is asked to do has words in both languages (CFG-012.c)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from autodo.archive import WORKLOADS as ARCHIVE_WORKLOADS
from autodo.core.llm.gateway import PROBE_WORKLOAD
from autodo.core.todos.how import TODO_HOW
from autodo.mail import WORKLOADS as MAIL_WORKLOADS
from autodo.scopes import WORKLOADS as SCOPE_WORKLOADS
from autodo.search import INDEX_EMBED

TEXTS = Path(__file__).parents[2] / "frontend/src/screens/office/texts"
CODES = {
    PROBE_WORKLOAD,
    *(
        w.name
        for w in (*SCOPE_WORKLOADS, *MAIL_WORKLOADS, *ARCHIVE_WORKLOADS, INDEX_EMBED, TODO_HOW)
    ),
}


@pytest.mark.spec("CFG-012.c")
@pytest.mark.parametrize("language", ["en", "nl"])
def test_every_workload_has_words(language: str) -> None:
    texts = json.loads((TEXTS / f"{language}.json").read_text())
    named = {key.removeprefix("workload.") for key in texts if key.startswith("workload.")}
    assert sorted(CODES - named) == []
    assert sorted(named - CODES - {"other"}) == []
