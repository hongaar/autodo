"""The spaCy name finder on its own (RED-009.c, RED-009.d, LNG-011.a)."""

from __future__ import annotations

import socket
from collections import Counter
from collections.abc import Iterator
from typing import Any

import pytest

from autodo.adapters.names.spacy_finder import SpacyNameFinder, pattern_spans
from autodo.ports.names import NameFinderFailed
from tests.fixtures.synthetic.redaction_set import REDACTION_SET

pytestmark = pytest.mark.slow

DUTCH = (
    "Jan Jansen woont op Voorbeeldstraat 1, 1234 AB Voorbeeld"
    " en mailt jan@example.com over EUR 12,50"
)


@pytest.fixture(scope="module")
def finder() -> Iterator[SpacyNameFinder]:
    yield SpacyNameFinder()


def covered(text: str, value: str, found: list[str]) -> bool:
    """Every letter and digit of ``value`` lies inside something the finder found."""
    start = text.find(value)
    marks = [False] * len(text)
    for f in found:
        at = text.find(f)
        while at >= 0:
            for i in range(at, at + len(f)):
                marks[i] = True
            at = text.find(f, at + 1)
    return all(marks[i] for i in range(start, start + len(value)) if text[i].isalnum())


@pytest.mark.spec("RED-009.c")
def test_finds_the_four_kinds_without_a_connection(
    finder: SpacyNameFinder, monkeypatch: pytest.MonkeyPatch
) -> None:
    finder.find(["warm up"])
    attempts: list[Any] = []
    original = socket.socket.connect

    def counting(self: socket.socket, address: Any, *args: Any) -> Any:
        attempts.append(address)
        return original(self, address, *args)

    monkeypatch.setattr(socket.socket, "connect", counting)
    found = {(f.kind, f.text) for f in finder.find([DUTCH])}
    assert found == {
        ("name", "Jan Jansen"),
        ("address", "Voorbeeldstraat 1, 1234 AB Voorbeeld"),
        ("email", "jan@example.com"),
        ("amount", "EUR 12,50"),
    }
    assert attempts == []


@pytest.mark.spec("RED-009.d")
def test_recall_on_the_synthetic_set(finder: SpacyNameFinder) -> None:
    hits: Counter[str] = Counter()
    totals: Counter[str] = Counter()
    for case in REDACTION_SET:
        found = [f.text for f in finder.find([case["text"]])]
        for want in case["expect"]:
            totals[want["kind"]] += 1
            hits[want["kind"]] += covered(case["text"], want["text"], found)
    recall = {kind: hits[kind] / totals[kind] for kind in totals}
    assert recall["email"] >= 0.95 and recall["amount"] >= 0.95, recall
    assert recall["name"] >= 0.90 and recall["address"] >= 0.90, recall


@pytest.mark.spec("LNG-011.a")
def test_the_redaction_set_has_dutch_and_english() -> None:
    languages = Counter(case["lang"] for case in REDACTION_SET)
    assert languages["nl"] >= 50 and languages["en"] >= 50
    for case in REDACTION_SET:
        for want in case["expect"]:
            assert want["text"] in case["text"]
            if want["kind"] == "email":
                assert want["text"].split("@")[1].startswith("example.")


def test_a_failing_pipeline_is_reported() -> None:
    broken = SpacyNameFinder(pipelines=("no_such_pipeline",))
    with pytest.raises(NameFinderFailed):
        broken.find(["Jan Jansen"])


def test_patterns_alone_find_mail_and_amounts() -> None:
    kinds = {k for _, _, k in pattern_spans("mail sanne@example.org, € 12,50")}
    assert kinds == {"email", "amount"}
