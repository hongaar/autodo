"""Where settings keep their values. The store hides the difference (design: core registry,
adapter backings). Values are stored only when they differ from the default."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from autodo.adapters.state import InstanceSettings
from autodo.core.settings import Definition, Kind, Refused, Value, parse, show

if TYPE_CHECKING:
    from autodo.settings import Ctx


def decode(definition: Definition, raw: str | None) -> Value:
    """A stored text as a value; ``None`` (the default) for nothing or something unreadable."""
    if raw is None or (raw == "" and not definition.optional):
        return None
    if definition.kind is Kind.CHOICE and not definition.options:
        return raw  # dynamic options (an AI model, LLM-020): checked when set, not when read
    try:
        return parse(definition, raw)
    except Refused:
        return None


@dataclass(frozen=True)
class Stored:
    """A row of the database's ``setting`` table, under ``name`` (the key it had before the store),
    or the setting's own key. ``after`` runs after a write, for what a change also clears."""

    name: str | None = None
    after: Callable[[Ctx, Value], None] | None = field(default=None, compare=False)

    def read(self, definition: Definition, ctx: Ctx) -> Value:
        return decode(definition, ctx.session.get_setting(self.name or definition.key))

    def write(self, definition: Definition, ctx: Ctx, value: Value) -> None:
        name = self.name or definition.key
        if value is None:
            ctx.session.delete_setting(name)
        else:
            ctx.session.set_setting(name, show(definition, value), ctx.at)
        if self.after is not None:
            self.after(ctx, value)


@dataclass(frozen=True)
class Mine:
    """A user's own value, in ``user_setting`` (SET-005)."""

    def read(self, definition: Definition, ctx: Ctx) -> Value:
        return decode(definition, ctx.session.get_user_setting(ctx.user, definition.key))

    def write(self, definition: Definition, ctx: Ctx, value: Value) -> None:
        if value is None:
            ctx.session.delete_user_setting(ctx.user, definition.key)
        else:
            ctx.session.set_user_setting(ctx.user, definition.key, show(definition, value), ctx.at)


@dataclass(frozen=True)
class InFile:
    """A field of ``/state/instance.json``, readable before login (LAN, host names, language).
    Not set means the field holds the default."""

    get: Callable[[InstanceSettings], Value] = field(compare=False)
    put: Callable[[InstanceSettings, Value], InstanceSettings] = field(compare=False)

    def read(self, definition: Definition, ctx: Ctx) -> Value:
        current = ctx.file.current
        return None if current is None else self.get(current)

    def write(self, definition: Definition, ctx: Ctx, value: Value) -> None:
        chosen = definition.default if value is None else value
        ctx.file.put(self.put(ctx.file.get(), chosen))


@dataclass(frozen=True)
class Custom:
    """A value kept with its thing (the instance name, a user's theme, an area's paper)."""

    get: Callable[[Definition, Ctx], Value] = field(compare=False)
    put: Callable[[Definition, Ctx, Value], None] = field(compare=False)

    def read(self, definition: Definition, ctx: Ctx) -> Value:
        return self.get(definition, ctx)

    def write(self, definition: Definition, ctx: Ctx, value: Value) -> None:
        self.put(definition, ctx, value)
