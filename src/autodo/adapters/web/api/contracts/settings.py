"""Settings (screens.md 9, platform/settings-store): one store, the short list, all settings, and
edit as text. Refusals are codes with their numbers (SET-012); the frontend writes the sentence."""

from __future__ import annotations

from typing import Literal

from autodo.adapters.web.api.contracts import Endpoint, Model

Value = str | int | bool | list[str] | None
"""Text, a whole number, an amount as text (``"12.50"``), an option key, a switch, a list, or
``None`` for an optional setting that is not set."""

Kind = Literal["text", "number", "amount", "choice", "switch", "list"]
Scope = Literal["instance", "user", "area"]
Code = Literal[
    "empty",
    "not_a_number",
    "out_of_range",
    "not_an_option",
    "not_on_or_off",
    "invalid",
    "unreadable",
    "unknown_key",
    "duplicate",
]


class Setting(Model):
    key: str
    group: str
    """The group in English (``"AI and privacy"``); the frontend may show its own word."""
    kind: Kind
    scope: Scope
    area: str | None
    """The area's name, for a setting of one area."""
    name: str
    help: str
    value: Value
    default: Value
    changed: bool
    restart: bool
    """A change takes effect after a restart."""
    options: list[str]
    """A choice's option keys."""
    low: int | str | None
    high: int | str | None
    """The range of a number or an amount, or the length of a text."""
    unit: str | None
    optional: bool


class Settings(Model):
    settings: list[Setting]
    revision: int


class NewValue(Model):
    value: Value


class Refusal(Model):
    """The ``detail`` of a ``422`` from setting one value: why, and the value that was kept."""

    low: int | str | None
    high: int | str | None
    options: list[str]
    kept: Value


class Text(Model):
    text: str
    revision: int


class Draft(Model):
    text: str


class Problem(Model):
    line: int
    code: Code
    key: str | None
    suggestion: str | None
    """The nearest key, for ``unknown_key``."""
    other: int | None
    """The line a ``duplicate`` repeats."""
    low: int | str | None
    high: int | str | None
    options: list[str]


class Checked(Model):
    problems: list[Problem]
    changes: int
    """How many settings the text changes; 0 while any line is wrong."""


class Save(Model):
    text: str
    revision: int
    """The revision the text was read at; an older one is refused as ``stale``."""


class Saved(Model):
    changes: int
    revision: int


class Wrong(Model):
    """The ``detail`` of a ``422`` from saving a text."""

    problems: list[Problem]


ENDPOINTS = [
    Endpoint("settings.list", "GET", "/settings", Settings),
    Endpoint("settings.text", "GET", "/settings/text", Text),
    Endpoint("settings.check", "POST", "/settings/text/check", Checked, body=Draft),
    Endpoint("settings.save", "PUT", "/settings/text", Saved, body=Save),
    Endpoint("settings.set", "PUT", "/settings/{key}", Setting, body=NewValue),
    Endpoint("settings.reset", "DELETE", "/settings/{key}", Setting),
]
