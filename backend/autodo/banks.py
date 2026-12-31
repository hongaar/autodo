"""Bank connections on an instance: connect, fetch, renew, remove (sources/enable-banking,
sources/revolut-business, sources/trading212, CON-023 to CON-025).

A bank connection reads one bank's accounts through its adapter: Enable Banking for the banks on its
list (with the person's own application, SEB-001), Revolut Business (SRB-001) and
Trading 212 (ST2-001) with a read-only key.
Each account picks its area or is left out (SEB-007). A fetch asks each connected account for its
booked balance and booked entries since the last fetch and imports them, whether they add up
(LED-029) or not, through the ledger's own tool as one fetch document per area (LED-027).
Nothing here moves money: the adapters only read, and refuse anything else before sending (SEB-004,
SRB-003, ST2-003).
"""

from __future__ import annotations

import logging
import re
import secrets as random
from base64 import b64encode
from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

from autodo import interest
from autodo.core import reasons as rs
from autodo.core import redaction as secrets
from autodo.core.jobs import JobFailed
from autodo.core.ledger import fetches
from autodo.core.ledger.entries import LedgerRejected
from autodo.core.objects import ObjectStore
from autodo.core.todos.rules import CREATE, DONE
from autodo.core.todos.words import FROM_BANK
from autodo.ledger import IMPORT
from autodo.ports.banks import (
    BankAccount,
    BankConnection,
    BankError,
    BankLink,
    BankRefused,
    BankSource,
    BankUnreachable,
    Fetched,
)
from autodo.ports.ledger import Account
from autodo.ports.statements import INVESTMENTS
from autodo.ports.todos import TodoState
from autodo.settings.region import time_zone

if TYPE_CHECKING:
    import httpx2

    from autodo.adapters.banks.enable_banking import Bank, EnableBanking
    from autodo.adapters.banks.revolut_business import RevolutBusiness
    from autodo.adapters.banks.trading212 import Trading212
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

log = logging.getLogger(__name__)


class ActionRefused(Exception):
    """A bank action that may not be done: ``code`` for the screens, the message for logs."""

    def __init__(self, message: str, code: str = "refused") -> None:
        super().__init__(message)
        self.code = code


JOB = "bank-fetch"
NIGHT = (2, 6)
"""The local hours the nightly fetch may start in (SEB-003)."""
ENABLE_BANKING = "enable-banking"
REVOLUT = "revolut-business"
REVOLUT_NAME = "Revolut Business"
TRADING212 = "trading212"
TRADING212_NAME = "Trading 212"
KEYED = {REVOLUT: REVOLUT_NAME, TRADING212: TRADING212_NAME}
"""The adapters that take a read-only key, with the name each has in the list of banks."""
SIGN_IN_MAX_AGE = timedelta(minutes=30)
CONSENT_DAYS = 180
FIRST_FETCH_DAYS = 730
RENEW_LEAD = timedelta(days=14)
RENEW_SOURCE = FROM_BANK
BANK_LIST_AGE = timedelta(hours=24)
APP_ID = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
SUGGESTED: tuple[tuple[str, str], ...] = (
    ("ABN AMRO", "NL"),
    ("ASN Bank", "NL"),
    ("bunq", "NL"),
    ("ING", "NL"),
    ("Knab", "NL"),
    ("Rabobank", "NL"),
    ("RegioBank", "NL"),
    ("SNS", "NL"),
    ("Triodos Bank", "NL"),
    ("Belfius", "BE"),
    ("BNP Paribas Fortis", "BE"),
    ("KBC", "BE"),
    ("Commerzbank", "DE"),
    ("Deutsche Bank", "DE"),
    ("N26", "DE"),
    ("Wise", "BE"),
)
"""Well-known banks to choose from before Enable Banking is set up; afterwards its own list."""


@dataclass(frozen=True, slots=True)
class Choice:
    """A bank in the Connect a bank list (CON-025)."""

    name: str
    country: str
    adapter: str


@dataclass(frozen=True, slots=True)
class Setup:
    """Enable Banking's setup on this instance (SEB-001)."""

    started: bool
    app_id: str | None
    public_key: str | None

    @property
    def ready(self) -> bool:
        return self.app_id is not None


