"""Texts core builds itself, in the current language (LNG-002, issue #157).

Core keeps writing English: the CLI, the CSV download and the specs read it. The web adapter
shows these texts in the instance language: VAT box and period labels by their code, and core's
sentences (rounding lines, notes, reasons) through their ``msg.*`` key, with the amounts and
dates inside them formatted for the language.
"""

from __future__ import annotations

import re
from datetime import date

from autodo.adapters.web import formats, i18n
from autodo.adapters.web.i18n import L, text
from autodo.core.mail.rules import size_text
from autodo.core.vat import LABELS, Period

BOX_LABELS: dict[str, L] = {
    "1a": L("vat.box.1a"),
    "1b": L("vat.box.1b"),
    "1c": L("vat.box.1c"),
    "1d": L("vat.box.1d"),
    "1e": L("vat.box.1e"),
    "2a": L("vat.box.2a"),
    "3a": L("vat.box.3a"),
    "3b": L("vat.box.3b"),
    "4a": L("vat.box.4a"),
    "4b": L("vat.box.4b"),
    "5a": L("vat.box.5a"),
    "5b": L("vat.box.5b"),
    "5c": L("vat.box.5c"),
    "5d": L("vat.box.5d"),
    "5g": L("vat.box.5g"),
}
"""Every box of the return; the English texts equal core's ``LABELS``."""

_WORDS: dict[str, L] = {
    "Private use": L("vat.entry.private_use"),  # text-ok: core's words
    "Reduction": L("vat.entry.reduction"),  # text-ok: core's words
    "no currency": L("vat.no_currency"),
    "domestic": L("vat_document.kind.domestic"),
    "reverse charge": L("vat_document.kind.reverse_charge"),
    "EU": L("vat_document.kind.eu"),
    "outside EU": L("vat_document.kind.outside_eu"),
}
"""Words core puts inside its sentences."""

_NESTED = frozenset({"reason"})
"""Fields that hold another of core's sentences."""

_DECIMAL = re.compile(r"-?\d+\.\d+")
_STAMP = re.compile(r"^(\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2}))?$")


def _dutch() -> bool:
    return i18n.current() == "nl"


def box_label(code: str) -> str:
    """A box's label, such as ``Sales in the Netherlands at 21%`` for ``1a``."""
    found = BOX_LABELS.get(code)
    return str(found) if found is not None else LABELS.get(code, code)


def period_label(period: Period) -> str:
    """``Quarter 4 of 2026`` / ``Kwartaal 4 van 2026``, ``December 2026`` / ``december 2026``."""
    if not _dutch():
        return period.label
    if "-Q" in period.key:
        year, q = period.key.split("-Q")
        return text("vat.period.quarter", q=q, year=year)
    if "-" in period.key:
        return f"{formats.MONTHS_NL[period.start.month - 1]} {period.start.year}"
    return period.label


def localised(value: str) -> str:
    """Amounts and dates inside core's text in the current language: ``1234.50`` reads
    ``1.234,50`` and ``2026-12-08 14:05`` reads ``8 december 2026 14:05`` in Dutch."""
    if not _dutch():
        return value
    stamp = _STAMP.match(value.strip())
    if stamp:
        shown = formats.day(date.fromisoformat(stamp.group(1)))
        return f"{shown} {stamp.group(2)}" if stamp.group(2) else shown
    return _DECIMAL.sub(lambda m: formats.decimal(m.group()), value)


def _field(name: str, value: str) -> str:
    if name in _NESTED:
        return core_text(value)
    word = _WORDS.get(value)
    if word is not None:
        return str(word)
    return localised(value)


def core_text(english: str) -> str:
    """One of core's sentences in the current language; a sentence without a ``msg.*`` key keeps
    its words, with its amounts and dates formatted (LNG-002)."""
    if not _dutch():
        return english
    stripped = english.strip()
    found = i18n.message_key(stripped)
    capital = False
    if found is None and stripped[:1].isupper():
        found = i18n.message_key(stripped[:1].lower() + stripped[1:])
        capital = found is not None
    if found is None:
        return localised(english)
    key, fields = found
    translated = text(key, **{k: _field(k, v) for k, v in fields.items()})
    if capital:
        translated = translated[:1].upper() + translated[1:]
    if stripped.endswith(".") and not translated.endswith((".", "!", "?")):
        translated += "."
    return translated


def core_sentence(english: str) -> str:
    """:func:`core_text` starting with a capital, for a reason shown on its own."""
    shown = core_text(english)
    return shown[:1].upper() + shown[1:]


def mail_estimate(count: int, size: int) -> str:
    """``12 messages, 1.5 MB`` / ``12 berichten, 1,5 MB`` (MIN-006)."""
    return i18n.textn("mailboxes.messages", count, size=formats.number(size_text(size)))


def install(env: object) -> None:
    """The helpers as template globals."""
    getattr(env, "globals").update(  # noqa: B009 - Jinja's Environment is untyped here
        box_label=box_label,
        period_label=period_label,
        core_text=core_text,
        core_sentence=core_sentence,
        mail_estimate=mail_estimate,
    )
