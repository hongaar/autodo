"""Placeholders for identifiers and personal data, and their restoration (RED-001 to 003, 007).

The pattern rules err towards over-redaction: a false positive costs a little answer quality, a
false negative leaks an identifier (design D6). The map from placeholder to value lives only in
the :class:`Redactor` of one call.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from autodo.core.llm.identifiers import (
    IBAN_LENGTHS,
    IBAN_MAX,
    IBAN_MIN,
    bsn_is_valid,
    iban_is_valid,
    luhn_is_valid,
)

ENTITY_KINDS = {"name": "NAME", "address": "ADDRESS", "email": "EMAIL", "amount": "AMOUNT"}
PLACEHOLDER = re.compile(r"\[([A-Z][A-Z0-9]{0,23})_(\d+)\]")
LABEL = re.compile(r"[A-Z][A-Z0-9]{0,23}")
BARE = re.compile(r"(?<![\w\[])[A-Z][A-Z0-9]{0,23}_\d+(?![\w\]])")
"""A placeholder written without its brackets, as a whole word (RED-007)."""


class KnownValueRejected(ValueError):
    """A known value that cannot be used (RED-005.d). The message is user-facing."""


@dataclass(frozen=True, slots=True)
class KnownValue:
    """A value autodo already knows, such as a subject's name, and its label (RED-005)."""

    label: str
    text: str


class HiddenBy(StrEnum):
    """What replaced a value with a placeholder (RED-012)."""

    RULE = "rule"
    KNOWN = "known"
    FINDER = "finder"


@dataclass(frozen=True, slots=True)
class Hidden:
    """One placeholder of a call: what it stands for and what replaced it (RED-012)."""

    placeholder: str
    value: str
    by: HiddenBy


def check_known(values: Sequence[KnownValue]) -> tuple[KnownValue, ...]:
    for value in values:
        if not LABEL.fullmatch(value.label):
            raise KnownValueRejected(
                f"known value label {value.label!r} must be up to 24 uppercase letters or digits, "
                "starting with a letter"
            )
        if not value.text.strip():
            raise KnownValueRejected(f"a known value labelled {value.label} has no text")
    return tuple(values)


_IBAN_START = re.compile(r"(?<![A-Za-z0-9])[A-Z]{2}\d{2}(?=[A-Z0-9 ])")
_CARD = re.compile(r"(?<![\d])\d(?:[ -]?\d){12,18}(?![\d])")
_BSN = re.compile(r"(?<![\d])\d{9}(?![\d])")
# Dutch passport and identity card numbers: 2 letters, 6 letters or digits, 1 digit; no letter O.
_DOCUMENT = re.compile(r"(?<![A-Za-z0-9])[A-NP-Z]{2}[A-NP-Z0-9]{6}\d(?![A-Za-z0-9])")
_PHONE = re.compile(r"(?<![\w+])(?:(?:\+|00)\d(?:[ -]?\(?\d\)?){7,14}|0\d(?:[ -]?\d){8})(?![\w])")


def _iban_spans(text: str) -> list[tuple[int, int]]:
    """Spans of valid IBANs, written compact or in groups separated by single spaces."""
    spans: list[tuple[int, int]] = []
    for match in _IBAN_START.finditer(text):
        start = match.start()
        if spans and start < spans[-1][1]:
            continue
        # Collect alphanumerics, allowing single spaces, up to the longest IBAN.
        chars: list[str] = []
        ends: list[int] = []
        i = start
        while i < len(text) and len(chars) < IBAN_MAX:
            ch = text[i]
            if ch.isascii() and (ch.isdigit() or ch.isupper()):
                chars.append(ch)
                ends.append(i + 1)
                i += 1
            elif ch == " " and i + 1 < len(text) and text[i + 1].isalnum() and chars:
                i += 1
            else:
                break
        expected = IBAN_LENGTHS.get("".join(chars[:2]))
        lengths = [expected] if expected else range(min(len(chars), IBAN_MAX), IBAN_MIN - 1, -1)
        for length in lengths:
            if length <= len(chars) and iban_is_valid("".join(chars[:length])):
                end = ends[length - 1]
                after = text[end : end + 1]
                if not (after.isascii() and after.isalnum()):
                    spans.append((start, end))
                break
    return spans


def _checked(
    pattern: re.Pattern[str], check: Callable[[str], bool]
) -> Callable[[str], list[tuple[int, int]]]:
    def spans(text: str) -> list[tuple[int, int]]:
        found: list[tuple[int, int]] = []
        for match in pattern.finditer(text):
            digits = re.sub(r"[^0-9A-Z]", "", match.group(0))
            if check(digits):
                found.append(match.span())
        return found

    return spans


RULES: tuple[tuple[str, Callable[[str], list[tuple[int, int]]]], ...] = (
    ("IBAN", _iban_spans),
    ("CARD", _checked(_CARD, luhn_is_valid)),
    ("BSN", _checked(_BSN, bsn_is_valid)),
    ("DOCUMENT", _checked(_DOCUMENT, lambda _: True)),
    ("PHONE", _checked(_PHONE, lambda _: True)),
)


def _whole(text: str) -> str:
    """A pattern for ``text`` as a whole word. An underscore ends a word, as in a file name, and
    so does a possessive s ("Sannes fiets")."""
    before = r"(?<![^\W_])" if text[0].isalnum() else ""
    after = r"(?=s?(?:[\W_]|$))" if text[-1].isalnum() else ""
    return f"{before}{re.escape(text)}{after}"


