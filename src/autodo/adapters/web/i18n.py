"""The instance language and text lookup for the web UI (LNG-001, LNG-002).

Every visible text comes from the key table in :mod:`texts`, where each key has an English and a
Dutch text. The language of the current request lives in a context variable that the app sets
for each request, so templates, macros and Python helpers all look texts up the same way.

- :func:`t` returns safe markup for templates: the text is escaped and its ``{fields}`` are
  filled in, escaped unless they are markup themselves.
- :func:`text` returns a plain string for Python code; Jinja escapes it when it is shown.
- :func:`tn` picks ``<key>.one`` or ``<key>.other`` by a count.
- :func:`message` turns a refusal from core, which is English, into the instance language.
"""

from __future__ import annotations

import re
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from functools import cache

from markupsafe import Markup, escape

from autodo.adapters.web.texts import TEXTS

LANGUAGES = ("en", "nl")
DEFAULT = "en"
LANGUAGE_NAMES: Mapping[str, str] = {"en": "English", "nl": "Nederlands"}
"""Each language in its own words, as the choice shows it (LNG-001)."""

_current: ContextVar[str] = ContextVar("autodo_language", default=DEFAULT)


def current() -> str:
    """The language of the current request: ``en`` or ``nl``."""
    return _current.get()


def use(language: str) -> None:
    """Make ``language`` the language of the rest of this request (or test)."""
    _current.set(language if language in LANGUAGES else DEFAULT)


@contextmanager
def using(language: str) -> Generator[None]:
    """Look texts up in ``language`` inside the block."""
    token = _current.set(language if language in LANGUAGES else DEFAULT)
    try:
        yield
    finally:
        _current.reset(token)


def from_accept_language(header: str | None) -> str:
    """Dutch when the browser's first known preference is ``nl``, otherwise English (LNG-001.c)."""
    ranked: list[tuple[float, int, str]] = []
    for n, part in enumerate((header or "").split(",")):
        tag, _, params = part.strip().partition(";")
        quality = 1.0
        if params.strip().startswith("q="):
            try:
                quality = float(params.strip()[2:])
            except ValueError:
                quality = 0.0
        primary = tag.strip().lower().split("-")[0]
        if primary in LANGUAGES and quality > 0:
            ranked.append((-quality, n, primary))
    return min(ranked)[2] if ranked else DEFAULT


def _raw(key: str, language: str) -> str:
    try:
        english, dutch = TEXTS[key]
    except KeyError:
        raise KeyError(f"no text for key {key!r} in texts.py") from None
    return dutch if language == "nl" else english


def text(key: str, /, **fields: object) -> str:
    """The text for ``key`` in the current language, with ``fields`` filled in, as plain text."""
    raw = _raw(key, current())
    return raw.format(**fields) if fields else raw


def t(key: str, /, **fields: object) -> Markup:
    """The text for ``key`` in the current language as safe markup, for templates."""
    raw = Markup(escape(_raw(key, current())))  # noqa: S704 - escaped first
    return raw.format(**fields) if fields else raw


def tn(key: str, count: int, /, **fields: object) -> Markup:
    """``<key>.one`` for a count of one, else ``<key>.other``; ``{n}`` is the count."""
    return t(f"{key}.{'one' if count == 1 else 'other'}", n=count, **fields)


def textn(key: str, count: int, /, **fields: object) -> str:
    """Plain-text :func:`tn`."""
    return text(f"{key}.{'one' if count == 1 else 'other'}", n=count, **fields)


