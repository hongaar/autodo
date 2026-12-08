"""Searching by meaning and merging it with keyword results (SRH-008, design D9)."""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

RRF_K = 60
SIMILARITY_FLOOR = 0.5
"""Cosine similarity below which an item is not close enough to count (design D9)."""
MEANING_LIMIT = 50


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        return 0.0
    dot = math.fsum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(math.fsum(x * x for x in a)) * math.sqrt(math.fsum(y * y for y in b))
    return dot / norm if norm else 0.0


def nearest(
    query: Sequence[float],
    vectors: Iterable[tuple[int, Sequence[float]]],
    floor: float = SIMILARITY_FLOOR,
    limit: int = MEANING_LIMIT,
) -> list[int]:
    """Item ids closest to ``query``, above the floor, closest first."""
    scored = [(cosine(query, v), item_id) for item_id, v in vectors]
    kept = sorted((s for s in scored if s[0] >= floor), key=lambda s: (-s[0], s[1]))
    return [item_id for _score, item_id in kept[:limit]]


def fuse(*rankings: Sequence[int], k: int = RRF_K) -> list[int]:
    """Reciprocal rank fusion: one ranking, an item in several counting once (SRH-008)."""
    score: dict[int, float] = {}
    first: dict[int, tuple[int, int]] = {}
    for which, ranking in enumerate(rankings):
        for place, item_id in enumerate(ranking):
            score[item_id] = score.get(item_id, 0.0) + 1.0 / (k + place + 1)
            first.setdefault(item_id, (which, place))
    return sorted(score, key=lambda i: (-score[i], first[i]))


def by_scope_group(item_ids: Sequence[int], scope_of: dict[int, int], near: set[int]) -> list[int]:
    """Items in ``near`` scopes first, each group in its order (SRH-006)."""
    inside = [i for i in item_ids if scope_of.get(i) in near]
    outside = [i for i in item_ids if scope_of.get(i) not in near]
    return inside + outside
