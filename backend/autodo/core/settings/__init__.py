"""The settings store's rules (platform/settings-store): definitions, values and their text.

Core: no storage and no adapter. A definition says what a setting is; ``parse`` and ``accept``
turn what a user typed or sent into a value or refuse it with a stable code (SET-012); ``show``
writes a value as the text form reads it (SET-007).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import StrEnum

KEY = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")
"""What a key looks like: lowercase dotted words (SET-001)."""

GROUPS = (
    "You",
    "Trust",
    "Mail",
    "Papers",
    "Money",
    "Calendar",
    "AI and privacy",
    "Updates",
    "Regional settings",
    "This installation",
    "Look",
)
"""The groups in the order the views and the text show them."""

Value = str | int | bool | tuple[str, ...] | None
"""A setting's value: text, a whole number, an amount as canonical text (``"12.50"``), a choice's
option key, a switch, a list of text, or ``None`` for an optional setting that is not set."""


class Kind(StrEnum):
    TEXT = "text"
    NUMBER = "number"
    AMOUNT = "amount"
    CHOICE = "choice"
    SWITCH = "switch"
    LIST = "list"


class Scope(StrEnum):
    INSTANCE = "instance"
    """One value for everyone on this instance."""
    USER = "user"
    """One value per user; each user sees only their own."""


class Code(StrEnum):
    """Why a value is refused (SET-012). The frontend holds the sentences."""

    EMPTY = "empty"
    NOT_A_NUMBER = "not_a_number"
    OUT_OF_RANGE = "out_of_range"
    NOT_AN_OPTION = "not_an_option"
    NOT_ON_OR_OFF = "not_on_or_off"
    INVALID = "invalid"
    NO_TAILSCALE_KEY = "no_tailscale_key"


class Refused(Exception):
    """A value the setting's validation refuses, with what the frontend needs to say why."""

    def __init__(
        self,
        code: Code,
        low: int | str | None = None,
        high: int | str | None = None,
        options: Sequence[str] = (),
    ) -> None:
        super().__init__(code.value)
        self.code = code
        self.low = low
        self.high = high
        self.options = tuple(options)
        self.key: str | None = None
        """The setting refused, once known: set where a backing refuses a change."""


class Invalid(Exception):
    """Raised by a definition's own ``check`` for a text it does not accept."""


Check = Callable[[str], str]
"""A definition's own rule for a text (or each item of a list): the cleaned text, or ``Invalid``."""


@dataclass(frozen=True)
class Definition:
    key: str
    kind: Kind
    default: Value
    group: str
    name: str
    """The plain name, in English."""
    help: str
    """One line of help, in English."""
    scope: Scope = Scope.INSTANCE
    restart: bool = False
    """Whether a change takes effect only after a restart."""
    low: int | Decimal | None = None
    high: int | Decimal | None = None
    """The range of a number, an amount, or the length of a text."""
    unit: str | None = None
    options: tuple[str, ...] = ()
    """A choice's option keys."""
    optional: bool = False
    """Whether the setting may be left unset (``None``), shown as an empty value."""
    places: int = 2
    """Decimals of an amount."""
    check: Check | None = field(default=None, compare=False)


SWITCH = {"on": True, "off": False}


def _range(definition: Definition) -> tuple[int | str | None, int | str | None]:
    def one(bound: int | Decimal | None) -> int | str | None:
        if isinstance(bound, Decimal):
            return show_amount(bound, definition.places)
        return bound

    return one(definition.low), one(definition.high)


def _refuse_range(definition: Definition) -> Refused:
    low, high = _range(definition)
    return Refused(Code.OUT_OF_RANGE, low, high)


def show_amount(amount: Decimal, places: int) -> str:
    return f"{amount:.{places}f}"


