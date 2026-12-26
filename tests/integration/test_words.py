"""Every change and every proposal has its words in each language the app speaks.

USR-015.b, ACT-021.c, BRF-018.a: the server sends a code and facts, the app writes the sentence
(ADR 0018).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.logbook import BACKUP_FAILED, BACKUP_MADE, PER_DAY
from autodo.core.reasons import REASONS
from autodo.instance import Instance
from autodo.ports.store import CHANGE_CODES
from tests.fixtures.instance import claim

ROOT = Path(__file__).resolve().parents[2]
LANGUAGES = ("en", "nl")


def words(where: str, language: str) -> dict[str, str]:
    return json.loads((ROOT / where / f"{language}.json").read_text(encoding="utf-8"))


def holes(sentence: str) -> set[str]:
    return set(re.findall(r"\{(\w+)\}", sentence))


@pytest.fixture
def instance(tmp_path: Path) -> Iterator[Instance]:
    claimed = claim(tmp_path / "state")
    yield claimed.instance
    claimed.instance.close()


@pytest.mark.spec("USR-015.b")
def test_every_change_has_words() -> None:
    en, nl = (words("frontend/src/screens/office/texts", lang) for lang in LANGUAGES)
    for code in sorted(CHANGE_CODES | {BACKUP_MADE, BACKUP_FAILED}):
        key = f"change.{code}"
        # What is one line a day is said for one and for several (USR-016).
        for form in (f"{key}.one", f"{key}.other") if code in PER_DAY else (key,):
            assert form in en and form in nl, form
            assert holes(en[form]) == holes(nl[form]), form


@pytest.mark.spec("ACT-021.c")
def test_every_acting_tool_has_a_line_on_the_receipt(instance: Instance) -> None:
    en, nl = (words("frontend/src/screens/receipt/texts", lang) for lang in LANGUAGES)
    for tool in instance.assistant.tools.acting():
        for form in ("one", "other"):
            key = f"receipt.line.{tool.name_code}.{form}"
            assert key in en and key in nl, key
            assert holes(en[key]) == holes(nl[key]), key


@pytest.mark.spec("BRF-018.a")
def test_every_kind_of_action_has_a_proposal(instance: Instance) -> None:
    en, nl = (words("frontend/src/texts", lang) for lang in LANGUAGES)
    for tool in instance.assistant.tools.acting():
        code = tool.name_code
        assert f"kind.{code}" in en and f"kind.{code}" in nl, code
        for said in (en, nl):
            assert any(
                k == f"proposal.{code}" or k.startswith(f"proposal.{code}.") for k in said
            ), code
    for key in [k for k in en if k.startswith("proposal.")]:
        assert key in nl and holes(en[key]) == holes(nl[key]), key


@pytest.mark.spec("LNG-016.a")
def test_every_deadline_has_a_label_in_each_language(instance: Instance) -> None:
    deadlines = [k for k in instance.assistant.keys.all() if k.lead_days is not None]
    assert len(deadlines) >= 8
    for key in deadlines:
        assert key.label and key.dutch and key.dutch != key.label, key.name


@pytest.mark.spec("LNG-016.a")
def test_every_text_by_rule_is_in_each_language() -> None:
    en, nl = (REASONS[lang] for lang in LANGUAGES)
    assert set(en) == set(nl)
    for key in en:
        assert holes(en[key]) == holes(nl[key]), key
