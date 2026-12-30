"""The ledger on an instance: bank accounts and transactions from statement files.

Every import runs through the tool ``ledger.import_statement`` (LED-014): an upload as the user's
own action, a statement attached to mail (MTR-014) as the assistant's, and a file from the file
inbox (INB-005) as its uploader's or the assistant's. The file is kept as an encrypted,
content-addressed object first; the run reads it with the statement source, refuses a file whose
balances don't add up (LED-012), and adds only the entries the ledger doesn't know yet (LED-010).
Its inverse removes what the run added; the file stays (P13). The sources are adapters behind the
statement port, one per file format, and a file goes to the first that recognises it (LED-015):
nothing here knows CAMT.053 or MT940 (P6).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from autodo import interest
from autodo.core import reasons as rs
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Place, Tool
from autodo.core.ledger import fetches
from autodo.core.ledger.entries import LedgerRejected, check_balances, entry_keys
from autodo.core.ledger.interest import WAYS
from autodo.core.ledger.payees import payee
from autodo.core.objects import ObjectStore
from autodo.core.scopes.modules import Module
from autodo.ports.ledger import Account, Trace, Transaction
from autodo.ports.statements import (
    ACCOUNT_KINDS,
    Entry,
    Statement,
    StatementError,
    StatementSource,
)
from autodo.scopes import ActionRefused

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.assistant import Requested
    from autodo.instance import Instance

DESCRIPTION = "Ledger: bank accounts and their transactions, from bank statement files."
IMPORT = "ledger.import_statement"
CHANGE_ACCOUNT = "ledger.change_account"
NAME_MAX = 120
TRANSACTION_KIND = "transaction"
MAX_FILE = 20 * 1024 * 1024
"""The largest statement file accepted (20 MiB; a year of daily statements is far smaller)."""


@dataclass(frozen=True, slots=True)
class AccountImport:
    account_id: int
    iban: str
    currency: str
    scope_id: int
    new: int
    known: int
    created: bool


@dataclass(frozen=True, slots=True)
class Imported:
    """What one import did, per account (LED-010)."""

    action_id: int | None
    accounts: tuple[AccountImport, ...]


def _imported(action_id: int | None, result: Mapping[str, Any]) -> Imported:
    rows: list[dict[str, Any]] = list(result.get("accounts") or [])
    return Imported(
        action_id,
        tuple(
            AccountImport(
                int(r["account_id"]),
                str(r["iban"]),
                str(r["currency"]),
                int(r["scope_id"]),
                int(r["new"]),
                int(r["known"]),
                bool(r["created"]),
            )
            for r in rows
        ),
    )


class LedgerService:
    def __init__(self, instance: Instance, sources: Sequence[StatementSource]) -> None:
        self.instance = instance
        self.sources = tuple(sources)
        self.listeners: list[Callable[[list[int]], None]] = []

    def listen(self, listener: Callable[[list[int]], None]) -> None:
        """Hear of the transactions an applied import added (reconciliation, REC-004)."""
        self.listeners.append(listener)

    def _after(self, call: Call, result: Mapping[str, Any]) -> None:
        raw: list[Any] = list(result.get("added") or [])
        added = [int(i) for i in raw]
        if added:
            for listener in self.listeners:
                listener(added)

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _objects(self) -> ObjectStore:
        return ObjectStore(self.instance.backend, self.instance.keys)

    # ── reading files (SCM-001, SCM-002, SMT-001, SMT-002, LED-012, LED-015) ─
    def source_for(self, data: bytes) -> StatementSource:
        """The source of the file's format, by its content (LED-015)."""
        for source in self.sources:
            if source.recognises(data):
                return source
        formats = " or ".join(s.label for s in self.sources)
        raise StatementError(f"the file is not a bank statement ({formats})")

    def read(self, data: bytes) -> tuple[StatementSource, list[Statement]]:
        """The source and the statements in ``data``, checked; raises ``StatementError`` or
        ``LedgerRejected``."""
        if len(data) > MAX_FILE:
            raise StatementError("the file is larger than 20 MiB")
        source = self.source_for(data)
        statements = source.read(data)
        check_balances(statements)
        return source, statements

    def is_statement(self, data: bytes) -> bool:
        """Whether a source reads ``data`` as statements at all (MTR-014)."""
        if len(data) > MAX_FILE:
            return False
        try:
            self.source_for(data).read(data)
        except StatementError:
            return False
        return True

    # ── importing (LED-010, MTR-014) ────────────────────────────────────────
    def upload(self, by: str, scope_id: int, filename: str, data: bytes) -> Imported:
        """A user's upload: checked first, so a refused file stores nothing (LED-012.b)."""
        self.read(data)
        self.instance.scopes.scope(scope_id)
        sha = self._objects().put(data)
        done = self.instance.assistant.request(
            IMPORT,
            scope_id,
            {"object_sha": sha, "filename": _name(filename)},
            actor=f"user:{by}",
        )
        return _imported(done.action_id, done.result or {})

    def from_mail(
        self,
        scope_id: int,
        mail_item: int,
        filename: str,
        data: bytes,
        why: str,
        call_ids: Sequence[str] = (),
    ) -> int | None:
        """Request an import of a mail's attachment, if it is a statement (MTR-014); the
        action's id. A file already imported from this mail, even one undone since, is not
        imported again.
        """
        if not self.is_statement(data):
            return None
        sha = self._objects().put(data)
        with self._session() as session:
            if session.statement_from(mail_item, sha):
                return None
        done = self.instance.assistant.request(
            IMPORT,
            scope_id,
            {"object_sha": sha, "filename": _name(filename), "source_item": mail_item},
            rs.then(why, "ledger.attachment", self.instance.language(), name=_name(filename)),
            call_ids=call_ids,
            context_items=(mail_item,),
        )
        return done.action_id

    def from_inbox(
        self,
        actor: str,
        scope_id: int,
        inbox_item: int,
        filename: str,
        data: bytes,
        why: str,
    ) -> Requested | None:
        """Request an import of a file from the file inbox (INB-005): the uploader's own action,
        or the assistant's for a file from the inbox folder. ``None`` once it was imported."""
        sha = self._objects().put(data)
        with self._session() as session:
            if session.statement_from(inbox_item, sha):
                return None
        return self.instance.assistant.request(
            IMPORT,
            scope_id,
            {"object_sha": sha, "filename": _name(filename), "source_item": inbox_item},
            why,
            actor=actor,
            context_items=(inbox_item,),
        )

    # ── the module and its tool (LED-014) ───────────────────────────────────
    def module(self) -> Module:
        return Module("ledger", DESCRIPTION, tools=(self._tool(), self._change_tool()))

    def _tool(self) -> Tool:
        return Tool(
            IMPORT,
            "Imports a bank statement file into the ledger; entries already known are skipped.",
            {
                "type": "object",
                "properties": {
                    "object_sha": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                    "filename": {"type": "string", "minLength": 1, "maxLength": 255},
                    "source_item": {"type": "integer"},
                    "connection_id": {"type": "integer"},
                },
                "required": ["object_sha", "filename"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._import,
            module="ledger",
            effect=Effect.INTERNAL,
            place=Place.MONEY,
            code="import_statement",
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._undo,
            describe=lambda call: {"name": str(call.inputs.get("filename", ""))},
            after=self._after,
        )

    # ── a user's say about an account (LED-033, LED-036) ────────────────────
    def _change_tool(self) -> Tool:
        return Tool(
            CHANGE_ACCOUNT,
            "Changes an account's name, its kind, what was put in before its first payment, how "
            "interest comes in, and what a difference with the bank's balance is.",
            {
                "type": "object",
                "properties": {
                    "account_id": {"type": "integer", "minimum": 1},
                    "name": {"type": "string", "maxLength": NAME_MAX},
                    "kind": {"enum": list(ACCOUNT_KINDS)},
                    "earlier": {"type": "integer", "minimum": 0},
                    "interest": {"enum": list(WAYS)},
                    "difference": {"enum": [interest.INTEREST, interest.SETTLE]},
                },
                "required": ["account_id", "name", "kind"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_change,
            module="ledger",
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._undo_change,
            describe=self._describe_change,
        )

    @staticmethod
    def _describe_change(call: Call) -> dict[str, str | None]:
        session: SqliteSession = call.session
        found = session.bank_account(int(call.inputs["account_id"]))
        return {"name": str(call.inputs["name"]) or (found and (found.called or found.last4))}

    def _run_change(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        old = session.bank_account(int(call.inputs["account_id"]))
        if old is None or old.scope_id != call.scope_id:
            raise LedgerRejected("there is no such account")
        was = self.instance.categories.moves(session)
        name = " ".join(str(call.inputs["name"]).split())
        given = None if name in ("", old.name) else name
        earlier = int(call.inputs.get("earlier") or 0)
        session.change_bank_account(old.id, given, str(call.inputs["kind"]), earlier)
        return {
            "account_id": old.id,
            "was": [old.given, old.kind, old.earlier_minor],
            "interest": interest.say(
                session,
                old,
                call.inputs.get("interest"),
                call.inputs.get("difference"),
                call.at,
            ),
            "before": self.instance.categories.settle(session, was, call.at),
        }

    def _undo_change(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        categories = self.instance.categories
        was = categories.moves(session)
        given, kind, earlier = result["was"]
        account_id = int(result["account_id"])
        session.change_bank_account(account_id, given, str(kind), int(earlier))
        if "interest" in result:
            interest.unsay(session, account_id, result["interest"], call.at)
        categories.settle(session, was, call.at)
        categories.unsettle(session, result.get("before") or {}, call.at)

    def change_account(
        self,
        by: str,
        account_id: int,
        name: str,
        kind: str,
        earlier: int = 0,
        interest: str | None = None,
        difference: str | None = None,
    ) -> int:
        """Name an account, set its kind and how interest comes in; the action's id, for Undo."""
        found = self.account(account_id)
        if found is None:
            raise ActionRefused("there is no such account")
        inputs = {"account_id": account_id, "name": name, "kind": kind, "earlier": earlier}
        said = {"interest": interest, "difference": difference}
        done = self.instance.assistant.request(
            CHANGE_ACCOUNT,
            found.scope_id,
            {**inputs, **{k: v for k, v in said.items() if v is not None}},
            actor=f"user:{by}",
        )
        if done.error or done.action_id is None:
            raise ActionRefused(done.error or "that did not work")
        return done.action_id

    def say_interest(
        self, by: str, account_id: int, way: str | None = None, difference: str | None = None
    ) -> int:
        """How interest comes in, or what the account's difference is; its name and kind stay
        (LED-040, LED-041)."""
        found = self.account(account_id)
        if found is None:
            raise ActionRefused("there is no such account")
        return self.change_account(
            by, account_id, found.given or "", found.kind, found.earlier_minor, way, difference
        )

    def undo_change(self, by: str, action_id: int) -> None:
        if self.instance.assistant.action(action_id).tool != CHANGE_ACCOUNT:
            raise ActionRefused("that is not a change of an account")
        self.instance.assistant.undo(by, action_id)

    def _import(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        sha = str(call.inputs["object_sha"])
        filename = str(call.inputs["filename"])
        raw_source: object = call.inputs.get("source_item")
        source_item = raw_source if isinstance(raw_source, int) else None
        fetched = isinstance(call.inputs.get("connection_id"), int)
        if fetched:  # a bank fetch (LED-027); files never take this path (LED-015)
            fetch = fetches.read(self._objects().get(sha))
            source_name = fetches.SOURCE_PREFIX + fetch.adapter
            version, statements = fetch.version, list(fetch.statements)
        else:
            try:
                source, statements = self.read(self._objects().get(sha))
            except StatementError as exc:
                raise LedgerRejected(str(exc)) from None
            source_name, version = source.name, source.version
        check_balances(statements)
        batch = session.add_batch(source_name, version, call.at)
        seen = Counter[str]()
        twins_seen = Counter[tuple[int, str, int, str]]()
        per_account: dict[int, dict[str, Any]] = {}
        added: list[int] = []
        rows: list[int] = []
        created: list[int] = []
        for statement in statements:
            handled: set[str] = set()
            account_id, scope_id, made = self._account(session, call, statement)
            if made:
                created.append(account_id)
            summary = per_account.setdefault(
                account_id,
                {
                    "account_id": account_id,
                    "iban": statement.label,
                    "currency": statement.currency,
                    "scope_id": scope_id,
                    "new": 0,
                    "known": 0,
                    "created": made,
                },
            )
            row = session.add_bank_statement(
                account_id, statement, batch, sha, filename, source_item
            )
            rows.append(row)
            keys = entry_keys(statement, seen)
            known = session.known_entries(account_id, keys)
            for key, entry in zip(keys, statement.entries, strict=True):
                found = known.get(key)
                if key in handled or (found is not None and not found.deleted):
                    if found is not None and found.source_gone:
                        session.relink_bank_transaction(found.item_id, row, entry.position)
                    summary["known"] += 1
                    continue
                if twin := self._twin(session, account_id, entry, source_name, twins_seen):
                    session.add_entry_source(twin, row, entry.position)  # LED-028
                    summary["known"] += 1
                    handled.add(key)
                    continue
                if found is not None:
                    session.restore_item(found.item_id)
                    session.set_item_scope(found.item_id, scope_id)
                    session.relink_bank_transaction(found.item_id, row, entry.position)
                    item_id = found.item_id
                else:
                    who = payee(
                        entry.counterparty,
                        entry.counterparty_iban,
                        entry.description,
                        statement.iban,
                    )
                    title = who.name or entry.description or statement.label
                    item_id = session.add_item(
                        scope_id,
                        TRANSACTION_KIND,
                        title[:200],
                        source_name,
                        call.actor,
                        call.at,
                    )
                    session.add_bank_transaction(item_id, account_id, row, key, entry)
                added.append(item_id)
                summary["new"] += 1
                handled.add(key)
        if fetched:
            self._count_interest(session, int(call.inputs["connection_id"]), per_account, call)
        facts = {
            "name": filename,
            "new": sum(int(a["new"]) for a in per_account.values()),
            "known": sum(int(a["known"]) for a in per_account.values()),
            "accounts": ", ".join(str(a["iban"]) for a in per_account.values()),
        }
        session.add_event(call.at, "ledger", "statement.imported", facts, filename)
        return {
            "filename": filename,
            "batch_id": batch,
            "accounts": list(per_account.values()),
            "added": added,
            "statements": rows,
            "created_accounts": created,
        }

    @staticmethod
    def _count_interest(
        session: SqliteSession, connection_id: int, accounts: Mapping[int, Any], call: Call
    ) -> None:
        """What the fetch cannot explain, for accounts that get interest that way (LED-038)."""
        connection = session.bank_connection(connection_id)
        links = {(lk.key, lk.currency): lk for lk in (connection.links if connection else ())}
        for account_id in accounts:
            account = session.bank_account(account_id)
            link = None if account is None else links.get((account.key, account.currency))
            if account is not None and link is not None:
                interest.count(session, account, link, call.at)

    @staticmethod
    def _twin(
        session: SqliteSession,
        account_id: int,
        entry: Entry,
        source: str,
        seen: Counter[tuple[int, str, int, str]],
    ) -> int | None:
        """The same transaction from another kind of source (a bank fetch, or a statement file in
        another format), matched by day, amount and counterparty IBAN, the nth to the nth
        (LED-028)."""
        key = (
            account_id,
            entry.booked.isoformat(),
            entry.amount_minor,
            entry.counterparty_iban or "",
        )
        seen[key] += 1
        twins = session.twin_entries(
            account_id, entry.booked, entry.amount_minor, entry.counterparty_iban, source
        )
        n = seen[key]
        return twins[n - 1] if n <= len(twins) else None

    @staticmethod
    def _account(session: SqliteSession, call: Call, statement: Statement) -> tuple[int, int, bool]:
        """The account's id and scope; an unknown account goes to the chosen scope (LED-008)."""
        found = session.bank_account_row(statement.iban, statement.reference, statement.currency)
        if found is None:
            made = session.add_bank_account(call.scope_id, statement, call.at)
            return made, call.scope_id, True
        if statement.name:
            session.name_bank_account(found.id, statement.name)
        if found.deleted:
            session.revive_bank_account(found.id, call.scope_id)
            return found.id, call.scope_id, True
        return found.id, found.scope_id, False

    def _undo(self, call: Call, result: Mapping[str, Any]) -> None:
        session: SqliteSession = call.session
        added: list[Any] = list(result.get("added") or [])
        rows: list[Any] = list(result.get("statements") or [])
        created: list[Any] = list(result.get("created_accounts") or [])
        statements = [int(r) for r in rows]
        session.delete_bank_statements(statements, call.at.at)
        gone = {int(i) for i in added} | set(session.entries_of(statements))
        for item_id in sorted(gone - session.sourced_entries(gone)):  # LED-028
            session.delete_item(item_id, call.at.at)
        for account_id in created:
            account = session.bank_account(int(account_id))
            if account is not None and account.transactions == 0:
                session.delete_bank_account(account.id, call.at.at)

    # ── the pages (LED-011) ─────────────────────────────────────────────────
    def accounts(self, scope_ids: list[int] | None = None) -> list[Account]:
        with self._session() as session:
            return session.bank_accounts(scope_ids)

    def account(self, account_id: int) -> Account | None:
        with self._session() as session:
            return session.bank_account(account_id)

    def transactions(
        self, account_id: int, start: date | None = None, end: date | None = None, text: str = ""
    ) -> list[Transaction]:
        with self._session() as session:
            return session.bank_transactions(account_id, start, end, text)

    def transaction(self, item_id: int) -> tuple[Transaction, Trace] | None:
        with self._session() as session:
            return session.bank_transaction(item_id)

    def original(self, item_id: int) -> tuple[str, bytes] | None:
        """The file a transaction came from, exactly as it was imported (LED-011.a)."""
        found = self.transaction(item_id)
        if found is None:
            return None
        trace = found[1]
        return trace.filename, self._objects().get(trace.object_sha)


def _name(filename: str) -> str:
    """A file name to show and store: its last path part, at most 255 characters."""
    base = filename.replace("\\", "/").rsplit("/", 1)[-1].strip()
    return (base or "statement.xml")[:255]


__all__ = ["IMPORT", "Imported", "LedgerRejected", "LedgerService", "StatementError"]
