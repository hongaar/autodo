"""A scope's effective context and its budget (SCP-015, MEM-004, design D3).

The text names each scope by id and name as a heading and nowhere else, so two scopes with the
same charter and memory get the same context apart from those (SCP-013.c, P11).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import datetime

CHARS_PER_TOKEN = 4


def tokens(text: str) -> int:
    return math.ceil(len(text) / CHARS_PER_TOKEN)


@dataclass(frozen=True, slots=True)
class Entry:
    """A fact or rule as context sees it. Sensitive facts never get here (MEM-004)."""

    item_id: int
    text: str
    created_at: datetime
    confidence_pm: int = 1000


@dataclass(frozen=True, slots=True)
class ContextScope:
    id: int
    name: str
    charter: str
    rules: tuple[Entry, ...] = ()
    facts: tuple[Entry, ...] = ()
    summary: str = ""
    """The summary in use, shown after the charter (SCP-018)."""
    standby: Standby | None = None
    """A current summary, used only when the items don't all fit (SCP-018)."""


@dataclass(frozen=True, slots=True)
class Standby:
    """A current summary of an area and the items it was made from (MEM-015)."""

    text: str
    item_ids: frozenset[int]


@dataclass(frozen=True, slots=True)
class EffectiveContext:
    scopes: tuple[ContextScope, ...]
    left_out: tuple[Entry, ...] = field(default=())
    budget: int = 0
    summarised: tuple[Entry, ...] = field(default=())
    """The items a summary stands in for (SCP-018)."""

    @property
    def text(self) -> str:
        return render(self.scopes)

    @property
    def tokens(self) -> int:
        return tokens(self.text)

    @property
    def over_budget(self) -> bool:
        return self.tokens > self.budget


def render(scopes: tuple[ContextScope, ...]) -> str:
    parts: list[str] = []
    for s in scopes:
        lines = [f"## Scope {s.id}: {s.name}", f"Charter: {s.charter or '(none)'}"]
        if s.summary:
            lines.append(f"In short: {s.summary}")
        if s.rules:
            lines.append("Rules:")
            lines.extend(f"- {r.text}" for r in s.rules)
        if s.facts:
            lines.append("Facts:")
            lines.extend(f"- {f.text}" for f in s.facts)
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def _drop_order(scopes: tuple[ContextScope, ...]) -> list[tuple[int, Entry]]:
    """Droppable entries, first to go first: low confidence, then old (SCP-015.b)."""
    order: list[tuple[int, Entry]] = []
    for index, s in enumerate(scopes):
        facts = sorted(s.facts, key=lambda f: (f.confidence_pm, f.created_at))
        rules = sorted(s.rules, key=lambda r: r.created_at)
        order.extend((index, e) for e in [*facts, *rules])
    return order


def _stand_in(s: ContextScope) -> tuple[ContextScope, list[Entry]]:
    """``s`` with its summary in place of the items it was made from (SCP-018)."""
    if s.standby is None:
        return s, []
    ids = s.standby.item_ids
    covered = [e for e in (*s.facts, *s.rules) if e.item_id in ids]
    return (
        replace(
            s,
            summary=s.standby.text,
            standby=None,
            facts=tuple(f for f in s.facts if f.item_id not in ids),
            rules=tuple(r for r in s.rules if r.item_id not in ids),
        ),
        covered,
    )


def build(found: list[ContextScope], budget: int) -> EffectiveContext:
    """Fit ``found`` into ``budget`` tokens; charters stay (SCP-015).

    When everything doesn't fit, a current summary stands in for its items (SCP-018). Then the
    weakest items go, and a summary last.
    """
    scopes = tuple(replace(s, standby=None) for s in found)
    covered: list[list[Entry]] = [[] for _ in found]
    if tokens(render(scopes)) > budget:
        stood = [_stand_in(s) for s in found]
        scopes = tuple(s for s, _ in stood)
        covered = [c for _, c in stood]
    left: list[Entry] = []
    for index, entry in _drop_order(scopes):
        if tokens(render(scopes)) <= budget:
            break
        s = scopes[index]
        s = replace(
            s,
            facts=tuple(f for f in s.facts if f.item_id != entry.item_id),
            rules=tuple(r for r in s.rules if r.item_id != entry.item_id),
        )
        scopes = (*scopes[:index], s, *scopes[index + 1 :])
        left.append(entry)
    for index, s in enumerate(scopes):
        if s.summary and tokens(render(scopes)) > budget:
            scopes = (*scopes[:index], replace(s, summary=""), *scopes[index + 1 :])
            left.extend(covered[index])
            covered[index] = []
    summarised = tuple(e for c in covered for e in c)
    return EffectiveContext(scopes, tuple(left), budget, summarised)


