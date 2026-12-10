"""The effective context never exceeds its budget unless the mandatory part does (SCP-015)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from autodo.core.scopes.context import ContextScope, Entry, build, render, tokens

BASE = datetime(2026, 1, 1, tzinfo=UTC)
texts = st.text(alphabet="abcdefgh ", min_size=1, max_size=40)
entries = st.lists(st.tuples(texts, st.booleans(), st.integers(0, 1000)), max_size=6)


@given(
    st.lists(st.tuples(texts, entries, entries), min_size=1, max_size=4),
    st.integers(0, 400),
)
def test_budget_is_kept(
    spec: list[tuple[str, list[tuple[str, bool, int]], list[tuple[str, bool, int]]]], budget: int
) -> None:
    counter = iter(range(10_000))
    path: list[ContextScope] = []
    for index, (charter, facts, rules) in enumerate(spec):

        def make(rows: list[tuple[str, bool, int]]) -> tuple[Entry, ...]:
            return tuple(
                Entry(n := next(counter), text, pinned, BASE + timedelta(minutes=n), conf)
                for text, pinned, conf in rows
            )

        path.append(ContextScope(index, f"s{index}", charter, make(rules), make(facts)))
    built = build(path, budget)
    mandatory = tuple(
        ContextScope(
            s.id,
            s.name,
            s.charter,
            tuple(r for r in s.rules if r.pinned),
            tuple(f for f in s.facts if f.pinned),
        )
        for s in path
    )
    if tokens(render(mandatory)) <= budget:
        assert built.tokens <= budget
    for s_built, s_full in zip(built.scopes, path, strict=True):
        assert s_built.charter == s_full.charter
        assert {e.item_id for e in s_full.facts if e.pinned} <= {e.item_id for e in s_built.facts}
        assert {e.item_id for e in s_full.rules if e.pinned} <= {e.item_id for e in s_built.rules}
