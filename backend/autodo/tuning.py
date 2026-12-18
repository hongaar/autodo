"""Tuning how sorting and extracting workloads decide, per area (TUN).

A module whose workload declares a :class:`~autodo.core.tuning.Tunable` registers a
:class:`Sorter` here, which knows its items: what stands for one now, and its request input. This
service keeps the choice settings per area (TUN-018, TUN-020), the examples (TUN-004 to TUN-006)
and guidance lines (TUN-010), and builds a tuned request: examples, the declared stops' sentences
and the chosen options' sentences (TUN-005, TUN-012).
"""

from __future__ import annotations

from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol

from autodo.core import tuning as tu
from autodo.core.llm.workloads import Workload
from autodo.core.scopes.context import tokens
from autodo.ports.store import Attribution
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.scopes import Rule

DEFAULT, HERE = "default", "here"


@dataclass(frozen=True, slots=True)
class Entry:
    """One entry an extraction made for an item, with its state (``open``, ``done`` or
    ``dismissed``) and whether it stands as what the user wanted (TUN-019)."""

    title: str
    state: str
    stands: bool = True


@dataclass(frozen=True, slots=True)
class Sorted:
    """What stands for an item a workload handled."""

    item_id: int
    title: str
    value: str | None
    reason: str | None
    answered: str | None = None
    """The answer a fallback replaced (TUN-003)."""
    entries: tuple[Entry, ...] = ()
    """For an extraction: every entry it made for the item."""


class Sorter(Protocol):
    def request(self, item_id: int) -> tuple[int, dict[str, Any]] | None:
        """The item's scope and its request input without examples and guidance."""
        ...

    def sorted(self, item_id: int) -> Sorted | None:
        """What stands for the item now."""
        ...


@dataclass(frozen=True, slots=True)
class ChoiceSetting:
    key: str
    name: str
    option: str
    origin: str
    """``default`` or ``here`` (TUN-020)."""
    choice: tu.Choice


