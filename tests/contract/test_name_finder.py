"""The spaCy name finder on its own (RED-009.c, RED-009.d, LNG-011.a)."""

from __future__ import annotations

import re
import socket
from collections import Counter
from collections.abc import Iterator
from typing import Any

import pytest

from autodo.adapters.names.spacy_finder import SpacyNameFinder, pattern_spans
from autodo.core.llm.redaction import Redactor
from autodo.ports.names import NameFinderFailed
from tests.fixtures.synthetic.ordinary_set import ORDINARY_CALLS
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


def redacted(finder: SpacyNameFinder, texts: tuple[str, ...]) -> list[str]:
    redactor = Redactor()
    redactor.add_entities([(f.kind, f.text) for f in finder.find(list(texts))])
    return [redactor.redact(text) for text in texts]


@pytest.mark.spec("RED-013.b")
def test_ordinary_words_stay(finder: SpacyNameFinder) -> None:
    total, wrong = 0, list[str]()
    for call in ORDINARY_CALLS:
        for text, out in zip(call.texts, redacted(finder, call.texts), strict=True):
            for name in call.holds:
                assert name not in out
                text = text.replace(name, "")
            words = Counter(re.findall(r"\w+", text))
            total += words.total()
            wrong += (words - Counter(re.findall(r"\w+", out))).elements()
    assert len(wrong) <= total * 0.01, wrong
    assert not {"Belastingen", "Financiën", "Overig"} & set(wrong)


@pytest.mark.spec("RED-013.c")
def test_a_foreign_name_in_a_dutch_text(finder: SpacyNameFinder) -> None:
    text = (
        "Je afspraak met Priya Sharma is verzet naar dinsdag. Neem je pasje mee, "
        "want zonder pasje kun je niet naar binnen."
    )
    assert [f.text for f in finder.find([text])] == ["Priya Sharma"]


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("Je betaalt € 12,50p.p. voor de lunch.", "12,50"),
        ("Bezorgd op Kerkweg 12bis in de middag.", "Kerkweg 12"),
        ("Hi Will, the invoice is attached.", "Will"),
        ("Afspraak met Jan in 't Veld op maandag.", "Veld"),
        ("Beste Sanne, zie de brief van Sanne/Daan.", "Sanne"),
    ],
)
def test_what_is_found_is_gone(finder: SpacyNameFinder, text: str, value: str) -> None:
    assert value not in redacted(finder, (text,))[0]


def test_a_failing_pipeline_is_reported() -> None:
    broken = SpacyNameFinder(pipelines=("no_such_pipeline",))
    with pytest.raises(NameFinderFailed):
        broken.find(["Jan Jansen"])


def test_patterns_alone_find_mail_and_amounts() -> None:
    kinds = {k for _, _, k in pattern_spans("mail sanne@example.org, € 12,50")}
    assert kinds == {"email", "amount"}
