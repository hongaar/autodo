"""Bank connections, their accounts and pending sign-ins in the instance database
(sources/enable-banking, sources/revolut-business, sources/trading212)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import delete, insert, select, update

from autodo.adapters.sqlite import tables as t
from autodo.ports.banks import BankAccount, BankConnection, BankLink
from autodo.ports.store import Attribution

if TYPE_CHECKING:
    from sqlalchemy import Connection


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _at(value: str | None) -> datetime | None:
    return None if value is None else datetime.fromisoformat(value)


def _kind(source: str) -> str:
    """The kind of source a batch came from: every bank fetch is one, each file format its own."""
    return "bank" if source.startswith("bank:") else source


def _link(m: Any) -> BankLink:
    return BankLink(
        int(m["id"]),
        int(m["connection_id"]),
        str(m["uid"]),
        str(m["iban"]),
        str(m["currency"]),
        str(m["name"]),
        bool(m["business"]),
        None if m["scope_id"] is None else int(m["scope_id"]),
        None if m["base_minor"] is None else int(m["base_minor"]),
        None if m["base_day"] is None else date.fromisoformat(m["base_day"]),
        _at(m["last_fetch_at"]),
        str(m["reference"]),
        str(m["number"]),
        str(m["kind"]),
    )


class BankStoreMixin:
    c: Connection

    # ── the Enable Banking application (SEB-001) ────────────────────────────
    def bank_app(self, provider: str) -> tuple[str | None, str, str] | None:
        """``(application id, private PEM, public PEM)``."""
        row = self.c.execute(select(t.bank_app).where(t.bank_app.c.provider == provider)).first()
        if row is None:
            return None
        m = row._mapping  # pyright: ignore[reportPrivateUsage]
        return m["app_id"], str(m["private_key"]), str(m["public_key"])

    def put_bank_app(self, provider: str, private: str, public: str, by: Attribution) -> None:
        self.c.execute(
            insert(t.bank_app).values(
                provider=provider,
                private_key=private,
                public_key=public,
                created_at=_ts(by.at),
                created_by=by.actor,
            )
        )

    def set_bank_app_id(self, provider: str, app_id: str) -> None:
        self.c.execute(
            update(t.bank_app).where(t.bank_app.c.provider == provider).values(app_id=app_id)
        )

    # ── sign-ins under way (SEB-002.c) ──────────────────────────────────────
    def add_bank_auth(
        self, state: str, bank: str, country: str, connection_id: int | None, by: Attribution
    ) -> None:
        self.c.execute(
            insert(t.bank_auth).values(
                state=state,
                bank=bank,
                country=country,
                connection_id=connection_id,
                created_at=_ts(by.at),
                created_by=by.actor,
            )
        )

    def take_bank_auth(self, state: str, since: datetime) -> tuple[str, str, int | None] | None:
        """The sign-in with ``state`` made after ``since``, once: bank, country, connection."""
        a = t.bank_auth
        row = self.c.execute(select(a).where(a.c.state == state)).first()
        self.c.execute(delete(a).where(a.c.created_at < _ts(since)))
        if row is None:
            return None
        m = row._mapping  # pyright: ignore[reportPrivateUsage]
        self.c.execute(delete(a).where(a.c.state == state))
        if datetime.fromisoformat(m["created_at"]) < since:
            return None
        cid = m["connection_id"]
        return str(m["bank"]), str(m["country"]), None if cid is None else int(cid)

    # ── connections and their accounts (SEB-002, SRB-001, CON-023) ──────────
    def add_bank_connection(
        self,
        adapter: str,
        bank: str,
        country: str,
        session_id: str | None,
        secret: str | None,
        valid_until: datetime | None,
        by: Attribution,
    ) -> int:
        result = self.c.execute(
            insert(t.bank_connection).values(
                adapter=adapter,
                bank=bank,
                country=country,
                session_id=session_id,
                secret=secret,
                valid_until=None if valid_until is None else _ts(valid_until),
                created_at=_ts(by.at),
                created_by=by.actor,
            )
        )
        key = result.inserted_primary_key
        assert key is not None  # noqa: S101 - an insert always has one
        return int(key[0])

    def add_bank_link(self, connection_id: int, a: BankAccount) -> int:
        """An account of a connection, left out until it has an area (SEB-007)."""
        result = self.c.execute(
            insert(t.bank_link).values(
                connection_id=connection_id,
                uid=a.uid,
                iban=a.iban,
                currency=a.currency,
                name=a.name,
                business=int(a.business),
                scope_id=None,
                reference=a.reference,
                number=a.number,
                kind=a.kind,
            )
        )
        key = result.inserted_primary_key
        assert key is not None  # noqa: S101 - an insert always has one
        return int(key[0])

    def bank_connections(self, removed: bool = False) -> list[BankConnection]:
        b = t.bank_connection
        query = select(b).order_by(b.c.bank, b.c.id)
        if not removed:
            query = query.where(b.c.removed_at.is_(None))
        rows = [r._mapping for r in self.c.execute(query)]  # pyright: ignore[reportPrivateUsage]
        links: dict[int, list[BankLink]] = {}
        for r in self.c.execute(select(t.bank_link).order_by(t.bank_link.c.id)):
            link = _link(r._mapping)  # pyright: ignore[reportPrivateUsage]
            links.setdefault(link.connection_id, []).append(link)
        return [
            BankConnection(
                int(m["id"]),
                str(m["adapter"]),
                str(m["bank"]),
                str(m["country"]),
                m["session_id"],
                _at(m["valid_until"]),
                _at(m["last_fetch_at"]),
                m["last_error"],
                m["renew_todo_id"],
                datetime.fromisoformat(m["created_at"]),
                m["removed_at"] is not None,
                tuple(links.get(int(m["id"]), [])),
            )
            for m in rows
        ]

    def bank_connection(self, connection_id: int) -> BankConnection | None:
        found = [c for c in self.bank_connections(removed=True) if c.id == connection_id]
        return found[0] if found else None

    def bank_secret(self, connection_id: int) -> str | None:
        row = self.c.execute(
            select(t.bank_connection.c.secret).where(t.bank_connection.c.id == connection_id)
        ).first()
        return None if row is None else row[0]

    def set_bank_secret(self, connection_id: int, secret: str) -> None:
        """A new key for a connection; what its last fetch said about the old one is gone."""
        self.c.execute(
            update(t.bank_connection)
            .where(t.bank_connection.c.id == connection_id)
            .values(secret=secret, last_error=None)
        )

    def bank_secrets(self) -> list[str]:
        rows = self.c.execute(
            select(t.bank_connection.c.secret).where(t.bank_connection.c.secret.is_not(None))
        )
        return [str(r[0]) for r in rows]

    def renew_bank_connection(
        self, connection_id: int, session_id: str, valid_until: datetime
    ) -> None:
        self.c.execute(
            update(t.bank_connection)
            .where(t.bank_connection.c.id == connection_id)
            .values(session_id=session_id, valid_until=_ts(valid_until), last_error=None)
        )

    def set_bank_fetched(self, connection_id: int, at: datetime, error: str | None) -> None:
        values: dict[str, Any] = {"last_error": error}
        if error is None:
            values["last_fetch_at"] = _ts(at)
        self.c.execute(
            update(t.bank_connection).where(t.bank_connection.c.id == connection_id).values(values)
        )

    def set_bank_renew_todo(self, connection_id: int, todo_id: int | None) -> None:
        self.c.execute(
            update(t.bank_connection)
            .where(t.bank_connection.c.id == connection_id)
            .values(renew_todo_id=todo_id)
        )

    def remove_bank_connection(self, connection_id: int, at: datetime) -> None:
        self.c.execute(
            update(t.bank_connection)
            .where(t.bank_connection.c.id == connection_id)
            .values(removed_at=_ts(at), session_id=None, secret=None)
        )

    def set_bank_link_uid(self, link_id: int, uid: str) -> None:
        """The id a new permission gives the same account (SEB-009)."""
        self.c.execute(update(t.bank_link).where(t.bank_link.c.id == link_id).values(uid=uid))

    def set_bank_link_scope(self, link_id: int, scope_id: int | None) -> None:
        self.c.execute(
            update(t.bank_link).where(t.bank_link.c.id == link_id).values(scope_id=scope_id)
        )

    def set_bank_link_fetched(self, link_id: int, at: datetime) -> None:
        self.c.execute(
            update(t.bank_link).where(t.bank_link.c.id == link_id).values(last_fetch_at=_ts(at))
        )

    def set_bank_link_start(self, link_id: int, base_minor: int, base_day: date) -> None:
        """The balance everything since is counted from (LED-029)."""
        self.c.execute(
            update(t.bank_link)
            .where(t.bank_link.c.id == link_id)
            .values(base_minor=base_minor, base_day=base_day.isoformat())
        )

    def move_bank_link_start(self, link_id: int, by_minor: int) -> None:
        self.c.execute(
            update(t.bank_link)
            .where(t.bank_link.c.id == link_id)
            .values(base_minor=t.bank_link.c.base_minor + by_minor)
        )

    # ── one transaction from two sources (LED-028) ──────────────────────────
    def add_entry_source(self, item_id: int, statement_row: int, position: int) -> None:
        self.c.execute(
            insert(t.bank_entry_source)
            .prefix_with("OR IGNORE")
            .values(item_id=item_id, statement_row=statement_row, position=position)
        )

    def twin_entries(
        self,
        account_id: int,
        booked: date,
        amount_minor: int,
        counterparty_iban: str | None,
        source: str,
    ) -> list[int]:
        """Live transactions of the account from another kind of source than ``source`` on that
        day with that amount and counterparty IBAN, oldest first. All bank fetches are one kind,
        and each statement file format is its own."""
        tx, s, b = t.bank_transaction, t.bank_statement, t.import_batch
        query = (
            select(tx.c.item_id, b.c.source)
            .join(t.item, t.item.c.id == tx.c.item_id)
            .join(s, s.c.id == tx.c.statement_row)
            .join(b, b.c.id == s.c.batch_id)
            .where(
                tx.c.account_id == account_id,
                tx.c.booked == booked.isoformat(),
                tx.c.amount_minor == amount_minor,
                t.item.c.deleted_at.is_(None),
            )
            .order_by(tx.c.item_id)
        )
        if counterparty_iban:
            query = query.where(tx.c.counterparty_iban == counterparty_iban)
        else:
            query = query.where(tx.c.counterparty_iban.is_(None))
        kind = _kind(source)
        return [int(r[0]) for r in self.c.execute(query) if _kind(str(r[1])) != kind]

    def entries_of(self, statement_rows: list[int]) -> list[int]:
        """The transactions these statements hold, whichever source came first."""
        tx, e = t.bank_transaction.c, t.bank_entry_source.c
        first = select(tx.item_id).where(tx.statement_row.in_(statement_rows))
        also = select(e.item_id).where(e.statement_row.in_(statement_rows))
        return [int(r[0]) for r in self.c.execute(first.union(also))]

    def sourced_entries(self, item_ids: set[int]) -> set[int]:
        """Which of these transactions a statement or fetch that was not undone still holds."""
        tx, e, s = t.bank_transaction, t.bank_entry_source, t.bank_statement
        first = (
            select(tx.c.item_id)
            .join(s, s.c.id == tx.c.statement_row)
            .where(tx.c.item_id.in_(item_ids), s.c.deleted_at.is_(None))
        )
        also = (
            select(e.c.item_id)
            .join(s, s.c.id == e.c.statement_row)
            .where(e.c.item_id.in_(item_ids), s.c.deleted_at.is_(None))
        )
        return {int(r[0]) for r in self.c.execute(first.union(also))}
