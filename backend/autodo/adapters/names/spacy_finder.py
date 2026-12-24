"""The name finder: spaCy's Dutch and English pipelines plus patterns (RED-009, ADR 0020).

spaCy finds person names and places; patterns find email addresses, amounts, Dutch and English
street addresses and postcodes, and names after a greeting, a title or a sign-off. A word found
as part of a name is hidden wherever it appears again in the same call. spaCy guesses at text it
does not know, so a find needs a capital, a common word is not a name, and the pipeline of the
other language counts only for full names. Runs on the CPU only,
needs no AVX, and makes no network request: the pipelines are baked into the image.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from functools import cache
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

_PARTICLE_WORDS = {"van", "von", "de", "den", "der", "het", "ter", "ten", "te", "in", "'t", "la"}
_COMMON_NAMES = {"will", "may", "lang", "min", "weg"}
"""Common words that are also a name or a street."""
_TOKEN = re.compile(r"[^\s/]+")
_EDGES = ".,;:!?'\"()[]<>`\u201c\u201d\u2018\u2019"
_NUMBER = re.compile(r"\d+[a-zA-Z]?")
_PLACEHOLDER = re.compile(r"[A-Z][A-Z0-9]*_\d+")
_LETTERS = re.compile(r"[^\W\d_]+")
_CLEAR = 3
"""This many words of one language, and twice as many as of the other, make a text that one."""

Span = tuple[int, int, Kind]
NAME: Kind = "name"
RULES: tuple[tuple[re.Pattern[str], Kind], ...] = (
    (EMAIL, "email"),
    (AMOUNT, "amount"),
    (NL_ADDRESS, "address"),
    (EN_ADDRESS, "address"),
    (POSTCODE, "address"),
)


@cache
def stop_words() -> tuple[frozenset[str], frozenset[str]]:
    """spaCy's common Dutch and English words."""
    from spacy.lang.en.stop_words import STOP_WORDS as EN
    from spacy.lang.nl.stop_words import STOP_WORDS as NL

    return frozenset(NL), frozenset(EN)


def is_common(word: str) -> bool:
    word = word.casefold()
    return word not in _COMMON_NAMES and any(word in words for words in stop_words())


def language_of(texts: Sequence[str]) -> str | None:
    """``nl`` or ``en`` when the texts are clearly one of them."""
    dutch, english = stop_words()
    words = [w for t in texts for w in _LETTERS.findall(t.casefold())]
    nl = sum(w in dutch and w not in english for w in words)
    en = sum(w in english and w not in dutch for w in words)
    if nl >= _CLEAR and nl >= 2 * en:
        return "nl"
    if en >= _CLEAR and en >= 2 * nl:
        return "en"
    return None


def looks_like_name(word: str) -> bool:
    """A word with a capital (or from a script without them) that is not a common one."""
    if not word or _PLACEHOLDER.fullmatch(word) or is_common(word):
        return False
    return any(p[:1].isalpha() and not p[:1].islower() for p in re.split(r"[-_'\u2019]", word))


def name_runs(text: str, start: int, end: int, kind: Kind) -> list[tuple[int, int, int]]:
    """The parts of a find that can be a name or place, each with how many of its words look like
    one. Particles stay inside a part, and so do the numbers of an address."""
    runs: list[tuple[int, int, int]] = []
    run: list[tuple[int, int, bool, bool]] = []

    def close() -> None:
        while run and not (run[-1][2] or run[-1][3]):
            run.pop()
        while run and not (run[0][2] or run[0][3]):
            run.pop(0)
        names = sum(word[2] for word in run)
        if names:
            runs.append((run[0][0], run[-1][1], names))
        run.clear()

    for token in _TOKEN.finditer(text, start, end):
        word = token.group(0).strip(_EDGES)
        number = kind == "address" and _NUMBER.fullmatch(word) is not None
        name = looks_like_name(word)
        if name or number or word.casefold() in _PARTICLE_WORDS:
            run.append((token.start(), token.end(), name, number))
        else:
            close()
    close()
    return runs


def pattern_spans(text: str) -> list[Span]:
    """What the patterns find in ``text``."""
    spans: list[Span] = []
    for rx, kind in RULES:
        spans.extend((m.start(), m.end(), kind) for m in rx.finditer(text))
    for m in CUE.finditer(text):
        spans.extend((s, e, NAME) for s, e, _ in name_runs(text, m.start(1), m.end(1), NAME))
    return spans


def widen(text: str, spans: list[Span]) -> list[Span]:
    """Add every other place a word of a found name appears, and the particles before a name."""
    words = {w for s, e, k in spans if k == "name" for w in _WORD.findall(text[s:e])}
    words = {w for w in words if not is_common(w)}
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
    """A name without the greeting before it ("Hi Sanne" is "Sanne")."""
    words = list(re.finditer(r"\S+", text[start:end]))
    while len(words) > 1 and words[0].group(0).strip(",.").casefold() in _GREETINGS:
        words.pop(0)
    return (start + words[0].start() if words else start), end


def whole_words(text: str, start: int, end: int) -> tuple[int, int]:
    """The span, made longer where it starts or ends inside a word: what is found is replaced as
    whole words only (RED-013)."""
    while start > 0 and text[start].isalnum() and text[start - 1].isalnum():
        start -= 1
    while end < len(text) and text[end - 1].isalnum() and text[end].isalnum():
        end += 1
    return start, end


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
    found: set[Found] = set()
    for start, end, kind, _ in merged:
        start, end = whole_words(text, start, end)
        found.add(Found(kind, text[start:end].strip(" ,.")))
    kept = (
        f
        for f in found
        if len(f.text) > 1 and not (f.kind == "name" and f.text.casefold() in _GREETINGS)
    )
    return sorted(kept, key=lambda f: len(f.text), reverse=True)


def _kind_of(label: str) -> Kind | None:
    if label in _NAME_LABELS:
        return NAME
    return "address" if label in _PLACE_LABELS else None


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
            whole = language_of(texts)
            for text in texts:
                if not text.strip():
                    continue
                spans = pattern_spans(text)
                language = language_of([text]) or whole
                for pipeline, nlp in zip(self.pipelines, nlps, strict=True):
                    # Of the other language's pipeline only full names count (RED-013.c).
                    least = 1 if language is None or pipeline.startswith(language) else 2
                    for ent in nlp(text).ents:
                        kind = _kind_of(ent.label_)
                        if kind is None:
                            continue
                        runs = name_runs(text, ent.start_char, ent.end_char, kind)
                        spans.extend((s, e, kind) for s, e, names in runs if names >= least)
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
