"""Synthetic data in every table, for the backup/restore round trip (constitution P8).

:func:`fill` puts the synthetic world (``tools/world``, the seed the UI preview uses) into an
instance, then adds a few rows to each table the world leaves empty, through the store the app
writes them with. A step that adds a table adds its rows here, in the part for its area, so the
round-trip test keeps covering everything (``tests/integration/test_round_trip.py``).
Synthetic only (constitution P2).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import select

from autodo.adapters.sqlite import tables as t
from autodo.core.ledger.interest import Reported
from autodo.core.memory.update import ADD_RULE
from autodo.core.net_worth import ASSET, HOLDING_KIND
from autodo.core.objects import ObjectStore
from autodo.ports.banks import BankAccount
from autodo.ports.categories import Limit
from autodo.ports.inbox import InboxState
from autodo.ports.llm import Attempt, ServiceFields
from autodo.ports.mail import MailboxRecord
from autodo.ports.net_worth import Payee
from autodo.ports.scopes import MemorySummary, Outcome
from autodo.ports.statements import INVESTMENTS
from autodo.ports.store import Attribution, PhoneRecord
from tools.world import fill as fill_world
from tools.world import load

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

MAY_BE_EMPTY: dict[str, str] = {}
"""Tables the round trip lets stay empty, each with the reason. Keep it empty if you can."""

USER = "alex"
NOTE = "synthetic round-trip row"


def _first(session: SqliteSession, column: Any) -> Any:
    found = session.c.execute(select(column).order_by(column).limit(1)).scalar()
    assert found is not None, f"the world has no {column}"
    return found


class _Seed:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.at = instance.clock()
        self.by = Attribution(USER, instance.instance_id, self.at)

    def item(self, session: SqliteSession, kind: str, title: str) -> int:
        return session.add_item(self.scope(session), kind, title, "user", USER, self.by)

    def scope(self, session: SqliteSession) -> int:
        return int(_first(session, t.scope.c.id))

    # ── one part per area ───────────────────────────────────────────────────
    def assistant(self, s: SqliteSession) -> None:
        scope = self.scope(s)
        s.set_autonomy(scope, "file_document", "ask", self.by)
        s.visit_briefing(USER, self.at)
        conversation = self.item(s, "conversation", NOTE)
        s.add_conversation(conversation, USER, "chat", self.by)
        s.add_message(conversation, "user", "A synthetic question.", "done", self.by)
        subject = int(_first(s, t.subject.c.item_id))
        s.add_alias(subject, "Synthetic alias", None)

    def memory(self, s: SqliteSession) -> None:
        scope = self.scope(s)
        s.add_charter(scope, "A synthetic charter for the round trip.", self.by)
        episode = s.add_episode(scope, None, NOTE, "synthetic", Outcome.APPROVED, self.by)
        rule = "A synthetic rule."
        proposal = s.add_proposal(
            scope, ADD_RULE, None, rule, "synthetic", (episode,), 900, "c1", 1, self.by
        )
        rule_item = self.item(s, "rule", rule)
        s.add_rule(rule_item, rule, proposal, self.by)
        s.set_memory_run(scope, episode)
        s.set_summary(MemorySummary(scope, "A synthetic summary.", (rule_item,), self.at, "c1"))
        mail = int(_first(s, t.mail_message.c.item_id))
        s.remember_example(
            scope, "triage", mail, "news@example.com", "example.com", {"k": "v"}, "keep", self.by
        )
        s.set_tuning_option(scope, "triage", "threshold", "careful", self.by)

    def followups(self, s: SqliteSession) -> None:
        s.set_calendar_feed(USER, "0" * 64, None, self.at)
        s.add_phone(PhoneRecord("phone-1", USER, "Pixel 8", "1" * 64, self.at), self.by)
        s.set_tailscale_key("tskey-" + "auth-test-round-trip", self.by)
        s.set_card_press("synthetic-card", "later", self.by, self.at + timedelta(days=1))
        fact = int(_first(s, t.memory_fact.c.item_id))
        todo = int(_first(s, t.todo.c.item_id))
        s.add_deadline_todo(fact, todo, None, self.at)

    def money(self, s: SqliteSession) -> None:
        scope = self.scope(s)
        start = self.at - timedelta(hours=1)
        fetch = s.add_fx_fetch("ecb", "1", start, self.at, "synthetic", b"<x/>", ok=True)
        s.add_fx_rates(fetch, "ecb", [("USD", date(2026, 11, 30), Decimal("1.0500"))])
        holding = self.item(s, HOLDING_KIND, "Synthetic savings")
        s.add_holding(holding, ASSET, "EUR")
        s.add_valuation(holding, date(2026, 11, 30), 100000, None, None, NOTE, None, USER, self.at)
        broker = Payee("name:example broker", "Example Broker")
        s.set_hand_account(holding, INVESTMENTS, 90000, date(2026, 11, 30), [broker])
        s.set_vat_period_length(scope, "quarter", self.by)
        s.add_vat_entry(scope, "2026-Q4", "1d", 1000, 210, self.by)
        transaction = int(_first(s, t.bank_transaction.c.item_id))
        document = int(_first(s, t.document.c.item_id))
        s.add_dismissed(transaction, document, self.by)
        groceries = s.category_by_key("groceries")
        assert groceries is not None
        s.put_category_rule("name:synthetic grocer", groceries.id, self.by)
        s.put_limit(scope, groceries.id, Limit(scope, groceries.id, 50000, "EUR"), self.by)
        s.put_bank_app("enable-banking", "synthetic private", "synthetic public", self.by)
        s.add_bank_auth("synthetic-state", "Fakebank", "NL", None, self.by)
        until = self.at + timedelta(days=180)
        bank = s.add_bank_connection(
            "enable-banking", "Fakebank", "NL", "s-1", None, until, self.by
        )
        iban = str(_first(s, t.bank_account.c.iban))
        link = s.add_bank_link(bank, BankAccount("acc-1", iban, "EUR", "Current account"))
        s.set_bank_link_scope(link, scope)
        row = int(_first(s, t.bank_statement.c.id))
        s.add_entry_source(transaction, row, 1)
        account = int(_first(s, t.bank_account.c.id))
        s.set_interest_in(account, "balance")
        s.add_bank_interest(account, link, Reported(row, date(2026, 11, 30), 100035), 35, self.by)

    def mail(self, s: SqliteSession) -> None:
        connection = int(_first(s, t.mail_connection.c.id))
        mail = int(_first(s, t.mail_message.c.item_id))
        scope = self.scope(s)
        s.save_mailbox(MailboxRecord(connection, "INBOX", 1, 10, 1, self.at))
        s.add_location(connection, "INBOX", 1, 10, mail)
        action = int(_first(s, t.action.c.id))
        s.link_mail_action(action, mail)
        s.add_waiting(mail, connection, scope, "move_mail", {}, "synthetic", "INBOX", action)

    def inbox(self, s: SqliteSession) -> None:
        data = b"synthetic inbox file"
        sha = ObjectStore(self.instance.backend, self.instance.keys).put(data)
        s.add_inbox_file(
            self.item(s, "inbox_file", "scan.pdf"),
            "scan.pdf",
            "upload",
            None,
            USER,
            len(data),
            None,
            sha,
            "application/pdf",
            self.at,
            False,
            InboxState.WAITING,
        )

    def search(self, s: SqliteSession) -> None:
        s.search_put_vector(int(_first(s, t.todo.c.item_id)), "synthetic", "0" * 64, [0.1, 0.2])

    def llm(self, s: SqliteSession) -> None:
        fields = ServiceFields("Synthetic", "openai_compatible", "http://127.0.0.1:1/v1", "", True)
        service = s.add_service(fields, None, None, self.by)
        s.add_attempts(
            [
                Attempt(
                    call_id="c1",
                    workload="triage",
                    service_id=service,
                    service_name="Synthetic",
                    host="127.0.0.1",
                    model="m",
                    outcome="ok",
                    schema_valid=True,
                    confidence_pm=900,
                    latency_ms=5,
                    tokens_in=1,
                    tokens_out=1,
                    cost_micro=0,
                    egress=False,
                    fields=(),
                    body_sha256="0" * 64,
                    names_hidden=None,
                    actor=USER,
                    instance_id=self.instance.instance_id,
                    at=self.at,
                )
            ]
        )
        s.add_wait("c2", "triage", "synthetic", USER, self.instance.instance_id, self.at)

    def parts(self) -> list[Callable[[SqliteSession], None]]:
        return [
            self.assistant,
            self.memory,
            self.followups,
            self.money,
            self.mail,
            self.inbox,
            self.search,
            self.llm,
        ]


def fill(instance: Instance) -> None:
    """The world, then a row in each table the world leaves empty."""
    fill_world(instance, load())
    seed = _Seed(instance)
    for part in seed.parts():
        with instance.store.session() as session:
            part(session)