class TuningService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.sorters: dict[str, Sorter] = {}

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _at(self, actor: str) -> Attribution:
        return Attribution(actor, self.instance.instance_id, self.instance.clock())

    def register(self, workload: str, sorter: Sorter) -> None:
        self.sorters[workload] = sorter

    # ── workloads (TUN-001) ─────────────────────────────────────────────────
    def workloads(self) -> list[Workload]:
        """The workloads that declare tuning, in name order."""
        return [w for w in self.instance.llm.registry.all() if w.tuning is not None]

    def workload(self, name: str) -> tuple[Workload, tu.Tunable]:
        found = self.instance.llm.registry.get(name)
        if found is None or found.tuning is None:
            raise ActionRefused(f"{name} can't be tuned")
        return found, found.tuning

    # ── choices (TUN-018, TUN-020) ──────────────────────────────────────────
    def choice_settings(self, scope_id: int, workload: str) -> list[ChoiceSetting]:
        """Each choice's option for the area: its own, else the default (TUN-020)."""
        _, tunable = self.workload(workload)
        with self._session() as session:
            own = session.tuning_options(workload)
        found: list[ChoiceSetting] = []
        for choice in tunable.choices:
            option, origin = choice.default, DEFAULT
            set_here = own.get((scope_id, choice.key))
            if set_here is not None and choice.option(set_here) is not None:
                option, origin = set_here, HERE
            found.append(ChoiceSetting(choice.key, choice.name, option, origin, choice))
        return found

    def options(self, scope_id: int, workload: str) -> dict[str, str]:
        return {c.key: c.option for c in self.choice_settings(scope_id, workload)}

    def set_option(self, by: str, scope_id: int, workload: str, key: str, option: str) -> None:
        """Set a scope's own option of a choice, or clear it with an empty ``option``; audited
        with its old and new option (TUN-020)."""
        _, tunable = self.workload(workload)
        choice = tunable.choice(key)
        if choice is None:
            raise ActionRefused(f"{workload} has no setting {key}")
        if option and choice.option(option) is None:
            raise ActionRefused(f"{choice.name} has no option {option}")
        found = self.instance.scopes.scope(scope_id)
        with self._session() as session:
            own = session.tuning_options(workload).get((scope_id, key))
        if own == (option or None):
            return
        before = self.options(scope_id, workload)[key]
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_tuning_option(scope_id, workload, key, option or None, at)
        after = self.options(scope_id, workload)[key]
        with self._session() as session:
            session.add_event(
                at,
                "tuning",
                "tuning.set" if option else "tuning.default",
                {
                    "workload": workload,
                    "key": key,
                    "area": found.name,
                    "old": before,
                    "new": after,
                },
                found.name,
            )

    # ── examples (TUN-004 to TUN-006) ───────────────────────────────────────
    def remember(
        self,
        actor: str,
        scope_id: int,
        workload: str,
        item_id: int,
        data: Mapping[str, Any],
        value: str,
    ) -> int:
        """Store the example of an item's corrected or approved value (TUN-004)."""
        _, tunable = self.workload(workload)
        sender = tu.sender_of(tunable, data)
        with self._session() as session:
            return session.remember_example(
                scope_id,
                workload,
                item_id,
                tu.address(sender) if sender else "",
                tu.domain(sender) if sender else "",
                tu.example_fields(tunable, data),
                value,
                self._at(actor),
            )

    def examples(self, scope_id: int, workload: str | None = None) -> list[tu.Example]:
        """A scope's own examples, newest first (TUN-006)."""
        with self._session() as session:
            return session.examples([scope_id], workload)

    def example(self, example_id: int) -> tu.Example:
        """An example that is not forgotten."""
        with self._session() as session:
            found = session.get_example(example_id)
        if found is None:
            raise ActionRefused("there is no such example")
        return found

    def forget(self, by: str, example_id: int) -> None:
        """Forget an example: no later request carries it; audited (TUN-006)."""
        found = self.example(example_id)
        self._audit(by, found, "tuning.example_forgotten")
        with self._session() as session:
            session.forget_example(example_id, self._at(f"user:{by}"))

    def bring_back(self, by: str, example_id: int) -> None:
        """Undo forgetting an example; audited (TUN-006)."""
        with self._session() as session:
            found = session.get_example(example_id, forgotten=True)
        if found is None:
            raise ActionRefused("there is no such example")
        with self._session() as session:
            session.bring_back_example(example_id)
        self._audit(by, found, "tuning.example_back")

    def _audit(self, by: str, found: tu.Example, kind: str) -> None:
        scope = self.instance.scopes.scope(found.scope_id)
        at = self._at(f"user:{by}")
        shown = ", ".join(v for v in found.fields.values() if v)
        with self._session() as session:
            session.add_event(
                at,
                "tuning",
                kind,
                {
                    "example": shown,
                    "value": found.value,
                    "workload": found.workload,
                    "area": scope.name,
                },
                scope.name,
            )

    # ── requests (TUN-005, TUN-012, TUN-003) ────────────────────────────────
    def request(
        self,
        workload: str,
        scope_id: int,
        data: Mapping[str, Any],
    ) -> dict[str, Any]:
        """``data`` with the examples it carries and the stops' and options' sentences."""
        declared, tunable = self.workload(workload)
        chosen_options = self.options(scope_id, workload)
        with self._session() as session:
            every = session.examples([scope_id], workload)
        sender = tu.sender_of(tunable, data)
        chosen = tu.choose(every, sender, self.instance.clock())
        used = tokens(str(data.get("scope_context", "")))
        fitted = tu.fit(chosen, tunable.field, max(0, declared.context_tokens - used))
        guidance = tu.sentences(tunable, self.instance.language(), chosen_options)
        found = dict(data)
        if fitted:
            found["examples"] = [e.line(tunable.field) for e in fitted]
        found["guidance"] = guidance
        return found

    def settle(
        self, workload: str, value: str, confidence_pm: int, threshold_pm: int
    ) -> tu.Settled:
        _, tunable = self.workload(workload)
        return tu.settle(tunable, value, confidence_pm, threshold_pm, self.instance.language())

    # ── what stands for an item (TUN-004, TUN-019) ──────────────────────────
    def sorter(self, workload: str) -> Sorter:
        self.workload(workload)
        self.instance.assistant  # noqa: B018 - building it registers the modules' sorters
        found = self.sorters.get(workload)
        if found is None:
            raise ActionRefused(f"{workload} has no items to tune with")
        return found

    def relearn(self, actor: str, workload: str, item_id: int) -> None:
        """Store the example of what stands for an item now, after a correction made elsewhere
        (TUN-004, TUN-019)."""
        sorter = self.sorter(workload)
        found = sorter.request(item_id)
        current = sorter.sorted(item_id)
        if found is None or current is None or current.value is None:
            return
        scope_id, data = found
        self.remember(actor, scope_id, workload, item_id, data, current.value)

    def example_of(self, workload: str, item_id: int) -> tu.Example | None:
        """The example stored for an item, if it is not forgotten."""
        with self._session() as session:
            scope_id = self.instance.scopes.item(item_id).scope_id
            found = session.examples([scope_id], workload)
        return next((e for e in found if e.item_id == item_id), None)

    # ── guidance lines (TUN-010) ────────────────────────────────────────────
    def lines(self, scope_id: int, workload: str) -> list[Rule]:
        with self._session() as session:
            return [r for r in session.rules([scope_id]) if r.workload == workload]

    def add_line(self, by: str, scope_id: int, workload: str, text: str) -> int:
        self.workload(workload)
        return self.instance.scopes.add_rule(by, scope_id, text, workload)
