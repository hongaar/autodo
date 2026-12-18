"""The settings store (platform/settings-store, SET-001 to SET-010).

One way to read, validate, set, reset and audit every setting, whatever keeps its value. Each
module of this package (other than this one and ``backings``) contributes ``SETTINGS``: a list of
``Entry``, a definition with its backing. Modules are found by folder, so a slice adds a setting
without editing a shared list. The views and the text show the groups in the order of
``autodo.core.settings.GROUPS``, then in the order the entries were registered.
"""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import cache
from typing import TYPE_CHECKING, Protocol

from autodo.adapters.state import InstanceSettings, save_settings
from autodo.core.settings import (
    GROUPS,
    Code,
    Definition,
    Refused,
    Value,
    accept,
    area_key,
    show,
)
from autodo.core.settings import text as settings_text
from autodo.ports.store import Attribution

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.scopes import Scope as Area

REVISION = "settings.revision"
"""The counter raised by every change of any setting (SET-009)."""


class FileState:
    """``/state/instance.json`` while a change is made: written once, at the end."""

    def __init__(self, current: InstanceSettings | None) -> None:
        self.current = current
        self.dirty = False

    def get(self) -> InstanceSettings:
        if self.current is None:
            raise Refused(Code.INVALID)
        return self.current

    def put(self, new: InstanceSettings) -> None:
        if new != self.current:
            self.current = new
            self.dirty = True


@dataclass
class Ctx:
    """What a backing reads and writes with: one database session, the instance file, the user
    whose settings these are, and the areas."""

    instance: Instance
    session: SqliteSession
    file: FileState
    user: str
    at: Attribution
    areas: Sequence[Area]

    def area_keys(self) -> dict[int, str]:
        return area_keys(self.areas)


class Backing(Protocol):
    """Where a setting's value is kept. ``read`` gives ``None`` for not set, the default;
    ``write`` with ``None`` makes it the default again."""

    def read(self, definition: Definition, ctx: Ctx) -> Value: ...
    def write(self, definition: Definition, ctx: Ctx, value: Value) -> None: ...


@dataclass(frozen=True)
class Entry:
    definition: Definition
    backing: Backing
    options: Callable[[Ctx], tuple[str, ...]] | None = field(default=None, compare=False)
    """A choice's options when they are data (the areas)."""
    default: Callable[[Ctx], Value] | None = field(default=None, compare=False)
    """A default that depends on the user (what I call you)."""


@dataclass(frozen=True)
class Current:
    """A setting as a user sees it now."""

    definition: Definition
    value: Value
    default: Value
    options: tuple[str, ...]
    backing: Backing

    @property
    def changed(self) -> bool:
        return self.value != self.default


class UnknownKey(Exception):
    def __init__(self, key: str) -> None:
        super().__init__(key)
        self.key = key


class Kept(Exception):
    """A refused value: the refusal and the value that was kept (SET-012)."""

    def __init__(self, refused: Refused, kept: Value) -> None:
        super().__init__(refused.code.value)
        self.refused = refused
        self.kept = kept


class Stale(Exception):
    """A text saved from an older revision than the store's (SET-009.c)."""


class WrongLines(Exception):
    def __init__(self, problems: list[settings_text.Problem]) -> None:
        super().__init__(f"{len(problems)} wrong lines")
        self.problems = problems


def area_keys(areas: Sequence[Area]) -> dict[int, str]:
    """Each area's key, in the order of the areas: its name, made unique."""
    keys: dict[int, str] = {}
    for area in areas:
        keys[area.id] = area_key(area.name, list(keys.values()))
    return keys


@cache
def registered() -> tuple[Entry, ...]:
    """Every entry of every module of this package, groups in order (SET-001)."""
    found: list[Entry] = []
    for module in pkgutil.iter_modules(__path__):
        if module.name.startswith("_") or module.name == "backings":
            continue
        loaded = importlib.import_module(f"{__name__}.{module.name}")
        found.extend(getattr(loaded, "SETTINGS", ()))
    order = {group: n for n, group in enumerate(GROUPS)}
    return tuple(sorted(found, key=lambda e: order.get(e.definition.group, len(GROUPS))))


def _refused_line(text: str, refused: Refused) -> settings_text.Problem:
    """The line of a change that a backing refused (WEB-006.b), as a wrong line of the text."""
    number = next(
        (
            n
            for n, line in enumerate(text.splitlines(), 1)
            if refused.key and line.strip().startswith(refused.key)
        ),
        1,
    )
    return settings_text.Problem(number, refused.code.value, refused.key)


def _shown(definition: Definition, value: Value) -> str:
    return show(definition, value) or "none"