def map_strings(value: Any, fn: Callable[[str], str]) -> Any:
    """``value`` with ``fn`` applied to every string at any depth; keys stay as they are."""
    if isinstance(value, str):
        return fn(value)
    if isinstance(value, list):
        return [map_strings(v, fn) for v in value]  # pyright: ignore[reportUnknownVariableType]
    if isinstance(value, dict):
        return {k: map_strings(v, fn) for k, v in value.items()}  # pyright: ignore[reportUnknownVariableType]
    return value


def strings_of(value: Any) -> list[str]:
    found: list[str] = []
    map_strings(value, lambda s: found.append(s) or s)
    return found


@dataclass
class Redactor:
    """The placeholders of one call (RED-002)."""

    by_value: dict[str, str] = field(default_factory=dict[str, str])
    by_placeholder: dict[str, str] = field(default_factory=dict[str, str])
    made_by: dict[str, HiddenBy] = field(default_factory=dict[str, HiddenBy])
    """What made each placeholder first (RED-012)."""
    counts: dict[str, int] = field(default_factory=dict[str, int])
    entities: list[str] = field(default_factory=list[str])
    """Entity texts in replacement order (longest first)."""
    known: tuple[KnownValue, ...] = ()
    """Known values, replaced before everything else (RED-005)."""
    _known_pattern: re.Pattern[str] | None = field(default=None, init=False, repr=False)
    _known_by_text: dict[str, KnownValue] = field(
        default_factory=dict[str, KnownValue], init=False, repr=False
    )

    def __post_init__(self) -> None:
        values = sorted(self.known, key=lambda v: len(v.text.strip()), reverse=True)
        for value in values:
            self._known_by_text.setdefault(value.text.strip().casefold(), value)
        if values:
            alternatives = "|".join(re.escape(v.text.strip()) for v in values)
            self._known_pattern = re.compile(rf"(?<!\w)(?:{alternatives})(?!\w)", re.IGNORECASE)

    def apply_known(self, text: str) -> str:
        """Replace known values, ignoring case, whole words only (RED-005)."""
        if self._known_pattern is None:
            return text

        def swap(match: re.Match[str]) -> str:
            value = self._known_by_text[match.group(0).casefold()]
            return self.placeholder(value.label, value.text.strip(), HiddenBy.KNOWN)

        return self._known_pattern.sub(swap, text)

    def placeholder(self, kind: str, value: str, by: HiddenBy = HiddenBy.RULE) -> str:
        found = self.by_value.get(value)
        if found is None:
            self.counts[kind] = self.counts.get(kind, 0) + 1
            found = f"[{kind}_{self.counts[kind]}]"
            self.by_value[value] = found
            self.by_placeholder[found] = value
            self.made_by[found] = by
        return found

    def patterns(self, text: str) -> str:
        """Replace every hard identifier (RED-001)."""
        for kind, find in RULES:
            spans = find(text)
            if not spans:
                continue
            parts: list[str] = []
            last = 0
            for start, end in spans:
                if start < last:
                    continue
                parts.append(text[last:start])
                parts.append(self.placeholder(kind, text[start:end]))
                last = end
            parts.append(text[last:])
            text = "".join(parts)
        return text

    def add_entities(self, found: list[tuple[str, str]]) -> None:
        """Register entities from ``redact.entities`` as ``(kind, text)`` pairs (RED-009)."""
        for kind, text in sorted(found, key=lambda kt: len(kt[1]), reverse=True):
            label = ENTITY_KINDS.get(kind)
            text = text.strip()
            if label is None or not text or PLACEHOLDER.fullmatch(text):
                continue
            self.placeholder(label, text, HiddenBy.FINDER)
            if text not in self.entities:
                self.entities.append(text)

    def apply_entities(self, text: str) -> str:
        """Replace what the name finder found, as whole words only (RED-013)."""
        if not self.entities:
            return text
        found = "|".join(_whole(entity) for entity in self.entities)
        # Placeholders already in the text match as a whole, so nothing is replaced inside one.
        return re.sub(
            rf"{found}|{PLACEHOLDER.pattern}",
            lambda m: self.by_value.get(m.group(0), m.group(0)),
            text,
        )

    def redact_instructions(self, text: str) -> str:
        """autodo's own instructions: identifiers and known values only (RED-013)."""
        return self.patterns(self.apply_known(text))

    def redact(self, text: str) -> str:
        return self.apply_entities(self.redact_instructions(text))

    def hidden_in(self, text: str) -> tuple[Hidden, ...]:
        """The placeholders that stand in ``text``, in the order they were made (RED-012)."""
        there = set(PLACEHOLDER.findall(text))
        return tuple(
            Hidden(placeholder, self.restore_text(value), self.made_by[placeholder])
            for placeholder, value in self.by_placeholder.items()
            if tuple(placeholder[1:-1].rsplit("_", 1)) in there
        )

    def restore_text(self, text: str) -> str:
        text = PLACEHOLDER.sub(lambda m: self.by_placeholder.get(m.group(0), m.group(0)), text)
        if not self.by_placeholder:
            return text

        def bare(match: re.Match[str]) -> str:
            # Only tokens this call created, written without their brackets (RED-007).
            return self.by_placeholder.get(f"[{match.group(0)}]", match.group(0))

        return BARE.sub(bare, text)

    def restore(self, value: Any) -> Any:
        return map_strings(value, self.restore_text)
