"""Interest that is only in the balance, and what an account cannot explain (LED-029, LED-038 to
LED-041).

Nothing here asks a bank. For each account a bank connection reads, the balance of its latest fetch
is held against its start, its payments and the interest counted so far
(:mod:`autodo.core.ledger.interest`). Every method works inside the session of the fetch or the
action that calls it, so an undo takes along what it counted.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo.core.ledger import interest as rules
from autodo.core.ledger.fetches import links_by_account
from autodo.core.ledger.interest import BALANCE, PAYMENT, Difference, Reported
from autodo.core.ledger.money import to_text
from autodo.ports.statements import INVESTMENTS

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.ports.banks import BankConnection, BankLink
    from autodo.ports.ledger import Account
    from autodo.ports.store import Attribution

INTEREST, SETTLE = "interest", "balance"
"""What a user says a difference is: interest, or to start again from the bank's balance."""


@dataclass(frozen=True, slots=True)
class Standing:
    """How an account stands against what its bank last reported."""

    link: BankLink
    latest: Reported | None
    difference: Difference | None
    fits: bool
    """Whether the difference is small enough to be interest (LED-038)."""


def standing(session: SqliteSession, account: Account, link: BankLink) -> Standing:
    """An investment account's value follows the market, so it never has a difference."""
    if link.base_minor is None or link.base_day is None:
        return Standing(link, None, None, False)
    balances = session.reported_balances(account.id, link.base_day)
    latest = balances[-1] if balances else None
    if latest is None or INVESTMENTS in (account.kind, link.kind):
        return Standing(link, latest, None, False)
    counted = [i for i in session.bank_interest([account.id]) if i.link_id == link.id]
    parts = session.booked_since(account.id, link.base_day)
    parts += [rules.Part(i.statement_row, i.day, i.minor) for i in counted]
    found = rules.difference(link.base_minor, balances, parts)
    if found is None:
        return Standing(link, latest, None, False)
    before = balances[-2].minor if len(balances) > 1 else link.base_minor
    last = max((i.day for i in counted), default=link.base_day)
    small = rules.fits(found.minor, max(before, latest.minor), (latest.day - last).days)
    return Standing(link, latest, found, small)


def standings(
    session: SqliteSession, accounts: list[Account]
) -> dict[int, tuple[BankConnection, Standing]]:
    """Every account a bank connection reads, with that connection."""
    reads = links_by_account(session.bank_connections())
    found: dict[int, tuple[BankConnection, Standing]] = {}
    for a in accounts:
        connection = reads.get((a.key, a.currency))
        if connection is not None:
            link = _link(connection, a)
            found[a.id] = (connection, standing(session, a, link))
    return found


def _link(connection: BankConnection, a: Account) -> BankLink:
    key = (a.key, a.currency)
    return next(
        lk for lk in connection.links if (lk.key, lk.currency) == key and lk.scope_id is not None
    )


def ask_from(session: SqliteSession, account: Account, link: BankLink) -> date | None:
    """The day a fetch asks from: its last one, or some days more while a payment that comes late
    may still explain what is off or was taken for interest (LED-029, LED-038)."""
    if link.base_day is None or INVESTMENTS in (account.kind, link.kind):
        return link.base_day
    now = standing(session, account, link)
    day = now.latest.day if now.latest else link.base_day
    if now.difference is not None:
        day = min(day, now.difference.since)
    if now.difference is not None or account.interest_in == BALANCE:
        day -= rules.LOOK_BACK
    return max(day, link.base_day)


def count(session: SqliteSession, account: Account, link: BankLink, by: Attribution) -> int | None:
    """After a fetch: what fits interest is counted, once a user said this account's interest is
    only in the balance (LED-038). What was counted, in minor units."""
    if account.interest_in != BALANCE:
        return None
    now = standing(session, account, link)
    if now.latest is None or now.difference is None or not now.fits:
        return None
    minor = now.difference.minor
    session.add_bank_interest(account.id, link.id, now.latest, minor, by)
    facts = {
        "name": account.called or account.last4,
        "amount": f"{to_text(minor, account.currency)} {account.currency}",
    }
    session.add_event(by, "ledger", "interest.counted", facts, account.called or account.last4)
    return minor


def say(
    session: SqliteSession, account: Account, way: str | None, settle: str | None, by: Attribution
) -> dict[str, Any]:
    """What a user says about an account's interest or its difference (LED-040, LED-041);
    answers what :func:`unsay` needs."""
    found = standings(session, [account]).get(account.id)
    now = None if found is None else found[1]
    off = None if now is None else now.difference
    added, gone, moved = list[int](), list[int](), list[int]()
    if settle == INTEREST:
        way = BALANCE
    if way is not None and way != account.interest_in:
        session.set_interest_in(account.id, way)
    if way == PAYMENT:
        gone = [i.id for i in session.bank_interest([account.id])]
        session.set_interest_deleted(gone, by.at)
    if now is not None and now.latest is not None and off is not None:
        turned_on = way == BALANCE and account.interest_in != BALANCE and now.fits
        if settle == INTEREST or turned_on:
            added = [session.add_bank_interest(account.id, now.link.id, now.latest, off.minor, by)]
        elif settle == SETTLE:
            session.move_bank_link_start(now.link.id, off.minor)
            moved = [now.link.id, off.minor]
    return {"way": account.interest_in, "added": added, "gone": gone, "moved": moved}


def unsay(session: SqliteSession, account_id: int, was: Mapping[str, Any], by: Attribution) -> None:
    way = was["way"]
    session.set_interest_in(account_id, way)
    away = list(was["added"])
    if way != BALANCE:  # and what fetches counted since
        away = [i.id for i in session.bank_interest([account_id])]
    session.set_interest_deleted(away, by.at)
    session.set_interest_deleted(list(was["gone"]), None)
    if was["moved"]:
        link_id, minor = was["moved"]
        session.move_bank_link_start(int(link_id), -int(minor))
