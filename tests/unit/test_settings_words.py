"""Every setting has its words in both languages: group, name, help and options (LNG-002.a)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from autodo.core.settings import GROUPS, Kind
from autodo.settings import registered

TEXTS = Path(__file__).parents[2] / "frontend/src/screens/settings/texts"


def _needed() -> list[str]:
    keys: list[str] = []
    for entry in registered():
        d = entry.definition
        keys += [f"settings.group.{d.group}", f"setting.{d.key}.name", f"setting.{d.key}.help"]
        if d.kind is Kind.CHOICE and entry.options is None:
            keys += [f"settings.option.{d.key}.{option}" for option in d.options]
    return list(dict.fromkeys(keys))


@pytest.mark.spec("LNG-002.a")
@pytest.mark.parametrize("language", ["en", "nl"])
def test_every_setting_has_words(language: str) -> None:
    texts = json.loads((TEXTS / f"{language}.json").read_text(encoding="utf-8"))
    assert [key for key in _needed() if key not in texts] == []


@pytest.mark.spec("LNG-002.a")
def test_every_group_has_a_place() -> None:
    assert sorted({e.definition.group for e in registered()} - set(GROUPS)) == []