def _amount(definition: Definition, text: str) -> str:
    try:
        amount = Decimal(text)
    except InvalidOperation:
        raise Refused(Code.NOT_A_NUMBER) from None
    if not amount.is_finite():
        raise Refused(Code.NOT_A_NUMBER)
    exponent = amount.as_tuple().exponent
    if isinstance(exponent, int) and -exponent > definition.places:
        raise Refused(Code.INVALID)
    low, high = definition.low, definition.high
    if (low is not None and amount < low) or (high is not None and amount > high):
        raise _refuse_range(definition)
    return show_amount(amount, definition.places)


def _text(definition: Definition, text: str) -> str:
    if definition.check is not None:
        try:
            text = definition.check(text)
        except Invalid:
            raise Refused(Code.INVALID) from None
    low, high = definition.low, definition.high
    if (isinstance(low, int) and len(text) < low) or (isinstance(high, int) and len(text) > high):
        raise _refuse_range(definition)
    return text


def parse(definition: Definition, raw: str, options: Sequence[str] | None = None) -> Value:
    """The value of a text as a user types it in a field or a line; ``Refused`` otherwise.
    ``options`` replaces a choice's own options when they are data (the areas)."""
    text = raw.strip()
    kind = definition.kind
    if not text and kind is not Kind.LIST:
        if definition.optional:
            return None
        raise Refused(Code.EMPTY)
    if kind is Kind.TEXT:
        if "\n" in text or "\r" in text:
            raise Refused(Code.INVALID)
        return _text(definition, text)
    if kind is Kind.NUMBER:
        if not re.fullmatch(r"-?\d+", text):
            raise Refused(Code.NOT_A_NUMBER)
        number = int(text)
        low, high = definition.low, definition.high
        if (low is not None and number < low) or (high is not None and number > high):
            raise _refuse_range(definition)
        return number
    if kind is Kind.AMOUNT:
        return _amount(definition, text)
    if kind is Kind.CHOICE:
        allowed = tuple(definition.options if options is None else options)
        found = next((o for o in allowed if o.lower() == text.lower()), None)
        if found is None:
            raise Refused(Code.NOT_AN_OPTION, options=allowed)
        return found
    if kind is Kind.SWITCH:
        if text.lower() not in SWITCH:
            raise Refused(Code.NOT_ON_OR_OFF)
        return SWITCH[text.lower()]
    items = [item.strip() for item in text.split(",")]
    cleaned = [_text(definition, item) for item in items if item]
    return tuple(dict.fromkeys(cleaned))


def accept(definition: Definition, value: object, options: Sequence[str] | None = None) -> Value:
    """The value of what the API was sent: the JSON type of the kind, or its text form."""
    if value is None:
        if definition.optional:
            return None
        raise Refused(Code.EMPTY)
    kind = definition.kind
    if isinstance(value, bool):
        if kind is Kind.SWITCH:
            return value
        raise Refused(Code.INVALID)
    if isinstance(value, int) and kind in (Kind.NUMBER, Kind.AMOUNT):
        return parse(definition, str(value), options)
    if isinstance(value, list) and kind is Kind.LIST:
        items = [str(item) for item in value]  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
        if any("," in item for item in items):
            raise Refused(Code.INVALID)
        return parse(definition, ", ".join(items), options)
    if isinstance(value, str):
        return parse(definition, value, options)
    raise Refused(Code.INVALID)


def show(definition: Definition, value: Value) -> str:
    """A value as the text writes it: ``on``/``off``, option keys, a list with commas."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "on" if value else "off"
    if isinstance(value, tuple):
        return ", ".join(value)
    return str(value)


def area_key(name: str, taken: Sequence[str] = ()) -> str:
    """An area's key, where a setting names an area (the file inbox's area): its name in
    lowercase with underscores, made unique."""
    words = re.findall(r"[a-z0-9]+", name.lower())
    base = "_".join(words) or "area"
    if base[0].isdigit():
        base = f"area_{base}"
    found, n = base, 2
    while found in taken:
        found, n = f"{base}_{n}", n + 1
    return found
