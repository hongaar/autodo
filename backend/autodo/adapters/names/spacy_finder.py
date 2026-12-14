"""The name finder: spaCy's Dutch and English pipelines plus patterns (RED-009, ADR 0020).

spaCy finds person names and places; patterns find email addresses, amounts, Dutch and English
street addresses and postcodes, and names after a greeting, a title or a sign-off. A word found
as part of a name is hidden wherever it appears again in the same call. Runs on the CPU only,
needs no AVX, and makes no network request: the pipelines are baked into the image.
"""

from __future__ import annotations

import re
import threading
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from typing import Any

from autodo.ports.names import TIMEOUT_S, Found, Kind, NameFinderFailed

PIPELINES = ("nl_core_news_md", "en_core_web_md")
_EXCLUDE = ["parser", "lemmatizer", "morphologizer", "attribute_ruler", "senter", "tagger"]
_NAME_LABELS = {"PERSON", "PER"}
_PLACE_LABELS = {"GPE", "LOC", "FAC"}

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_CUR = r"(?:€|EUR|£|GBP|\$|USD)"
AMOUNT = re.compile(
    rf"{_CUR}\s?\d[\d.,]*\d(?:,-)?|{_CUR}\s?\d(?:,-)?"
    r"|\d[\d.,]*\d\s?(?:euro|EUR|GBP|USD)\b|\d\s?(?:euro|EUR|GBP|USD)\b"
)
_STREET = (
    r"[A-Z][a-zà-ÿ]+"
    r"(?:straat|weg|laan|plein|gracht|kade|singel|dijk|hof|steeg|markt|pad|park|plantsoen)"
)
_PLACE = r"[A-Z][\w-]*(?:(?:\s(?:aan|den|de|op|bij|het))+\s[A-Z][\w-]*)*"
NL_ADDRESS = re.compile(rf"\b{_STREET}\s\d+[a-zA-Z]?(?:,?\s\d{{4}}\s?[A-Z]{{2}}(?:\s{_PLACE})?)?")
POSTCODE = re.compile(rf"\b\d{{4}}\s?[A-Z]{{2}}\b(?:\s{_PLACE})?")
EN_ADDRESS = re.compile(
    r"\b\d+[A-Za-z]?\s(?:[A-Z][a-z]+\s)+"
    r"(?:Street|Road|Lane|Avenue|Grove|Close|Way|Drive|Place|Court|Square|Terrace)"
    r"(?:,\s[A-Z][a-z]+(?:\s[A-Z][a-z]+)?)?"
)
_PARTICLES = r"(?:(?:van|de|den|der|het|ter|ten|te|in|'t)\s)*"
_CAP = r"[A-Z][a-zà-ÿ]+(?:-[A-Z][a-zà-ÿ]+)?"
_NAME = rf"{_CAP}(?:\s{_PARTICLES}{_CAP})?"
CUE = re.compile(
    r"(?:\b(?:Mr|Mrs|Ms|Miss|Dr|Dear|Hi|Hello|Hey|heer|mevrouw|Mevrouw|mevr|dhr|dokter|Dokter|Beste|Hoi|Dag|Lieve|Geachte)\.?\s"
    r"|(?:regards|Regards|Best|Thanks|Cheers|groet|Groet|Groeten|groeten|Groetjes|groetjes)[,!]?\s+)"
    rf"({_PARTICLES}{_NAME})"
)
_GREETINGS = {
    "beste",
    "hoi",
    "dag",
    "lieve",
    "geachte",
    "dear",
    "hi",
    "hello",
    "hey",
    "mr",
    "mrs",
    "ms",
    "dr",
}
_WORD = re.compile(r"[A-Z][a-zà-ÿ]{2,}")
_PARTICLE_BEFORE = re.compile(r"\b(?:van|de|den|der|ter|ten)\s")

Span = tuple[int, int, Kind]
NAME: Kind = "name"
RULES: tuple[tuple[re.Pattern[str], Kind], ...] = (
    (EMAIL, "email"),
    (AMOUNT, "amount"),
    (NL_ADDRESS, "address"),
    (EN_ADDRESS, "address"),
    (POSTCODE, "address"),
)


