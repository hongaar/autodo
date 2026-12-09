"""Tuning how sorting workloads decide, per area (TUN, change ``tuning``).

A module whose workload declares a :class:`~autodo.core.tuning.Tunable` registers a
:class:`Sorter` here, which knows its items: the recent ones, how to correct one, and the request
input of one. This service keeps the settings (TUN-002), the examples (TUN-004 to TUN-006), the
labelling list (TUN-007), guidance lines (TUN-010), choice settings (TUN-014) and previews (TUN-008,
TUN-013, TUN-016). An extraction's sorter is also an :class:`Extractor` (TUN-015).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

from autodo.core import tuning as tu
from autodo.core.llm.router import Answered, GatewayError
from autodo.core.llm.workloads import PER_MILLE, Workload
from autodo.core.scopes import tree
from autodo.core.scopes.context import tokens
from autodo.ports.llm import CLOUD_CLASSES
from autodo.ports.store import Attribution
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.ports.scopes import Rule

DEFAULT, HERE = "default", "here"
PREVIEW_ACTOR = "preview"
KEEP_PREVIEW_S = 24 * 3600


DISMISSED, DONE = "dismissed", "done"


@dataclass(frozen=True, slots=True)
class Entry:
    """One entry an extraction made for an item, with its state (``open``, ``done`` or
    ``dismissed``) and whether it stands as what the user wanted (TUN-015)."""

    title: str
    state: str
    stands: bool = True


@dataclass(frozen=True, slots=True)
class Sorted:
    """An item a workload sorted, as the labelling list and the preview see it."""

    item_id: int
    title: str
    value: str | None
    reason: str | None
    answered: str | None = None
    """The answer a fallback replaced (TUN-003)."""
    entries: tuple[Entry, ...] = ()
    """For an extraction: every entry it made for the item."""


class Sorter(Protocol):
    def recent(self, scope_id: int, limit: int) -> list[Sorted]:
        """The scope's most recently sorted items, newest first."""
        ...

    def correct(self, by: str, item_id: int, value: str) -> None:
        """Correct an item's value the workload's own way, which stores an example (TUN-004)."""
        ...

    def request(self, item_id: int) -> tuple[int, dict[str, Any]] | None:
        """The item's scope and its request input without examples and guidance."""
        ...

    def sorted(self, item_id: int) -> Sorted | None:
        """The item as the labelling list shows it."""
        ...


@runtime_checkable
class Extractor(Sorter, Protocol):
    """The sorter of an extraction, which also knows what its choices do (TUN-015, TUN-016)."""

    def asks(self, options: Mapping[str, str]) -> bool:
        """Whether a request is made at all with these options."""
        ...

    def kept(self, output: Mapping[str, Any], options: Mapping[str, str]) -> list[str]:
        """The entries of an answer that are kept with these options."""
        ...


@dataclass(frozen=True, slots=True)
class Setting:
    value: str
    name: str
    stop: tu.Stop
    origin: str
    """``default``, ``here`` or the name of the ancestor that sets it."""
    fallback: str


@dataclass(frozen=True, slots=True)
class ChoiceSetting:
    key: str
    name: str
    option: str
    origin: str
    choice: tu.Choice


@dataclass
class PreviewRow:
    item_id: int
    title: str
    before: str | None
    after: str | None
    reason: str | None = None
    entries: tuple[Entry, ...] = ()
    """For an extraction: the entries the item has now."""
    kept: tuple[str, ...] | None = None
    """For an extraction: the entries the preview would make, if it got an answer."""


@dataclass
class Preview:
    """One preview run, kept in memory for the page (TUN-008)."""

    id: str
    scope_id: int
    workload: str
    stops: dict[str, tu.Stop]
    total: int
    options: dict[str, str] = field(default_factory=dict[str, str])
    extraction: bool = False
    rows: list[PreviewRow] = field(default_factory=list[PreviewRow])
    done: bool = False
    cancelled: bool = False
    error: str | None = None
    finished_at: float = 0.0

    def counts(self) -> tuple[dict[str, int], dict[str, int]]:
        return tu.counts(r.before for r in self.rows), tu.counts(r.after for r in self.rows)

    @property
    def changed(self) -> list[PreviewRow]:
        return [r for r in self.rows if r.before != r.after]

    def entry_counts(self) -> tuple[int, int]:
        """An extraction's entries now and with the preview (TUN-016)."""
        return (
            sum(len(r.entries) for r in self.rows),
            sum(len(r.kept) for r in self.rows if r.kept is not None),
        )

    def gone(self, state: str) -> tuple[int, int]:
        """How many entries in ``state`` belong to items that would get none, of how many."""
        total = sum(1 for r in self.rows for e in r.entries if e.state == state)
        found = sum(1 for r in self.rows if r.kept == () for e in r.entries if e.state == state)
        return found, total