def share_budget(needs: dict[int, int], total: int, favoured: int | None = None) -> dict[int, int]:
    """Split ``total`` tokens over scopes that each need ``needs[id]`` (SCP-017).

    A scope that needs less than its share gets what it needs; what it leaves goes to the scopes
    that need more, split evenly, with ``favoured`` (the default area) counting twice.
    """
    weight = {i: 2 if i == favoured else 1 for i in needs}
    shares: dict[int, int] = {}
    pending = set(needs)
    left = total
    while pending:
        whole = sum(weight[i] for i in pending)
        content = {i for i in pending if needs[i] * whole <= left * weight[i]}
        if not content:
            break
        for i in content:
            shares[i] = needs[i]
            left -= needs[i]
        pending -= content
    whole = sum(weight[i] for i in pending)
    for i in pending:
        shares[i] = max(1, left * weight[i] // whole)
    return shares


# ── the subjects a scope administers, for scope.assign (SCP-009) ────────────
@dataclass(frozen=True, slots=True)
class ScopeSubject:
    """A subject as ``scope.assign`` sees it: name, kind and aliases, never its facts."""

    name: str
    kind: str
    created_at: datetime
    aliases: tuple[str, ...] = ()


def render_scope_subjects(subjects: tuple[ScopeSubject, ...]) -> str:
    if not subjects:
        return ""
    lines = ["Subjects:"]
    for s in subjects:
        also = f"; also: {', '.join(s.aliases)}" if s.aliases else ""
        lines.append(f"- {s.name} ({s.kind}{also})")
    return "\n".join(lines)


def fit_scope_subjects(subjects: list[ScopeSubject], budget: int) -> tuple[ScopeSubject, ...]:
    """Fit ``subjects`` into ``budget`` tokens: aliases go first, then the newest subjects."""
    chosen = tuple(sorted(subjects, key=lambda s: s.created_at))

    def over() -> bool:
        return tokens(render_scope_subjects(chosen)) > budget

    for index in reversed(range(len(chosen))):
        if not over():
            break
        if chosen[index].aliases:
            chosen = (*chosen[:index], replace(chosen[index], aliases=()), *chosen[index + 1 :])
    while chosen and over():
        chosen = chosen[:-1]
    return chosen


# ── items and their subjects (SBJ-008, assistant-core design D6) ────────────
@dataclass(frozen=True, slots=True)
class Related:
    """A subject one link away: its name and kind, and the link type."""

    name: str
    kind: str
    link: str


@dataclass(frozen=True, slots=True)
class ContextSubject:
    """A subject an item is about, as context sees it. Sensitive facts never get here."""

    id: int
    name: str
    kind: str
    facts: tuple[Entry, ...] = ()
    related: tuple[Related, ...] = ()


@dataclass(frozen=True, slots=True)
class ItemContext:
    scope: EffectiveContext
    subjects: tuple[ContextSubject, ...]
    budget: int
    left_out_subjects: tuple[str, ...] = ()
    """What the budget dropped from the subjects block: related names and fact texts."""

    @property
    def text(self) -> str:
        block = render_subjects(self.subjects)
        return f"{self.scope.text}\n\n{block}" if block else self.scope.text

    @property
    def tokens(self) -> int:
        return tokens(self.text)


def render_subjects(subjects: tuple[ContextSubject, ...]) -> str:
    parts: list[str] = []
    for s in subjects:
        lines = [f"## Subject {s.id}: {s.name} ({s.kind})"]
        if s.facts:
            lines.append("Facts:")
            lines.extend(f"- {f.text}" for f in s.facts)
        if s.related:
            lines.append("Related:")
            lines.extend(f"- {r.name} ({r.kind}, {r.link})" for r in s.related)
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def build_item(
    found: list[ContextScope], subjects: list[ContextSubject], budget: int
) -> ItemContext:
    """The scope context, then the subjects; names one hop away go first, then subject facts.

    Subject facts go lowest confidence first, then oldest. What is left of the budget then goes
    to the scope context, which keeps charters (SBJ-008).
    """
    scope_full = render(tuple(found))
    chosen = tuple(subjects)
    left: list[str] = []

    def over() -> bool:
        block = render_subjects(chosen)
        return tokens(f"{scope_full}\n\n{block}" if block else scope_full) > budget

    for index in reversed(range(len(chosen))):
        while over() and chosen[index].related:
            s = chosen[index]
            left.append(s.related[-1].name)
            chosen = (*chosen[:index], replace(s, related=s.related[:-1]), *chosen[index + 1 :])
    droppable = sorted(
        ((i, f) for i, s in enumerate(chosen) for f in s.facts),
        key=lambda pair: (pair[1].confidence_pm, pair[1].created_at),
    )
    for index, entry in droppable:
        if not over():
            break
        s = chosen[index]
        left.append(entry.text)
        facts = tuple(f for f in s.facts if f.item_id != entry.item_id)
        chosen = (*chosen[:index], replace(s, facts=facts), *chosen[index + 1 :])
    block = render_subjects(chosen)
    rest = budget - (tokens(f"\n\n{block}") if block else 0)
    return ItemContext(build(found, max(0, rest)), chosen, budget, tuple(left))