class L:
    """A text looked up when it is shown, for labels defined at import time (``NavLink``s,
    glossaries): ``L("nav.home")`` reads as the current language's text wherever it is used as a
    string or in a template."""

    __slots__ = ("fields", "key")

    def __init__(self, key: str, /, **fields: object) -> None:
        self.key = key
        self.fields = fields

    def __str__(self) -> str:
        return text(self.key, **self.fields)

    def __html__(self) -> str:
        return str(t(self.key, **self.fields))

    def __repr__(self) -> str:
        return f"L({self.key!r})"

    def __eq__(self, other: object) -> bool:
        return str(self) == str(other)

    def __hash__(self) -> int:
        return hash(self.key)

    def __add__(self, other: object) -> str:
        return str(self) + str(other)

    def __radd__(self, other: object) -> str:
        return str(other) + str(self)

    def __len__(self) -> int:
        return len(str(self))

    def __getattr__(self, name: str) -> object:
        # str methods (``lower``, ``startswith``, ``format`` …) work on the current text.
        return getattr(str(self), name)


def js_texts() -> str:
    """The ``js.*`` texts in the current language as JSON, for the scripts' ``T()``."""
    import json

    return json.dumps(
        {key[3:]: text(key) for key in TEXTS if key.startswith("js.")},
        ensure_ascii=False,
        sort_keys=True,
    )


_FIELD = re.compile(r"\{(\w+)\}")


@cache
def _messages() -> tuple[dict[str, str], list[tuple[re.Pattern[str], str]]]:
    """English message texts (keys ``msg.*``) to their key: exact ones, and patterns for texts
    with fields."""
    exact: dict[str, str] = {}
    patterns: list[tuple[re.Pattern[str], str]] = []
    for key, (english, _dutch) in TEXTS.items():
        if not key.startswith("msg."):
            continue
        if _FIELD.search(english):
            parts = _FIELD.split(english)
            regex = "".join(
                re.escape(p) if i % 2 == 0 else f"(?P<{p}>.*?)" for i, p in enumerate(parts)
            )
            patterns.append((re.compile(f"^{regex}$", re.S), key))
        else:
            exact[english] = key
    # Longer templates first, so a specific text wins over a general one.
    patterns.sort(key=lambda item: -len(item[0].pattern))
    return exact, patterns


def _matches(english: str) -> list[tuple[str, dict[str, str]]]:
    exact, patterns = _messages()
    stripped = english.strip()
    for candidate in (stripped, stripped.rstrip(".")):
        if candidate in exact:
            return [(exact[candidate], {})]
    found: list[tuple[str, dict[str, str]]] = []
    for pattern, key in patterns:
        match = pattern.match(stripped) or pattern.match(stripped.rstrip("."))
        if match:
            found.append((key, match.groupdict()))
    return found


def message_key(english: str) -> tuple[str, dict[str, str]] | None:
    """The ``msg.*`` key and fields whose English text is ``english``, or ``None``. A message
    that wraps another (``the value: {problem}``) wins over a general one that would swallow the
    wrapper into a field."""
    found = _matches(english)
    for key, fields in found:
        if any(_matches(value) for value in fields.values()):
            return key, fields
    return found[0] if found else None


def _field(value: str) -> str:
    """A field of a message that is itself a message from core, translated (LNG-007.c)."""
    found = message_key(value)
    if found is None:
        return value
    key, fields = found
    return text(key, **{name: _field(v) for name, v in fields.items()})


def message(english: str) -> str:
    """A user-facing message from core, which is English, in the current language (LNG-002.d).

    A message the table does not know is shown as it is; the gate's check fails on core
    messages without a key, so that only happens for text that is not ours (an error a server
    sent, for example)."""
    if current() == DEFAULT:
        return english
    found = None
    capital = False
    if english[:1].isupper():
        # sentence() may have capitalised the refusal already (UIX-007).
        found = message_key(english[:1].lower() + english[1:])
        capital = found is not None
    if found is None:
        found = message_key(english)
    if found is None:
        return english
    key, fields = found
    translated = text(key, **{name: _field(value) for name, value in fields.items()})
    if capital:
        translated = translated[:1].upper() + translated[1:]
    if english.strip().endswith(".") and not translated.endswith((".", "!", "?")):
        translated += "."
    return translated