def pattern_spans(text: str) -> list[Span]:
    """What the patterns find in ``text``."""
    spans: list[Span] = []
    for rx, kind in RULES:
        spans.extend((m.start(), m.end(), kind) for m in rx.finditer(text))
    spans.extend((m.start(1), m.end(1), NAME) for m in CUE.finditer(text))
    return spans


def widen(text: str, spans: list[Span]) -> list[Span]:
    """Add every other place a word of a found name appears, and the particles before a name."""
    words = {w for s, e, k in spans if k == "name" for w in _WORD.findall(text[s:e])}
    more: list[Span] = []
    for word in words:
        more.extend(
            (m.start(), m.end(), NAME) for m in re.finditer(rf"\b{re.escape(word)}\b", text)
        )
    spans = spans + more
    starts = {s for s, _, k in spans if k == "name"}
    for m in _PARTICLE_BEFORE.finditer(text):
        if m.end() in starts:
            spans.append((m.start(), m.end(), NAME))
    return spans


def trim_name(text: str, start: int, end: int) -> tuple[int, int]:
    """A name never ends in a lower-case word ("Jan Jansen woont" is "Jan Jansen")."""
    words = list(re.finditer(r"\S+", text[start:end]))
    while len(words) > 1 and not words[-1].group(0)[:1].isupper():
        words.pop()
    while len(words) > 1 and words[0].group(0).strip(",.").casefold() in _GREETINGS:
        words.pop(0)
    if words:
        start += words[0].start()
        words = [w for w in re.finditer(r"\S+", text[start:end])][: len(words)]
    return start, start + words[-1].end() if words else end


def merge(text: str, spans: list[Span]) -> list[Found]:
    """Overlapping or touching spans become one; the kind of the longest part wins."""
    spans = [(*trim_name(text, s, e), k) if k == "name" else (s, e, k) for s, e, k in spans]
    ordered = sorted(spans, key=lambda s: (s[0], -s[1]))
    merged: list[list[Any]] = []
    for start, end, kind in ordered:
        if merged and start <= merged[-1][1] and not text[merged[-1][1] : start].strip(" "):
            last = merged[-1]
            if end - start > last[3]:
                last[2], last[3] = kind, end - start
            last[1] = max(last[1], end)
        else:
            merged.append([start, end, kind, end - start])
    found = {Found(kind, text[s:e].strip(" ,.")) for s, e, kind, _ in merged}
    kept = (
        f
        for f in found
        if len(f.text) > 1 and not (f.kind == "name" and f.text.casefold() in _GREETINGS)
    )
    return sorted(kept, key=lambda f: len(f.text), reverse=True)


class SpacyNameFinder:
    """Loads the pipelines on first use; one call at a time per process."""

    def __init__(
        self, pipelines: tuple[str, ...] = PIPELINES, timeout_s: float = TIMEOUT_S
    ) -> None:
        self.pipelines = pipelines
        self.timeout_s = timeout_s
        self._nlp: list[Any] | None = None
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="names")

    def _load(self) -> list[Any]:
        if self._nlp is None:
            import spacy

            self._nlp = [spacy.load(name, exclude=_EXCLUDE) for name in self.pipelines]
        return self._nlp

    def _find(self, texts: list[str]) -> list[Found]:
        with self._lock:
            nlps = self._load()
            found: list[Found] = []
            for text in texts:
                if not text.strip():
                    continue
                spans = pattern_spans(text)
                for nlp in nlps:
                    for ent in nlp(text).ents:
                        if ent.label_ in _NAME_LABELS:
                            spans.append((ent.start_char, ent.end_char, NAME))
                        elif ent.label_ in _PLACE_LABELS:
                            spans.append((ent.start_char, ent.end_char, "address"))
                found += merge(text, widen(text, spans))
        unique = {f.text: f for f in found}
        return sorted(unique.values(), key=lambda f: len(f.text), reverse=True)

    def find(self, texts: list[str]) -> list[Found]:
        try:
            return self._pool.submit(self._find, texts).result(timeout=self.timeout_s)
        except FutureTimeout:
            raise NameFinderFailed(f"took longer than {self.timeout_s:.0f} seconds") from None
        except NameFinderFailed:
            raise
        except Exception as exc:  # any failure means names could not be hidden
            raise NameFinderFailed(type(exc).__name__) from exc
