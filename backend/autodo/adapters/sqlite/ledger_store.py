"""Bank accounts, statements and transactions in the instance database (ledger/accounts-ledger)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Row, and_, exists, func, insert, or_, select, update

from autodo.adapters.sqlite import tables as t
from autodo.core.ledger.payees import payee
from autodo.ports.ledger import Account, Trace, Transaction
from autodo.ports.statements import Entry, Statement
from autodo.ports.store import Attribution

if TYPE_CHECKING:
    from sqlalchemy import Connection


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _day(value: str | None) -> date | None:
    return None if value is None else date.fromisoformat(value)


_ORDER = (t.bank_account.c.iban, t.bank_account.c.name, t.bank_account.c.id)


@dataclass(frozen=True, slots=True)
class AccountRow:
    id: int
    scope_id: int
    deleted: bool


@dataclass(frozen=True, slots=True)
class KnownEntry:
    item_id: int
    deleted: bool
    source_gone: bool
    """Whether the import it came from was undone while another source kept it (LED-028)."""


def _transaction(m: Any) -> Transaction:
    booked = _day(m["booked"])
    assert booked is not None  # noqa: S101 - the column is NOT NULL
    who = payee(
        m["counterparty"],
        m["counterparty_iban"],
        str(m["description"]),
        str(m["own_iban"]),
        bool(m["own_iban_shared"]),
    )
    return Transaction(
        int(m["item_id"]),
        int(m["account_id"]),
        int(m["scope_id"]),
        booked,
        _day(m["value_date"]),
        int(m["amount_minor"]),
        str(m["currency"]),
        m["counterparty"],
        m["counterparty_iban"],
        str(m["description"]),
        m["bank_ref"],
        who.name,
        who.iban,
        m["entry_type"],
    )


def own_account() -> tuple[Any, Any]:
    """The columns the payee is read with: the IBAN of the account a transaction is on, and
    whether another account has it too, in another currency (LED-031)."""
    mine, other = t.bank_account.alias("own_account"), t.bank_account.alias("other_account")
    iban = (
        select(mine.c.iban)
        .where(mine.c.id == t.bank_transaction.c.account_id)
        .correlate(t.bank_transaction)
        .scalar_subquery()
    )
    shared = (
        exists()
        .where(
            mine.c.id == t.bank_transaction.c.account_id,
            mine.c.iban != "",
            other.c.iban == mine.c.iban,
            other.c.id != mine.c.id,
            other.c.deleted_at.is_(None),
        )
        .correlate(t.bank_transaction)
    )
    return iban.label("own_iban"), shared.label("own_iban_shared")


class LedgerStoreMixin:
    c: Connection

    # ── accounts (LED-008) ──────────────────────────────────────────────────
    def bank_account_row(self, iban: str, reference: str, currency: str) -> AccountRow | None:
        """The account with this IBAN, or without one this reference, in this currency."""
        row = self.c.execute(
            select(t.bank_account).where(
                t.bank_account.c.iban == iban,
                t.bank_account.c.reference == ("" if iban else reference),
                t.bank_account.c.currency == currency,
            )
        ).first()
        if row is None:
            return None
        m = row._mapping  # pyright: ignore[reportPrivateUsage]
        return AccountRow(int(m["id"]), int(m["scope_id"]), m["deleted_at"] is not None)

    def add_bank_account(self, scope_id: int, statement: Statement, by: Attribution) -> int:
        result = self.c.execute(
            insert(t.bank_account).values(
                scope_id=scope_id,
                iban=statement.iban,
                reference="" if statement.iban else statement.reference,
                number=statement.number,
                name=statement.name,
                kind=statement.kind,
                currency=statement.currency,
                created_at=_ts(by.at),
                created_by=by.actor,
            )
        )
        key = result.inserted_primary_key
        assert key is not None  # noqa: S101 - an insert always has one
        return int(key[0])

    def name_bank_account(self, account_id: int, name: str) -> None:
        """What the bank calls it now; what a user called it stays (LED-033)."""
        self.c.execute(
            update(t.bank_account).where(t.bank_account.c.id == account_id).values(name=name)
        )

    def change_bank_account(
        self, account_id: int, given: str | None, kind: str, earlier_minor: int
    ) -> None:
        self.c.execute(
            update(t.bank_account)
            .where(t.bank_account.c.id == account_id)
            .values(given_name=given, kind=kind, earlier_minor=earlier_minor)
        )

    def revive_bank_account(self, account_id: int, scope_id: int) -> None:
        self.c.execute(
            update(t.bank_account)
            .where(t.bank_account.c.id == account_id)
            .values(scope_id=scope_id, deleted_at=None)
        )

    def delete_bank_account(self, account_id: int, at: datetime) -> None:
        self.c.execute(
            update(t.bank_account)
            .where(t.bank_account.c.id == account_id)
            .values(deleted_at=_ts(at))
        )

    def _live_transactions(self) -> Any:
        return (
            select(t.bank_transaction, t.item.c.scope_id, *own_account())
            .join(t.item, t.item.c.id == t.bank_transaction.c.item_id)
            .where(t.item.c.deleted_at.is_(None))
        )

    def bank_accounts(self, scope_ids: list[int] | None = None) -> list[Account]:
        query = select(t.bank_account).where(t.bank_account.c.deleted_at.is_(None))
        if scope_ids is not None:
            query = query.where(t.bank_account.c.scope_id.in_(scope_ids))
        return [self._account(r) for r in self.c.execute(query.order_by(*_ORDER))]

    def bank_account(self, account_id: int) -> Account | None:
        row = self.c.execute(
            select(t.bank_account).where(
                t.bank_account.c.id == account_id, t.bank_account.c.deleted_at.is_(None)
            )
        ).first()
        return None if row is None else self._account(row)

    def _account(self, row: Row[Any]) -> Account:
        m = row._mapping  # pyright: ignore[reportPrivateUsage]
        account_id = int(m["id"])
        latest = self.c.execute(
            select(t.bank_statement.c.closing_minor, t.bank_statement.c.closing_date)
            .where(
                t.bank_statement.c.account_id == account_id,
                t.bank_statement.c.deleted_at.is_(None),
            )
            .order_by(t.bank_statement.c.closing_date.desc(), t.bank_statement.c.id.desc())
            .limit(1)
        ).first()
        live = self._live_transactions().where(t.bank_transaction.c.account_id == account_id)
        count = self.c.execute(select(func.count()).select_from(live.subquery())).scalar_one()
        return Account(
            account_id,
            int(m["scope_id"]),
            str(m["iban"]),
            str(m["currency"]),
            None if latest is None else int(latest[0]),
            None if latest is None else _day(latest[1]),
            int(count),
            datetime.fromisoformat(str(m["created_at"])).date(),
            str(m["reference"]),
            str(m["number"]),
            str(m["name"]),
            m["given_name"],
            str(m["kind"]),
            int(m["earlier_minor"]),
        )

    # ── statements (LED-010, LED-011, LED-012) ──────────────────────────────
    def add_bank_statement(
        self,
        account_id: int,
        statement: Statement,
        batch_id: int,
        object_sha: str,
        filename: str,
        source_item: int | None,
    ) -> int:
        result = self.c.execute(
            insert(t.bank_statement).values(
                account_id=account_id,
                statement_id=statement.statement_id,
                period_start=statement.start.isoformat() if statement.start else None,
                period_end=statement.end.isoformat() if statement.end else None,
                opening_minor=statement.opening.amount_minor,
                closing_minor=statement.closing.amount_minor,
                closing_date=statement.closing.on.isoformat(),
                batch_id=batch_id,
                object_sha=object_sha,
                filename=filename,
                source_item=source_item,
            )
        )
        key = result.inserted_primary_key
        assert key is not None  # noqa: S101 - an insert always has one
        return int(key[0])

    def delete_bank_statements(self, rows: list[int], at: datetime) -> None:
        self.c.execute(
            update(t.bank_statement)
            .where(t.bank_statement.c.id.in_(rows))
            .values(deleted_at=_ts(at))
        )

    def accounts_from(self, source_item: int) -> list[int]:
        """The accounts whose statements were imported from ``source_item`` (LED-011)."""
        s = t.bank_statement
        query = (
            select(s.c.account_id)
            .where(s.c.source_item == source_item, s.c.deleted_at.is_(None))
            .distinct()
            .order_by(s.c.account_id)
        )
        return [int(r[0]) for r in self.c.execute(query)]

    def statement_from(self, source_item: int, object_sha: str) -> bool:
        """Whether this file of this item was ever imported, even if undone since (MTR-014)."""
        row = self.c.execute(
            select(t.bank_statement.c.id).where(
                t.bank_statement.c.source_item == source_item,
                t.bank_statement.c.object_sha == object_sha,
            )
        ).first()
        return row is not None

    # ── transactions (LED-010) ──────────────────────────────────────────────
    def entry_sources(self, item_id: int) -> list[str]:
        """The other files and fetches that also held a transaction, by name."""
        s, e = t.bank_statement, t.bank_entry_source
        rows = self.c.execute(
            select(s.c.filename)
            .join(e, e.c.statement_row == s.c.id)
            .where(e.c.item_id == item_id, s.c.deleted_at.is_(None))
            .order_by(s.c.id)
        )
        return [str(r[0]) for r in rows]

    def known_entries(self, account_id: int, keys: list[str]) -> dict[str, KnownEntry]:
        rows = self.c.execute(
            select(
                t.bank_transaction.c.entry_key,
                t.item.c.id,
                t.item.c.deleted_at,
                t.bank_statement.c.deleted_at,
            )
            .join(t.item, t.item.c.id == t.bank_transaction.c.item_id)
            .join(t.bank_statement, t.bank_statement.c.id == t.bank_transaction.c.statement_row)
            .where(
                t.bank_transaction.c.account_id == account_id,
                t.bank_transaction.c.entry_key.in_(keys),
            )
        )
        return {str(r[0]): KnownEntry(int(r[1]), r[2] is not None, r[3] is not None) for r in rows}

    def add_bank_transaction(
        self, item_id: int, account_id: int, statement_row: int, key: str, e: Entry
    ) -> None:
        self.c.execute(
            insert(t.bank_transaction).values(
                item_id=item_id,
                account_id=account_id,
                statement_row=statement_row,
                position=e.position,
                entry_key=key,
                booked=e.booked.isoformat(),
                value_date=e.value.isoformat() if e.value else None,
                amount_minor=e.amount_minor,
                currency=e.currency,
                counterparty=e.counterparty,
                counterparty_iban=e.counterparty_iban,
                description=e.description,
                bank_ref=e.ref,
                entry_type=e.type,
            )
        )

    def relink_bank_transaction(self, item_id: int, statement_row: int, position: int) -> None:
        """A transaction imported again after an undo now comes from the new statement."""
        self.c.execute(
            update(t.bank_transaction)
            .where(t.bank_transaction.c.item_id == item_id)
            .values(statement_row=statement_row, position=position)
        )

    def bank_transactions(
        self,
        account_id: int,
        start: date | None = None,
        end: date | None = None,
        text: str = "",
    ) -> list[Transaction]:
        tx = t.bank_transaction.c
        query = self._live_transactions().where(tx.account_id == account_id)
        if start is not None:
            query = query.where(tx.booked >= start.isoformat())
        if end is not None:
            query = query.where(tx.booked <= end.isoformat())
        needle = text.strip().lower()
        if needle:
            pattern = f"%{needle}%"
            query = query.where(
                or_(
                    func.lower(func.coalesce(tx.counterparty, "")).like(pattern),
                    func.lower(tx.description).like(pattern),
                )
            )
        rows = self.c.execute(query.order_by(tx.booked.desc(), tx.position.desc()))
        return [_transaction(r._mapping) for r in rows]  # pyright: ignore[reportPrivateUsage]

    def bank_transaction(self, item_id: int) -> tuple[Transaction, Trace] | None:
        s = t.bank_statement
        b = t.import_batch
        row = self.c.execute(
            select(
                t.bank_transaction,
                t.item.c.scope_id,
                *own_account(),
                s.c.statement_id,
                s.c.filename,
                s.c.object_sha,
                s.c.source_item,
                b.c.source,
                b.c.adapter_version,
                b.c.started_at,
                b.c.actor,
            )
            .join(t.item, t.item.c.id == t.bank_transaction.c.item_id)
            .join(s, s.c.id == t.bank_transaction.c.statement_row)
            .join(b, b.c.id == s.c.batch_id)
            .where(and_(t.bank_transaction.c.item_id == item_id, t.item.c.deleted_at.is_(None)))
        ).first()
        if row is None:
            return None
        m = row._mapping  # pyright: ignore[reportPrivateUsage]
        trace = Trace(
            str(m["filename"]),
            str(m["statement_id"]),
            int(m["position"]),
            str(m["object_sha"]),
            datetime.fromisoformat(str(m["started_at"])),
            str(m["actor"]),
            str(m["source"]),
            str(m["adapter_version"]),
            m["source_item"],
            tuple(self.entry_sources(item_id)),
        )
        return _transaction(m), trace
