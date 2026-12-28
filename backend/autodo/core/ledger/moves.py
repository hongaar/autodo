"""Moves between the user's own accounts, also without an IBAN (CAT-006, LED-035).

A payment to the IBAN of an own account is known by that (CAT-002). This finds the rest: what goes
into and out of a savings or investment account, and what goes to an account a user keeps by hand.
A pair is only taken when neither side fits another payment, so a move that is missed stays in view
and a wrong one is unlikely. Pure rules, no IO; amounts are minor units (P10).
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from autodo.ports.statements import DEPOSIT, DIVIDEND, EVERYDAY, INTEREST, WITHDRAWAL

DAYS = 3
"""How far apart the two sides of a move may be booked."""
EARNED = (INTEREST, DIVIDEND)


@dataclass(frozen=True, slots=True)
class Side:
    """A payment as this sees it."""

    item_id: int
    account_id: int
    booked: date
    minor: int
    currency: str
    type: str | None = None
    keys: tuple[str, ...] = ()
    """What its payee is known by."""


def _fits(a: Side, b: Side, kinds: Mapping[int, str]) -> bool:
    everyday = kinds.get(a.account_id) == EVERYDAY and kinds.get(b.account_id) == EVERYDAY
    return (
        a.account_id != b.account_id
        and not everyday
        and (a.minor < 0) != (b.minor < 0)
        and abs((a.booked - b.booked).days) <= DAYS
    )


def _by_amount(sides: Iterable[Side]) -> list[list[Side]]:
    found: dict[tuple[str, int], list[Side]] = {}
    for s in sides:
        if s.minor:
            found.setdefault((s.currency, abs(s.minor)), []).append(s)
    return list(found.values())


def paired(sides: Sequence[Side], kinds: Mapping[int, str]) -> set[int]:
    """Payments that are the only match of each other on two accounts, not both everyday."""
    found: set[int] = set()
    for same in _by_amount(s for s in sides if s.type not in EARNED):
        fits = {s.item_id: [o.item_id for o in same if _fits(s, o, kinds)] for s in same}
        for item_id, others in fits.items():
            if len(others) == 1 and fits[others[0]] == [item_id]:
                found.add(item_id)
    return found


def own_moves(sides: Sequence[Side], kinds: Mapping[int, str], hand: Collection[str]) -> set[int]:
    """The payments that are moves between the user's own accounts (CAT-006). ``kinds`` is the kind
    of each account, ``hand`` what the payees of accounts by hand are known by (NW-011)."""
    found = paired(sides, kinds)
    for s in sides:
        if s.type in EARNED:
            continue
        put_away = kinds.get(s.account_id, EVERYDAY) != EVERYDAY
        if (put_away and (s.minor < 0 or s.type in (DEPOSIT, WITHDRAWAL))) or any(
            k in hand for k in s.keys
        ):
            found.add(s.item_id)
    return found


def arrivals(moves: Iterable[Side]) -> set[int]:
    """The incoming sides of moves whose outgoing side is listed too, so a move shows once, as it
    left (LED-037). ``moves`` are payments known to be between own accounts."""
    found: set[int] = set()
    for same in _by_amount(moves):
        left = sorted((s for s in same if s.minor < 0), key=lambda s: (s.booked, s.item_id))
        for into in sorted((s for s in same if s.minor > 0), key=lambda s: (s.booked, s.item_id)):
            near = [
                s
                for s in left
                if s.account_id != into.account_id and abs((s.booked - into.booked).days) <= DAYS
            ]
            if near:
                left.remove(min(near, key=lambda s: abs((s.booked - into.booked).days)))
                found.add(into.item_id)
    return found
