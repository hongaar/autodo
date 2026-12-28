"""A stand-in for a bank or broker behind a connection, for savings and investment accounts
(LED-033 to LED-037, CAT-006, CAT-007). It hands over what a test puts in it, so a test does not
depend on one provider's API. Every value is synthetic; no account has an IBAN unless a test makes
one at runtime with the bank code ``FAKE``."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from itertools import count

from autodo.instance import Instance
from autodo.ports.banks import BankAccount, BankConnection, Fetched
from autodo.ports.ledger import Account, Transaction
from autodo.ports.statements import Balance, Entry

_serial = count(1)


def minor(text: str) -> int:
    return int(Decimal(text) * 100)


@dataclass(frozen=True)
class Move:
    """One booked entry; ``type`` only for an investment account (LED-035)."""

    amount: str
    booked: str
    type: str | None = None
    who: str | None = None
    iban: str | None = None
    currency: str = ""


@dataclass
class Held:
    """An account at the fake, with the balance or value its next fetch gives."""

    account: BankAccount
    value: str
    moves: list[Move] = field(default_factory=lambda: [])


class FakeBroker:
    name, version, host = "fake-broker", "1", "broker.example.com"

    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.held: dict[str, Held] = {}
        self.connection: BankConnection | None = None
        self.asked: list[date | None] = []

    def add(
        self,
        name: str,
        kind: str,
        value: str,
        *moves: Move,
        currency: str = "EUR",
        iban: str = "",
    ) -> Held:
        n = next(_serial)
        account = BankAccount(
            f"uid-{n}",
            iban,
            currency,
            name,
            reference="" if iban else f"reference-{n}",
            number="" if iban else f"{n:06d}",
            kind=kind,
        )
        held = self.held[account.uid] = Held(account, value, list(moves))
        return held

    def connect(self, scope_id: int) -> None:
        """Connect every account so far, all in one area, as a finished sign-in leaves it."""
        instance = self.instance
        with instance.store.session() as session:
            made = session.add_bank_connection(
                self.name, "Example Broker", "NL", None, None, None, instance.attribution("alex")
            )
            for held in self.held.values():
                session.set_bank_link_scope(session.add_bank_link(made, held.account), scope_id)
        self.connection = instance.banks.connection(made)
        instance.banks._source = lambda _connection: self  # type: ignore[method-assign]

    def run(self) -> str | None:
        """Fetch now; why it failed, or ``None``."""
        assert self.connection is not None
        return self.instance.banks.fetch(self.connection.id, "alex")

    def fetch(self, account: BankAccount, since: date | None) -> Fetched:
        self.asked.append(since)
        held = self.held[account.uid]
        entries = tuple(
            Entry(
                position=i,
                booked=date.fromisoformat(m.booked),
                value=None,
                amount_minor=minor(m.amount),
                currency=m.currency or account.currency,
                counterparty=m.who,
                counterparty_iban=m.iban,
                description=f"{m.type or m.who or 'Interest'}",
                ref=f"{account.uid}-{i}",
                type=m.type,
            )
            for i, m in enumerate(held.moves, 1)
            if since is None or date.fromisoformat(m.booked) >= since
        )
        today = self.instance.clock().date()
        return Fetched(Balance(minor(held.value), account.currency, today), entries, b"{}")

    def ledger(self, held: Held) -> Account:
        """The account as the ledger has it."""
        (found,) = [a for a in self.instance.ledger.accounts() if a.key == held.account.key]
        return found

    def transactions(self, held: Held) -> list[Transaction]:
        return self.instance.ledger.transactions(self.ledger(held).id)
