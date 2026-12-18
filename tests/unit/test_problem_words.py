"""Every job and health check has its own problem words in both languages (BRF-016)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from autodo.ports.jobs import JOBS

TEXTS = Path(__file__).parents[2] / "frontend/src/screens/today/texts"
CHECKS = ("storage", "cloud-storage", "mail", "disk-space", "calendar-feed", "tailnet")
"""The checks that can be a card on Today; `jobs` never is (HLT-013)."""


@pytest.mark.spec("BRF-016.a")
@pytest.mark.parametrize("language", ["en", "nl"])
def test_every_job_and_check_has_its_own_words(language: str) -> None:
    texts = json.loads((TEXTS / f"{language}.json").read_text())
    wanted = [f"today.problem.job.{j}" for j in JOBS] + [f"today.problem.check.{c}" for c in CHECKS]
    kinds = ("mailbox", "model", "newest", "job", "check")
    wanted += [f"today.problem.{k}" for k in kinds] + [f"today.problem.next.{k}" for k in kinds]
    assert [key for key in wanted if key not in texts] == []
