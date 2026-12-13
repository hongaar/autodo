"""Every finding and fix of a health check has its own words in both languages (LNG-002.e)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from autodo.core.health import ENGLISH, FIXES

TEXTS = Path(__file__).parents[2] / "frontend/src/screens/office/texts"


@pytest.mark.spec("LNG-002.e")
@pytest.mark.parametrize("language", ["en", "nl"])
def test_every_finding_and_fix_has_words(language: str) -> None:
    texts = json.loads((TEXTS / f"{language}.json").read_text())
    said = [
        code
        for code in ENGLISH
        if f"health.said.{code}" not in texts and f"health.said.{code}.other" not in texts
    ]
    fixes = [code for code in FIXES if f"health.fix.{code}" not in texts]
    assert (said, fixes) == ([], [])