class TuningService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.sorters: dict[str, Sorter] = {}
        self._previews: dict[str, Preview] = {}
        self._lock = threading.Lock()
        self._count = 0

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

    # ── settings (TUN-002) ──────────────────────────────────────────────────
    def settings(self, scope_id: int, workload: str) -> list[Setting]:
        _, tunable = self.workload(workload)
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        with self._session() as session:
            own = session.tuning_stops(workload)
            parent_of = tree.parents(session.list_scopes())
        path = tree.path(scope_id, parent_of)
        found: list[Setting] = []
        for slider in tunable.sliders:
            stop, origin = slider.default, DEFAULT
            for current in reversed(path):
                set_here = own.get((current, slider.value))
                if set_here is not None:
                    stop = tu.Stop(set_here)
                    origin = HERE if current == scope_id else names.get(current, "?")
                    break
            name = tunable.names.get(slider.value, slider.value)
            found.append(Setting(slider.value, name, stop, origin, slider.fallback))
        return found

    def stops(self, scope_id: int, workload: str) -> dict[str, tu.Stop]:
        return {s.value: s.stop for s in self.settings(scope_id, workload)}

    # ── choices (TUN-014) ───────────────────────────────────────────────────
    def choice_settings(self, scope_id: int, workload: str) -> list[ChoiceSetting]:
        """Each choice's option for the scope: its own, else the nearest ancestor's, else the
        default, with where it comes from (TUN-014, TUN-002)."""
        _, tunable = self.workload(workload)
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        with self._session() as session:
            own = session.tuning_stops(workload)
            parent_of = tree.parents(session.list_scopes())
        path = tree.path(scope_id, parent_of)
        found: list[ChoiceSetting] = []
        for choice in tunable.choices:
            option, origin = choice.default, DEFAULT
            for current in reversed(path):
                set_here = own.get((current, choice.key))
                if set_here is not None and choice.option(set_here) is not None:
                    option = set_here
                    origin = HERE if current == scope_id else names.get(current, "?")
                    break
            found.append(ChoiceSetting(choice.key, choice.name, option, origin, choice))
        return found

    def options(self, scope_id: int, workload: str) -> dict[str, str]:
        return {c.key: c.option for c in self.choice_settings(scope_id, workload)}

    def set_option(self, by: str, scope_id: int, workload: str, key: str, option: str) -> None:
        """Set a scope's own option of a choice, or clear it with an empty ``option``; audited
        with its old and new option (TUN-014)."""
        _, tunable = self.workload(workload)
        choice = tunable.choice(key)
        if choice is None:
            raise ActionRefused(f"{workload} has no setting {key}")
        if option and choice.option(option) is None:
            raise ActionRefused(f"{choice.name} has no option {option}")
        found = self.instance.scopes.scope(scope_id)
        with self._session() as session:
            own = session.tuning_stops(workload).get((scope_id, key))
        if own == (option or None):
            return
        before = self.options(scope_id, workload)[key]
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_tuning_stop(scope_id, workload, key, option or None, at)
        after = self.options(scope_id, workload)[key]

        def name(value: str) -> str:
            chosen = choice.option(value)
            return chosen.name if chosen is not None else value

        with self._session() as session:
            session.add_event(
                at,
                "tuning",
                f"{by} set {choice.name} of {workload} in {found.name} from {name(before)} to "
                f"{name(after)}" + ("" if option else " (inherited)"),
                found.name,
            )

    def set_stop(self, by: str, scope_id: int, workload: str, value: str, stop: str) -> None:
        """Set a scope's own stop, or clear it with an empty ``stop``; audited (TUN-002)."""
        _, tunable = self.workload(workload)
        if tunable.slider(value) is None:
            raise ActionRefused(f"{value} has no slider")
        chosen = tu.Stop(stop) if stop else None
        if stop and stop not in tu.STOPS:
            raise ActionRefused(f"there is no stop {stop}")
        found = self.instance.scopes.scope(scope_id)
        before = {s.value: s for s in self.settings(scope_id, workload)}[value]
        with self._session() as session:
            own = session.tuning_stops(workload).get((scope_id, value))
        if own == (chosen.value if chosen else None):
            return
        at = self._at(f"user:{by}")
        with self._session() as session:
            session.set_tuning_stop(scope_id, workload, value, chosen.value if chosen else None, at)
        after = {s.value: s for s in self.settings(scope_id, workload)}[value]
        with self._session() as session:
            session.add_event(
                at,
                "tuning",
                f"{by} set {value} of {workload} in {found.name} from {before.stop.title()} to "
                f"{after.stop.title()}" + ("" if chosen else " (inherited)"),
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

    def forget(self, by: str, example_id: int) -> None:
        with self._session() as session:
            found = session.get_example(example_id)
        if found is None:
            raise ActionRefused("there is no such example")
        scope = self.instance.scopes.scope(found.scope_id)
        at = self._at(f"user:{by}")
        shown = ", ".join(v for v in found.fields.values() if v)
        with self._session() as session:
            session.forget_example(example_id, at)
            session.add_event(
                at,
                "tuning",
                f"{by} forgot the example “{shown}” ({found.value}) of {found.workload} in "
                f"{scope.name}",
                scope.name,
            )

    # ── requests (TUN-005, TUN-012, TUN-003) ────────────────────────────────
    def request(
        self,
        workload: str,
        scope_id: int,
        data: Mapping[str, Any],
        stops: Mapping[str, tu.Stop] | None = None,
        options: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """``data`` with the examples it carries and the stops' and options' sentences."""
        declared, tunable = self.workload(workload)
        chosen_stops = self.stops(scope_id, workload) if stops is None else stops
        chosen_options = self.options(scope_id, workload) if options is None else options
        with self._session() as session:
            every = session.examples(self.instance.scopes.path(scope_id), workload)
        sender = tu.sender_of(tunable, data)
        chosen = tu.choose(every, sender, self.instance.clock())
        used = tokens(str(data.get("scope_context", "")))
        fitted = tu.fit(chosen, tunable.field, max(0, declared.context_tokens - used))
        guidance = tu.sentences(tunable, chosen_stops, self.instance.language(), chosen_options)
        found = dict(data)
        if fitted:
            found["examples"] = [e.line(tunable.field) for e in fitted]
        found["guidance"] = guidance
        return found

    def settle(
        self,
        workload: str,
        scope_id: int,
        value: str,
        confidence_pm: int,
        threshold_pm: int,
        stops: Mapping[str, tu.Stop] | None = None,
    ) -> tu.Settled:
        _, tunable = self.workload(workload)
        chosen = self.stops(scope_id, workload) if stops is None else stops
        return tu.settle(tunable, chosen, value, confidence_pm, threshold_pm)

    # ── labelling (TUN-007) ─────────────────────────────────────────────────
    def sorter(self, workload: str) -> Sorter:
        self.workload(workload)
        self.instance.assistant  # noqa: B018 - building it registers the modules' sorters
        found = self.sorters.get(workload)
        if found is None:
            raise ActionRefused(f"{workload} has no items to tune with")
        return found

    def recent(self, scope_id: int, workload: str, limit: int = tu.LABEL_LIST) -> list[Sorted]:
        return self.sorter(workload).recent(scope_id, limit)

    def right(self, by: str, workload: str, item_id: int) -> None:
        """``Right``: the item's current value becomes an example, without feedback (TUN-007)."""
        sorter = self.sorter(workload)
        found = sorter.request(item_id)
        current = sorter.sorted(item_id)
        if found is None or current is None or current.value is None:
            raise ActionRefused("this item has no value to approve")
        scope_id, data = found
        self.remember(f"user:{by}", scope_id, workload, item_id, data, current.value)

    def change(self, by: str, workload: str, item_id: int, value: str) -> None:
        """Another value, or ``None needed`` for an extraction (TUN-007, TUN-015)."""
        _, tunable = self.workload(workload)
        if tunable.extraction:
            if value != tu.NONE:
                raise ActionRefused(f"{value} is not a choice for {workload}")
        elif value not in tunable.names:
            raise ActionRefused(f"{value} is not a value of {workload}")
        self.sorter(workload).correct(by, item_id, value)

    def relearn(self, actor: str, workload: str, item_id: int) -> None:
        """Store the example of what stands for an item now, after a correction made elsewhere
        (TUN-004, TUN-015)."""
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

    # ── preview (TUN-008, TUN-013) ──────────────────────────────────────────
    def plan(
        self, scope_id: int, workload: str, size: int, options: Mapping[str, str] | None = None
    ) -> tuple[int, bool]:
        """How many calls a preview makes, and whether a cloud model may receive them."""
        declared, tunable = self.workload(workload)
        if size not in tu.PREVIEW_SIZES:
            sizes = " or ".join(map(str, tu.PREVIEW_SIZES))
            raise ActionRefused(f"a preview covers {sizes} items")
        calls = len(self.recent(scope_id, workload, size))
        sorter = self.sorter(workload)
        draft = tunable.options({**self.options(scope_id, workload), **(options or {})})
        if isinstance(sorter, Extractor) and not sorter.asks(draft):
            calls = 0
        policy = self.instance.llm.gateway.policy(declared)
        return calls, any(c in CLOUD_CLASSES for c in policy.classes)

    def start_preview(
        self,
        by: str,
        scope_id: int,
        workload: str,
        stops: Mapping[str, str],
        size: int,
        run: Callable[[Callable[[], None]], None] | None = None,
        options: Mapping[str, str] | None = None,
    ) -> Preview:
        """Start a preview in the background; ``run`` runs the work (a thread by default)."""
        _, tunable = self.workload(workload)
        draft = self.stops(scope_id, workload)
        for value, stop in stops.items():
            if tunable.slider(value) is not None and stop in tu.STOPS:
                draft[value] = tu.Stop(stop)
        chosen = tunable.options({**self.options(scope_id, workload), **(options or {})})
        items = self.recent(scope_id, workload, size)
        with self._lock:
            self._forget()
            self._count += 1
            preview = Preview(
                f"p{self._count}",
                scope_id,
                workload,
                draft,
                len(items),
                chosen,
                tunable.extraction,
            )
            self._previews[preview.id] = preview

        def work() -> None:
            try:
                self._run(by, preview, items)
            except Exception as exc:  # a failing preview must not end the page's polling
                preview.error = str(exc)
            preview.done = True
            preview.finished_at = time.monotonic()

        if run is None:
            threading.Thread(target=work, name=f"tuning-{preview.id}", daemon=True).start()
        else:
            run(work)
        return preview

    def _run(self, by: str, preview: Preview, items: list[Sorted]) -> None:
        sorter = self.sorter(preview.workload)
        if isinstance(sorter, Extractor):
            self._run_extraction(by, preview, items, sorter)
            return
        declared, _ = self.workload(preview.workload)
        gateway = self.instance.llm.gateway
        threshold = gateway.policy(declared).threshold_pm
        for found in items:
            if preview.cancelled:
                return
            asked = sorter.request(found.item_id)
            if asked is None:
                continue
            scope_id, data = asked
            payload = self.request(preview.workload, scope_id, data, preview.stops, preview.options)
            after: str | None = None
            reason: str | None = None
            try:
                outcome = gateway.call(
                    preview.workload,
                    payload,
                    f"{PREVIEW_ACTOR}:user:{by}",
                    judge=False,
                    scope=scope_id,
                )
            except GatewayError as exc:
                outcome, reason = None, exc.kind
            if isinstance(outcome, Answered):
                value = (
                    str(outcome.output.get(declared.tuning.field, "")) if declared.tuning else ""
                )
                confidence = round(float(outcome.output.get("confidence", 0)) * PER_MILLE)
                if declared.tuning is None or value not in declared.tuning.names:
                    reason = "invalid answer"
                elif confidence < threshold:
                    reason = "low confidence"
                else:
                    settled = tu.settle(
                        declared.tuning, preview.stops, value, confidence, threshold
                    )
                    after, reason = settled.value, settled.reason
            elif outcome is not None:
                reason = outcome.reason
            preview.rows.append(PreviewRow(found.item_id, found.title, found.value, after, reason))

    def _run_extraction(
        self, by: str, preview: Preview, items: list[Sorted], sorter: Extractor
    ) -> None:
        """What an extraction would make for each item with the draft options (TUN-016)."""
        declared, _ = self.workload(preview.workload)
        gateway = self.instance.llm.gateway
        threshold = gateway.policy(declared).threshold_pm
        asks = sorter.asks(preview.options)
        for found in items:
            if preview.cancelled:
                return
            asked = sorter.request(found.item_id)
            if asked is None:
                continue
            scope_id, data = asked
            kept: tuple[str, ...] | None = ()
            reason: str | None = None
            if asks:
                payload = self.request(
                    preview.workload, scope_id, data, preview.stops, preview.options
                )
                try:
                    outcome = gateway.call(
                        preview.workload,
                        payload,
                        f"{PREVIEW_ACTOR}:user:{by}",
                        judge=False,
                        scope=scope_id,
                    )
                except GatewayError as exc:
                    outcome, reason = None, exc.kind
                if isinstance(outcome, Answered):
                    confidence = round(float(outcome.output.get("confidence", 0)) * PER_MILLE)
                    kept = tuple(sorter.kept(outcome.output, preview.options))
                    if confidence < threshold:
                        reason = "low confidence"
                    else:
                        reason = str(outcome.output.get("reason", "")).strip() or None
                else:
                    kept = None
                    if outcome is not None:
                        reason = outcome.reason
            after = tu.joined(kept) if kept is not None else None
            before = tu.joined([e.title for e in found.entries])
            preview.rows.append(
                PreviewRow(found.item_id, found.title, before, after, reason, found.entries, kept)
            )

    def preview(self, preview_id: str) -> Preview | None:
        with self._lock:
            return self._previews.get(preview_id)

    def cancel(self, preview_id: str) -> None:
        found = self.preview(preview_id)
        if found is not None:
            found.cancelled = True

    def _forget(self) -> None:
        now = time.monotonic()
        for key, found in list(self._previews.items()):
            if found.done and now - found.finished_at > KEEP_PREVIEW_S:
                del self._previews[key]