@dataclass(frozen=True, slots=True)
class Status:
    """How a connection is doing, for its row (CON-024)."""

    state: str
    """``fine``, ``needs_you`` or ``ended``."""
    reason: str | None
    """``currency`` (a payment in another currency than the account's), ``refused``,
    ``unreachable``, ``failed``, ``ends``, ``ended``."""
    currency: str | None = None
    account: str | None = None
    """For ``currency``: the account whose fetch held a payment in it."""


def error_code(exc: Exception) -> str:
    """How a failed fetch is kept on its connection: a code, with its facts."""
    if isinstance(exc, fetches.FetchCurrency):
        return f"currency {exc.currency} {exc.account}"
    if isinstance(exc, BankRefused):
        return "refused"
    if isinstance(exc, BankUnreachable):
        return "unreachable"
    return "failed"


class BankService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self._banks: tuple[datetime, list[Choice]] | None = None

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _now(self) -> datetime:
        return self.instance.clock()

    def _net(self, adapter: str) -> httpx2.BaseTransport | None:
        nets = self.instance.options.bank_networks
        return None if nets is None else nets.get(adapter)

    def register_secrets(self) -> None:
        """Keep the private key and every read-only key out of logs and pages (CON-003)."""
        with self._session() as session:
            app = session.bank_app(ENABLE_BANKING)
            found = session.bank_secrets()
        if app is not None:
            secrets.register(app[1])
        for key in found:
            self._hide(key)

    @staticmethod
    def _hide(key: str) -> None:
        """A stored key is one text; with a secret, the two on a line each and the form in which
        they are sent."""
        parts = key.split("\n")
        for part in parts:
            secrets.register(part)
        if len(parts) > 1:
            secrets.register(b64encode(":".join(parts).encode()).decode())

    # ── adapters ────────────────────────────────────────────────────────────
    def _enable_banking(self) -> EnableBanking:
        from autodo.adapters.banks.enable_banking import EnableBanking

        with self._session() as session:
            app = session.bank_app(ENABLE_BANKING)
        if app is None or app[0] is None:
            raise ActionRefused("set up the connection to your bank first", "setup")
        return EnableBanking(app[0], app[1], self._net(ENABLE_BANKING), self._now().date())

    def _revolut(self, key: str) -> RevolutBusiness:
        from autodo.adapters.banks.revolut_business import RevolutBusiness

        return RevolutBusiness(key, self._net(REVOLUT), self._now().date())

    def _trading212(self, key: str) -> Trading212:
        from autodo.adapters.banks.trading212 import Trading212

        name, _, secret = key.partition("\n")
        return Trading212(name, secret, self._net(TRADING212), self._now().date())

    def _keyed(self, adapter: str, key: str) -> RevolutBusiness | Trading212:
        return self._trading212(key) if adapter == TRADING212 else self._revolut(key)

    def _source(self, connection: BankConnection) -> BankSource:
        if connection.adapter in KEYED:
            with self._session() as session:
                key = session.bank_secret(connection.id)
            if key is None:
                raise BankRefused(f"the key is gone; connect {connection.bank} again")
            return self._keyed(connection.adapter, key)
        return self._enable_banking()

    # ── setting up Enable Banking (SEB-001) ─────────────────────────────────
    def setup(self) -> Setup:
        with self._session() as session:
            app = session.bank_app(ENABLE_BANKING)
        if app is None:
            return Setup(False, None, None)
        return Setup(True, app[0], app[2])

    def start_setup(self, by: str) -> Setup:
        """The key pair, made once; only its public half is ever shown (SEB-001.a)."""
        from autodo.adapters.banks.enable_banking import make_key_pair

        with self._session() as session:
            if session.bank_app(ENABLE_BANKING) is None:
                private, public = make_key_pair()
                secrets.register(private)
                session.put_bank_app(
                    ENABLE_BANKING, private, public, self.instance.attribution(f"user:{by}")
                )
                session.add_event(
                    self.instance.attribution(f"user:{by}"), "bank", "bank.key_made", None, None
                )
        return self.setup()

    def set_app_id(self, by: str, app_id: str) -> Setup:
        app_id = app_id.strip()
        if not APP_ID.match(app_id):
            raise ActionRefused("that is not an application id", "app_id")
        with self._session() as session:
            if session.bank_app(ENABLE_BANKING) is None:
                raise ActionRefused("download the public key first", "setup")
            session.set_bank_app_id(ENABLE_BANKING, app_id.lower())
            session.add_event(
                self.instance.attribution(f"user:{by}"), "bank", "bank.app_saved", None, None
            )
        self._banks = None
        return self.setup()

    # ── the list of banks (CON-025) ─────────────────────────────────────────
    def choices(self) -> list[Choice]:
        """Every bank to choose from, those that take a key among them, by name."""
        listed: list[Choice] = [Choice(name, "", adapter) for adapter, name in KEYED.items()]
        if self.setup().ready:
            listed += self._live_banks()
        else:
            listed += [Choice(name, country, ENABLE_BANKING) for name, country in SUGGESTED]
        return sorted(listed, key=lambda c: (c.name.casefold(), c.country))

    def _live_banks(self) -> list[Choice]:
        now = self._now()
        if self._banks is not None and now - self._banks[0] < BANK_LIST_AGE:
            return self._banks[1]
        try:
            banks = self._enable_banking().banks()
        except (BankError, OSError) as exc:
            log.warning("the list of banks could not be read: %s", secrets.redact(str(exc)))
            return [Choice(name, country, ENABLE_BANKING) for name, country in SUGGESTED]
        found = [Choice(b.name, b.country, ENABLE_BANKING) for b in banks]
        self._banks = (now, found)
        return found

    def _resolve(self, name: str, country: str) -> Bank:
        """The bank on Enable Banking's list a choice means; one from the suggestions may need
        its country found."""
        from autodo.adapters.banks.enable_banking import Bank

        live = self._live_banks()
        exact = [c for c in live if c.name.casefold() == name.casefold()]
        same = [c for c in exact if c.country == country] or exact
        if len(same) == 1:
            return Bank(same[0].name, same[0].country)
        raise ActionRefused(f"{name} is not on the list of banks", "not_listed")

    # ── connecting (SEB-002, SRB-001, ST2-001) ───────────────────────────────────────
    def start(
        self, by: str, name: str, country: str, back: str, connection_id: int | None = None
    ) -> str:
        """The address to sign in at the bank; ``back`` is autodo's return address."""
        bank = self._resolve(name, country)
        state = random.token_urlsafe(24)
        valid_until = self._now() + timedelta(days=CONSENT_DAYS)
        with self._session() as session:
            session.add_bank_auth(
                state,
                bank.name,
                bank.country,
                connection_id,
                self.instance.attribution(f"user:{by}"),
            )
        try:
            return self._enable_banking().start(bank, valid_until.astimezone(UTC), state, back)
        except BankError as exc:
            raise ActionRefused(str(exc), "provider") from None

    def finish(self, by: str, address: str) -> BankConnection:
        """The return address, from the browser or pasted (SEB-002.a, .b); a state autodo did
        not make in the last 30 minutes is refused before any session is opened (SEB-002.c). A
        permission without an account to read is ended again (SEB-010)."""
        query = parse_qs(urlsplit(address.strip()).query)
        state = (query.get("state") or [""])[0]
        code = (query.get("code") or [""])[0]
        error = (query.get("error") or [""])[0]
        with self._session() as session:
            found = session.take_bank_auth(state, self._now() - SIGN_IN_MAX_AGE) if state else None
        if found is None:
            raise ActionRefused(
                "this address does not answer a sign-in autodo started in the last 30 minutes",
                "state",
            )
        if error or not code:
            raise ActionRefused("the bank did not give permission", "denied")
        _bank, country, renewing = found
        api = self._enable_banking()
        try:
            session_made = api.open_session(code)
        except BankError as exc:
            raise ActionRefused(str(exc), "provider") from None
        if not session_made.accounts:
            self._close(api, session_made.id)
            raise ActionRefused("Enable Banking passed on no accounts", "no_accounts")
        attribution = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            if renewing is not None:
                session.renew_bank_connection(renewing, session_made.id, session_made.valid_until)
                self._same_accounts(session, renewing, session_made.accounts)
                connection_id = renewing
                code_ = "bank.renewed"
            else:
                connection_id = session.add_bank_connection(
                    ENABLE_BANKING,
                    session_made.bank.name or _bank,
                    session_made.bank.country or country,
                    session_made.id,
                    None,
                    session_made.valid_until,
                    attribution,
                )
                for a in session_made.accounts:
                    session.add_bank_link(connection_id, a)
                code_ = "bank.connected"
            facts = {"bank": _bank, "until": session_made.valid_until.date().isoformat()}
            session.add_event(attribution, "bank", code_, facts, _bank)
            made = session.bank_connection(connection_id)
        assert made is not None  # noqa: S101 - made above
        if renewing is not None:
            self._settle_renewal(made)
        return made

    @staticmethod
    def _same_accounts(
        session: SqliteSession, connection_id: int, accounts: Sequence[BankAccount]
    ) -> None:
        """A new permission gives the accounts new ids: each keeps its area, matched by what tells
        it apart, and one that is new to the connection is left out until it has an area
        (SEB-005.b, SEB-009.b)."""
        found = session.bank_connection(connection_id)
        known = {(lk.key, lk.currency): lk for lk in (found.links if found else ())}
        for a in accounts:
            link = known.get((a.key, a.currency))
            if link is None:
                session.add_bank_link(connection_id, a)
            elif link.uid != a.uid:
                session.set_bank_link_uid(link.id, a.uid)

    def connect_key(
        self, by: str, bank: str, key: str, secret: str = "", connection_id: int | None = None
    ) -> BankConnection:
        """A read-only key, checked by reading the accounts first (SRB-001, ST2-001). With
        ``connection_id`` it replaces that connection's key, for the same accounts."""
        adapter = next((a for a, name in KEYED.items() if name == bank), None)
        if adapter is None:
            raise ActionRefused(f"{bank} does not take a key", "not_listed")
        key, secret = key.strip(), secret.strip()
        if not key or (adapter == TRADING212 and not secret):
            raise ActionRefused(f"paste the key from {bank}", "key_empty")
        if adapter == TRADING212:
            key = f"{key}\n{secret}"
        old = None if connection_id is None else self.connection(connection_id)
        if old is not None and old.adapter != adapter:
            raise ActionRefused("no such bank connection", "not_found")
        try:
            accounts = self._keyed(adapter, key).accounts()
        except BankRefused as exc:
            missing = getattr(exc, "permission", None)
            code = f"key_{missing}" if missing else "key_refused"
            raise ActionRefused(secrets.redact(str(exc)), code) from None
        except BankError as exc:
            raise ActionRefused(secrets.redact(str(exc)), "provider") from None
        self._hide(key)
        attribution = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            if old is None:
                made_id = session.add_bank_connection(
                    adapter, bank, "", None, key, None, attribution
                )
                for a in accounts:
                    session.add_bank_link(made_id, a)
                code = "bank.connected"
            else:
                known = {(link.key, link.currency) for link in old.links}
                if known.isdisjoint((a.key, a.currency) for a in accounts):
                    raise ActionRefused("the key belongs to another account", "key_other")
                made_id = old.id
                session.set_bank_secret(made_id, key)
                self._same_accounts(session, made_id, accounts)
                code = "bank.key_changed"
            session.add_event(attribution, "bank", code, {"bank": bank}, None)
            made = session.bank_connection(made_id)
        assert made is not None  # noqa: S101 - made above
        return made

    def set_areas(
        self, by: str, connection_id: int, areas: Mapping[int, int | None]
    ) -> BankConnection:
        """Each account's area, or ``None`` to leave it out (SEB-007)."""
        connection = self.connection(connection_id)
        known = {link.id for link in connection.links}
        for scope_id in {s for s in areas.values() if s is not None}:
            self.instance.scopes.scope(scope_id)
        with self._session() as session:
            for link_id, scope_id in areas.items():
                if link_id in known:
                    session.set_bank_link_scope(link_id, scope_id)
            facts = {
                "bank": connection.bank,
                "accounts": sum(s is not None for s in areas.values()),
            }
            session.add_event(
                self.instance.attribution(f"user:{by}"), "bank", "bank.areas", facts, None
            )
        return self.connection(connection_id)

    # ── reading ─────────────────────────────────────────────────────────────
    @staticmethod
    def adds_interest(connection: BankConnection) -> bool:
        """Whether the bank can add interest to the balance without a payment (SEB-011)."""
        from autodo.adapters.banks import enable_banking

        return (
            connection.adapter == ENABLE_BANKING
            and connection.bank in enable_banking.INTEREST_IN_BALANCE
        )

    def connections(self) -> list[BankConnection]:
        with self._session() as session:
            return session.bank_connections()

    def connection(self, connection_id: int) -> BankConnection:
        with self._session() as session:
            found = session.bank_connection(connection_id)
        if found is None or found.removed:
            raise ActionRefused("no such bank connection", "not_found")
        return found

    def ended(self, connection: BankConnection) -> bool:
        return connection.valid_until is not None and connection.valid_until <= self._now()

    def status(self, connection: BankConnection) -> Status:
        """``Needs you`` with its reason, or fine (CON-024, SEB-005)."""
        if self.ended(connection):
            return Status("ended", "ended")
        error = connection.last_error
        if error:
            code, _, rest = error.partition(" ")
            if code == "currency" and rest:
                currency, _, account = rest.partition(" ")
                return Status("needs_you", code, currency, account)
            return Status("needs_you", code)
        until = connection.valid_until
        if until is not None and until - self._now() <= RENEW_LEAD:
            return Status("needs_you", "ends")
        return Status("fine", None)

    def fetching(self) -> bool:
        """Whether the job is due: at night in the instance's time zone, with an account to fetch
        (SEB-003)."""
        with self._session() as session:
            zone = ZoneInfo(time_zone(session))
        if not NIGHT[0] <= self._now().astimezone(zone).hour < NIGHT[1]:
            return False
        return any(any(link.scope_id is not None for link in c.links) for c in self.connections())

    # ── fetching (SEB-003, SRB-002, ST2-002, LED-027, LED-029) ───────────────────────
    def fetch_all(self) -> str:
        """The nightly ``bank-fetch``: every connection whose permission has not ended."""
        done, failed, messages = 0, 0, list[str]()
        for connection in self.connections():
            if self.ended(connection) or not any(link.scope_id for link in connection.links):
                continue
            message = self.fetch(connection.id)
            if message is None:
                done += 1
            else:
                failed += 1
                messages.append(f"{connection.bank}: {message}")
        if failed:
            raise JobFailed("; ".join(messages))
        return f"{done} bank connections fetched"

    def fetch(self, connection_id: int, by: str | None = None) -> str | None:
        """Fetch one connection now; the reason it failed, or ``None`` (SEB-003.c)."""
        connection = self.connection(connection_id)
        if self.ended(connection):
            return "the permission at the bank has ended"
        now = self._now()
        try:
            self._fetch(connection, now, by)
        except (BankError, LedgerRejected, ActionRefused) as exc:
            reason = secrets.redact(str(exc))
            with self._session() as session:
                session.set_bank_fetched(connection.id, now, error_code(exc))
                session.add_event(
                    self.instance.attribution(f"user:{by}" if by else "assistant"),
                    "bank",
                    "bank.fetch_failed",
                    {"bank": connection.bank, "reason": reason},
                    None,
                )
            return reason
        with self._session() as session:
            session.set_bank_fetched(connection.id, now, None)
        return None

    def _fetch(self, connection: BankConnection, now: datetime, by: str | None) -> None:
        source = self._source(connection)
        today = now.date()
        by_scope: dict[int, list[tuple[BankLink, date | None, Any]]] = {}
        accounts = {(a.key, a.currency): a for a in self.instance.ledger.accounts()}
        for link in connection.links:
            if link.scope_id is None:
                continue
            account = accounts.get((link.key, link.currency))
            since = link.base_day
            if account is not None:
                with self._session() as session:
                    since = interest.ask_from(session, account, link)
            if since is None and link.kind != INVESTMENTS:
                since = today - timedelta(days=FIRST_FETCH_DAYS)
            got = source.fetch(link.account(), since)
            if _invests(link, account):
                shown = link.name or link.last4
                shown = f"the account ending in {link.last4}" if link.iban else shown
                fetches.check_currency(shown, got.balance, got.entries)
            by_scope.setdefault(link.scope_id, []).append((link, since, got))
        objects = ObjectStore(self.instance.backend, self.instance.keys)
        for scope_id, fetched in sorted(by_scope.items()):
            doc = fetches.document(
                connection.id,
                connection.bank,
                source.name,
                source.version,
                now,
                [(lk.account(), since, g.balance, g.entries, g.raw) for lk, since, g in fetched],
            )
            sha = objects.put(doc)
            label = fetches.read(doc).label
            done = self.instance.assistant.request(
                IMPORT,
                scope_id,
                {"object_sha": sha, "filename": label, "connection_id": connection.id},
                rs.reason("bank.fetched", self.instance.language(), bank=connection.bank),
                actor=f"user:{by}" if by else "assistant",
            )
            if done.error is not None:
                raise LedgerRejected(done.error)
            if done.state != "applied":
                continue
            with self._session() as session:
                for link, _since, got in fetched:
                    account = accounts.get((link.key, link.currency))
                    if link.base_day is None or _invests(link, account):
                        self._start(session, link, account, got)
                    session.set_bank_link_fetched(link.id, now)

    @staticmethod
    def _start(
        session: SqliteSession, link: BankLink, account: Account | None, got: Fetched
    ) -> None:
        """Count from this fetch on: an account's first, or each one of investments, whose value
        follows the market. Interest counted before stays counted (LED-029)."""
        counted = [] if account is None else session.bank_interest([account.id])
        before = sum(i.minor for i in counted if i.link_id == link.id)
        start = fetches.start_after(got.balance, got.entries) - before
        session.set_bank_link_start(link.id, start, got.balance.on)

    # ── renewing (SEB-005) ──────────────────────────────────────────────────
    def check(self) -> str:
        """The daily look: a todo two weeks before a permission ends, once (SEB-005.a)."""
        made = 0
        today = self._now().date()
        for connection in self.connections():
            until = connection.valid_until
            if until is None or connection.renew_todo_id is not None:
                continue
            if until.date() - RENEW_LEAD.days * timedelta(days=1) > today:
                continue
            scope_id = self._scope_of(connection)
            done = self.instance.assistant.request(
                CREATE,
                scope_id,
                {
                    "title": rs.reason(
                        "bank.renew", self.instance.language(), bank=connection.bank
                    ),
                    "due": until.date().isoformat(),
                    "source": RENEW_SOURCE,
                },
                rs.reason(
                    "bank.ends", self.instance.language(), bank=connection.bank, date=until.date()
                ),
            )
            todo = done.result.get("todo_id") if done.result else None
            if isinstance(todo, int):
                with self._session() as session:
                    session.set_bank_renew_todo(connection.id, todo)
                made += 1
        return f"{made} bank renewals"

    def _scope_of(self, connection: BankConnection) -> int:
        scopes = [link.scope_id for link in connection.links if link.scope_id is not None]
        if scopes:
            return scopes[0]
        return self.instance.scopes.scopes()[0].id

    def _settle_renewal(self, connection: BankConnection) -> None:
        todo_id = connection.renew_todo_id
        if todo_id is None:
            return
        with self._session() as session:
            todo = session.get_todo(todo_id)
            session.set_bank_renew_todo(connection.id, None)
        if todo is not None and todo.state is TodoState.OPEN:
            self.instance.assistant.request(
                DONE,
                todo.scope_id,
                {"todo_id": todo_id},
                rs.reason("bank.renewed", self.instance.language(), bank=connection.bank),
            )

    def _close(self, api: EnableBanking, session_id: str) -> None:
        try:
            api.close_session(session_id)
        except BankError as exc:
            log.warning("the session could not be ended: %s", secrets.redact(str(exc)))

    # ── removing (SEB-006) ──────────────────────────────────────────────────
    def remove(self, by: str, connection_id: int) -> None:
        """Ends the permission at the provider; the accounts and their payments stay."""
        connection = self.connection(connection_id)
        if connection.adapter == ENABLE_BANKING and connection.session_id:
            self._close(self._enable_banking(), connection.session_id)
        with self._session() as session:
            session.remove_bank_connection(connection.id, self._now())
            session.add_event(
                self.instance.attribution(f"user:{by}"),
                "bank",
                "bank.removed",
                {"bank": connection.bank},
                connection.bank,
            )


def _invests(link: BankLink, account: Account | None) -> bool:
    """Whether the bank or a user says an account holds investments (LED-033, LED-034)."""
    return INVESTMENTS in (link.kind, account.kind if account else None)