class SettingStore:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    # ── reading ─────────────────────────────────────────────────────────────
    @contextmanager
    def _ctx(self, user: str, actor: str) -> Generator[Ctx]:
        areas = self.instance.scopes.areas()
        with self.instance.store.session() as session:
            file = FileState(self.instance.settings if self.instance.claimed() else None)
            ctx = Ctx(self.instance, session, file, user, self.instance.attribution(actor), areas)
            yield ctx
            if file.dirty and file.current is not None:
                save_settings(self.instance.paths, file.current)
                self.instance.reload_settings(file.current)

    def _current(self, ctx: Ctx) -> list[Current]:
        return [self._one(entry, entry.definition, ctx) for entry in registered()]

    @staticmethod
    def _one(entry: Entry, definition: Definition, ctx: Ctx) -> Current:
        default = entry.default(ctx) if entry.default is not None else definition.default
        options = entry.options(ctx) if entry.options is not None else definition.options
        stored = entry.backing.read(definition, ctx)
        value = default if stored is None else stored
        return Current(definition, value, default, options, entry.backing)

    def listing(self, user: str) -> list[Current]:
        """Every setting with its value for ``user`` (SET-001.b, SET-005)."""
        with self._ctx(user, f"user:{user}") as ctx:
            return self._current(ctx)

    def get(self, user: str, key: str) -> Value:
        for current in self.listing(user):
            if current.definition.key == key:
                return current.value
        raise UnknownKey(key)

    def revision(self) -> int:
        with self.instance.store.session() as session:
            raw = session.get_setting(REVISION)
        return int(raw) if raw and raw.isdigit() else 0

    # ── changing ────────────────────────────────────────────────────────────
    @contextmanager
    def _changing(self, by: str) -> Generator[Ctx]:
        """One change at a time on this instance, in one transaction."""
        with self.instance.lock, self._ctx(by, f"user:{by}") as ctx:
            yield ctx

    def _apply(self, ctx: Ctx, changes: dict[str, Value], found: list[Current]) -> int:
        """Write every change in ``ctx``'s one transaction, audit each, raise the revision."""
        index = {c.definition.key: c for c in found}
        done = 0
        for key, value in changes.items():
            current = index[key]
            if value == current.value:
                continue
            stored = None if value == current.default else value
            try:
                current.backing.write(current.definition, ctx, stored)
            except Refused as refused:
                refused.key = key
                raise
            old, new = _shown(current.definition, current.value), _shown(current.definition, value)
            ctx.session.add_event(
                ctx.at, "setting", "setting.changed", {"key": key, "old": old, "new": new}, key
            )
            done += 1
        if done:
            raw = ctx.session.get_setting(REVISION)
            number = int(raw) + 1 if raw and raw.isdigit() else 1
            ctx.session.set_setting(REVISION, str(number), ctx.at)
        return done

    def set(self, by: str, key: str, value: object) -> Current:
        """Set one value as the API sends it; ``Kept`` when it is refused (SET-002, SET-012)."""
        with self._changing(by) as ctx:
            found = self._current(ctx)
            current = next((c for c in found if c.definition.key == key), None)
            if current is None:
                raise UnknownKey(key)
            try:
                new = accept(current.definition, value, current.options)
                # A backing may refuse what it can't do now (WEB-006.b); nothing is written then.
                self._apply(ctx, {key: new}, found)
            except Refused as refused:
                raise Kept(refused, current.value) from None
        return replace(current, value=new)

    def reset(self, by: str, key: str) -> Current:
        with self._changing(by) as ctx:
            found = self._current(ctx)
            current = next((c for c in found if c.definition.key == key), None)
            if current is None:
                raise UnknownKey(key)
            self._apply(ctx, {key: current.default}, found)
        return replace(current, value=current.default)

    # ── the text (SET-007 to SET-009) ───────────────────────────────────────
    @staticmethod
    def _entries(found: list[Current]) -> dict[str, settings_text.Entry]:
        return {
            c.definition.key: settings_text.Entry(c.definition, c.value, c.options) for c in found
        }

    def text(self, user: str) -> tuple[str, int]:
        found = self.listing(user)
        return settings_text.write(list(self._entries(found).values())), self.revision()

    def check(self, user: str, text: str) -> settings_text.Checked:
        """Check a text without storing anything (SET-008.d)."""
        return settings_text.check(text, self._entries(self.listing(user)))

    def save(self, by: str, text: str, revision: int) -> tuple[int, int]:
        """Apply every change of the text, or none (SET-009); the count and the new revision."""
        with self._changing(by) as ctx:
            raw = ctx.session.get_setting(REVISION)
            now = int(raw) if raw and raw.isdigit() else 0
            if revision != now:
                raise Stale
            found = self._current(ctx)
            checked = settings_text.check(text, self._entries(found))
            if checked.problems:
                raise WrongLines(checked.problems)
            try:
                done = self._apply(ctx, checked.changes, found)
            except Refused as refused:
                raise WrongLines([_refused_line(text, refused)]) from None
        return done, now + 1 if done else now
