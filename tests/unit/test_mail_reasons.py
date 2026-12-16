"""The reasons autodo gives on mail actions are plain words in the person's language."""

from __future__ import annotations

import pytest

from autodo.core.mail import triage as tr


def test_both_languages_have_every_reason() -> None:
    assert set(tr.REASONS["en"]) == set(tr.REASONS["nl"])


@pytest.mark.parametrize("language", ["en", "nl"])
def test_no_reason_names_a_tool_or_category(language: str) -> None:
    for text in tr.REASONS[language].values():
        for word in ("triaged", "fyi", "todos are done", "mail.move", "mail.create"):
            assert word not in text


def test_dutch_words_and_an_empty_subject() -> None:
    assert tr.reason("done", "nl") == "Alles wat deze mail vroeg, is gedaan."
    assert tr.reason("answered", "nl", subject="") == "Er kwam antwoord op “de mail”."
    assert tr.reason("no_answer", "en", subject="Quote", days=7) == (
        "No answer to “Quote” in 7 days."
    )
    assert tr.reason("done", "de") == tr.reason("done", "en")


def test_every_category_has_a_set_reason() -> None:
    for category in tr.CATEGORIES:
        assert tr.reason(f"set.{category}", "nl")
