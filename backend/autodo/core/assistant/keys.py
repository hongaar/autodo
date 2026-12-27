"""Well-known fact keys and their values (SBJ-002, ADR 0011)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

KEY_NAME = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
MONEY = re.compile(r"^([A-Z]{3}) (-?\d+)$")
NOT_SENSITIVE_IDENTIFIER = "identifier"
LABEL_MAX = 60


class ValueType(StrEnum):
    DATE = "date"
    TEXT = "text"
    MONEY = "money"
    IDENTIFIER = "identifier"


class KeyRejected(Exception):
    """A key declaration or a value that breaks SBJ-002. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class FactKey:
    name: str
    value_type: ValueType
    sensitive: bool = False
    """The default sensitivity of facts with this key."""
    identifying: bool = False
    redacted: bool = False
    lead_days: int | None = None
    """The deadline rule: the date is due this many days ahead (TSK-003); ``None`` for none."""
    module: str = "core"
    label: str | None = None
    """A name for people to read, 1 to 60 characters (SBJ-002), used in deadline todos (TSK-004)."""
    dutch: str | None = None
    """The label on a Dutch instance (LNG-016)."""

    @property
    def shown(self) -> str:
        return self.label or self.name

    def named(self, language: str) -> str:
        """The label in ``language``, else the English one, else the key (LNG-016)."""
        return (self.dutch if language == "nl" else None) or self.shown

    @property
    def always_sensitive(self) -> bool:
        return self.value_type is ValueType.IDENTIFIER


def check_key(key: FactKey) -> None:
    if not KEY_NAME.match(key.name):
        raise KeyRejected(f"the key {key.name} needs a lowercase dotted name")
    if key.always_sensitive and not key.sensitive:
        raise KeyRejected(f"the key {key.name} holds identifiers, which are always sensitive")
    labels = [text for text in (key.label, key.dutch) if text is not None]
    if any(not 1 <= len(text.strip()) <= LABEL_MAX for text in labels):
        raise KeyRejected(f"the key {key.name} needs a label of 1 to {LABEL_MAX} characters")
    if key.lead_days is not None and (key.value_type is not ValueType.DATE or key.lead_days < 0):
        raise KeyRejected(f"the key {key.name} has a deadline rule but is not a date")


@dataclass
class KeyRegistry:
    keys: dict[str, FactKey] = field(default_factory=dict[str, FactKey])

    def register(self, key: FactKey) -> None:
        check_key(key)
        if key.name in self.keys:
            raise KeyRejected(f"the key {key.name} is registered twice")
        self.keys[key.name] = key

    def get(self, name: str) -> FactKey | None:
        return self.keys.get(name)

    def all(self) -> list[FactKey]:
        return sorted(self.keys.values(), key=lambda k: k.name)


def parse_value(key: FactKey, raw: str) -> str:
    """The canonical value of ``raw`` for ``key``, or :class:`KeyRejected` (SBJ-002.b)."""
    text = raw.strip()
    match key.value_type:
        case ValueType.DATE:
            try:
                return date.fromisoformat(text).isoformat()
            except ValueError:
                raise KeyRejected("not a date") from None
        case ValueType.MONEY:
            found = MONEY.match(text)
            if found is None:
                raise KeyRejected("not an amount: use a currency and minor units, as EUR 1250")
            return f"{found.group(1)} {int(found.group(2))}"
        case ValueType.TEXT | ValueType.IDENTIFIER:
            if not text:
                raise KeyRejected(f"an empty {key.value_type.value}")
            return text


def normalise(value: str) -> str:
    """The form identifying values are compared in: case, spaces and dashes ignored (SBJ-005)."""
    return re.sub(r"[\s\-]+", "", value).casefold()
