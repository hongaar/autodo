"""Synthetic data and the inventory of pages behind the login, for the web UI tests.

``inventory`` lists every page a logged-in user can open. ``tests/integration/web/test_ui.py``
checks
it against the app's routes, so a new page that isn't listed here fails the suite instead of
escaping the shell, glossary and accessibility checks.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path

from autodo.adapters.llm.fake import FakeFactory
from autodo.core.mail.parse import headers
from autodo.core.objects import ObjectStore
from autodo.health import HealthService
from autodo.instance import Instance
from autodo.mail import ADAPTER_VERSION
from autodo.ports.mail import NewMail
from tests.fixtures.instance import PASSWORD, claim
from tests.fixtures.llm import LOCAL_URL, SUMMARY
from tests.fixtures.synthetic.assistant import EXAMPLE
from tests.fixtures.synthetic.camt import camt053, january
from tests.fixtures.synthetic.mail import message
from tests.integration.web.conftest import Site, _site  # pyright: ignore[reportPrivateUsage]

SUMMARISE = dataclasses.replace(
    SUMMARY,
    name="example.summarise",
    description="Summarises a synthetic message (tests only).",
)


@dataclass(frozen=True)
class Ids:
    household: int
    garden: int
    example_bv: int
    letter: int
    subject: int
    action: int
    conversation: int
    connection: int
    mailbox: int
    mail: int
    todo: int
    document: int
    account: int
    transaction: int
    holding: int


def populate(instance: Instance) -> Ids:
    """Two top-level scopes and a child, an item, a subject, a proposal, a chat and a model."""
    scopes = instance.scopes
    household = scopes.add_scope("alex", "Household", None).id
    garden = scopes.add_scope("alex", "Garden", household).id
    example_bv = scopes.add_scope("alex", "Example BV", None).id
    scopes.set_charter("alex", household, "A synthetic family of four.")
    scopes.add_fact("alex", household, "Bin day is Tuesday")
    letter = scopes.add_item("user:alex", household, "document", "A synthetic letter", "user")
    car = instance.subjects.create("user:alex", household, "Family car", "car")
    assert car is not None
    instance.subjects.link("user:alex", letter, car, "about")
    assistant = instance.assistant
    assistant.set_level("alex", household, "example.tag", "suggest")
    done = assistant.request(
        "example.tag",
        household,
        {"item_id": letter, "tag": "urgent"},
        "A synthetic reason.",
        context_items=(letter,),
    )
    assert done.action_id is not None
    conversation = instance.chat.start("alex", household, "A synthetic question")
    llm = instance.llm
    if llm.registry.get(SUMMARISE.name) is None:
        llm.registry.register(SUMMARISE)
    connection = llm.add_connection(
        "alex", "laptop-ollama", "openai_compatible", LOCAL_URL, "m", "local", "", "", ""
    )
    mailbox, mail = _mail(instance, household)
    todo, document = _followups(instance, household, mail)
    account, transaction = _ledger(instance, example_bv)
    holding = _net_worth(instance, household)
    _vat(instance, example_bv, mail)
    return Ids(
        household,
        garden,
        example_bv,
        letter,
        car,
        done.action_id,
        conversation,
        connection.id,
        mailbox,
        mail,
        todo,
        document,
        account,
        transaction,
        holding,
    )


def _ledger(instance: Instance, example_bv: int) -> tuple[int, int]:
    """A January statement imported into ``Example BV`` by ``alex`` (LED-013)."""
    done = instance.ledger.upload("alex", example_bv, "statement-2027-01.xml", camt053(january()))
    account = done.accounts[0].account_id
    first = instance.ledger.transactions(account)[0]
    return account, first.item_id


def _net_worth(instance: Instance, household: int) -> int:
    """A savings account with a value and a pension in ``Household``, by ``alex`` (NW-001)."""
    service = instance.net_worth
    savings = service.add_holding("alex", household, "Example Savings", "asset", "EUR")
    service.record("alex", savings, "2026-11-30", "EUR", "5000.00")
    pension = service.add_holding("alex", household, "Example Pension Fund", "pension", "EUR")
    service.record(
        "alex", pension, "2026-11-30", "EUR", payout="12000.00", payout_from="2055-07-01"
    )
    return savings


def _vat(instance: Instance, example_bv: int, mail: int) -> None:
    """``Example BV`` files VAT returns, with a sale and a purchase in the quarter of the clock
    (VAT-001, VAT-008)."""
    instance.scopes.set_modules("alex", example_bv, False, ["vat"])
    store = ObjectStore(instance.backend, instance.keys)
    for n, (counterparty, amount, direction, net, vat) in enumerate(
        (
            ("Example Customer", "1210.00", "sales", 100000, 21000),
            ("Example Plumbing", "123.45", "purchase", 10202, 2143),
        )
    ):
        content = f"%PDF-1.4 synthetic VAT invoice {n}".encode()
        done = instance.assistant.request(
            "archive.file",
            example_bv,
            {
                "source_item": mail,
                "file_key": f"vat:{n}",
                "filename": f"invoice-2026-{n + 1:03d}.pdf",
                "mime": "application/pdf",
                "object_sha": store.put(content),
                "size": len(content),
                "fields": {
                    "type": "invoice",
                    "title": f"Invoice 2026-{n + 1:03d}",
                    "date": f"2026-11-{n + 12}",
                    "counterparty": counterparty,
                    "amount": amount,
                    "currency": "EUR",
                },
                "vat": {
                    "direction": direction,
                    "lines": [{"rate_bp": 2100, "kind": "domestic", "net": net, "vat": vat}],
                },
            },
            actor="user:alex",
        )
        assert done.result is not None, done.error


def _followups(instance: Instance, household: int, mail: int) -> tuple[int, int]:
    """A todo that follows up the mail and its PDF filed as an invoice, both by ``alex``."""
    assistant = instance.assistant
    todo = assistant.request(
        "todo.create",
        household,
        {"title": "Collect the parcel", "due": "2026-12-03", "follows_up": mail},
        actor="user:alex",
    )
    for name in ("Housing", "Insurance"):
        instance.archive.create_folder("alex", household, None, name)
    content = b"%PDF-1.4 synthetic"
    fields = {"type": "invoice", "title": "Delivery note", "amount": "12.50", "currency": "EUR"}
    filed = assistant.request(
        "archive.file",
        household,
        {
            "source_item": mail,
            "file_key": "1:synthetic",
            "filename": "delivery-note.pdf",
            "mime": "application/pdf",
            "object_sha": ObjectStore(instance.backend, instance.keys).put(content),
            "size": len(content),
            "fields": fields,
            "folder": "Housing",
        },
        actor="user:alex",
    )
    assert todo.result is not None and filed.result is not None
    return int(todo.result["todo_id"]), int(filed.result["document_id"])


def _mail(instance: Instance, household: int) -> tuple[int, int]:
    """A mailbox that is never swept, and one synthetic mail stored as a sweep would."""
    mailbox = instance.mail.add_connection(
        "alex", "home-mail", "127.0.0.1", "1143", "starttls", "alex@example.com",
        "mail-test-pass-0123", str(household), True,
    )  # fmt: skip
    raw = message(
        "Your parcel is on its way",
        text="Hello Alex,\n\nYour synthetic parcel arrives on Tuesday.\n",
        attachments=(("delivery-note.pdf", "application/pdf", b"%PDF-1.4 synthetic"),),
    )
    head = headers(raw)
    sha = ObjectStore(instance.backend, instance.keys).put(raw)
    by = instance.attribution("job:mail-sweep")
    with instance.store.session() as session:
        batch = session.add_batch(f"mail:{mailbox.id}", ADAPTER_VERSION, by)
        item = session.add_mail(
            NewMail(
                mailbox.id, household, f"message-id:{head.message_id}", sha, head.message_id,
                ADAPTER_VERSION, batch, head.date, head.sender, head.recipients, head.cc,
                head.subject, head.date, len(raw), False,
            ),
            head.subject,
            "mail:home-mail",
            by,
        )  # fmt: skip
        session.add_location(mailbox.id, "INBOX", 1, 7, item)
    return mailbox.id, item


# Pages that existed before friendly-ui (UIX-002.a: same URL, at most two clicks from Home).
def existing(ids: Ids) -> list[str]:
    return [
        "/",
        "/proposals",
        "/conversations",
        f"/conversations/{ids.conversation}",
        "/subjects",
        f"/subjects/{ids.subject}",
        f"/items/{ids.letter}",
        "/scopes",
        f"/scopes/{ids.household}",
        f"/scopes/{ids.garden}",
        f"/scopes/{ids.household}/memory",
        f"/scopes/{ids.household}/tuning",
        f"/scopes/{ids.household}/context",
        f"/scopes/{ids.household}/interview",
        "/settings",
        "/users",
        "/connections",
        f"/connections/{ids.connection}",
        "/workloads",
        "/tools",
        "/scores",
        "/keys",
        "/audit",
        "/actions",
        f"/actions/{ids.action}",
        "/egress",
        "/health",
        "/whats-new",
        "/tls",
    ]


NEW = [
    "/account",
    "/settings/cloud",
    "/settings/cloud/replace",
    "/settings/assistant",
    "/jump",
    "/search",
]


def rehaul_pages(ids: Ids) -> list[str]:
    """Pages added by ui-rehaul: the Assistant, This computer and an area's settings."""
    return ["/assistant", "/settings/computer", f"/scopes/{ids.household}/settings"]


def mail_pages(ids: Ids) -> list[str]:
    return ["/mail", f"/mail/{ids.mail}", "/mailboxes", f"/mailboxes/{ids.mailbox}"]


def followup_pages(ids: Ids) -> list[str]:
    return [
        "/todos",
        f"/todos/{ids.todo}",
        "/deadlines",
        "/documents",
        f"/documents?scope={ids.household}",
        f"/documents/{ids.document}",
        "/inbox",
        "/ledger",
        f"/ledger/accounts/{ids.account}",
        f"/ledger/transactions/{ids.transaction}",
        "/ledger/reconcile",
        "/net-worth",
        f"/net-worth/holdings/{ids.holding}",
        "/exchange-rates",
        "/ledger/vat",
    ]


def inventory(ids: Ids) -> list[str]:
    return existing(ids) + NEW + mail_pages(ids) + followup_pages(ids) + rehaul_pages(ids)


# GET routes that are not pages of the shell: login and setup flows, files and streams.
NOT_PAGES = {
    "/login",
    "/recovery",
    "/setup",
    "/healthz",
    "/jump.json",
    "/mailboxes/find-host",  # JSON for the Proton Bridge preset (CON-013)
    "/settings/recovery-key",  # only while a new key waits for confirmation
    "/settings/backups",  # the old address of Cloud storage; redirects there (CFG-006.c)
    "/welcome/cloud",  # the setup wizard's cloud storage step, right after the sheet (CFG-001)
    "/welcome/updates",  # the setup wizard's updates step, after cloud storage (REL-017)
    "/tls/autodo-ca.pem",
    "/tls/autodo-ca.crt",
    "/chat/stream/{raw}",
    "/chat/panel",  # the chat panel's body, loaded into every page (CHT-008)
    "/chat/history",  # the chat panel's history (CHT-009)
    "/mail/{raw}/attachments/{index}",  # a file download (MIN-008.a)
    "/documents/{raw}/file",  # a file download (ARC-005)
    "/documents/{raw}/ocr",  # the OCRed PDF, a file download (ARC-010)
    "/calendar/{name}",  # the calendar feed, for calendar apps (CAL-002)
    "/todos.ics",  # the calendar download (CAL-004)
    "/ledger/transactions/{raw}/file",  # a statement file download (LED-011.a)
    "/ledger/statements/{raw}/file",  # a statement file download (NW-008.a)
    "/ledger/vat.csv",  # a VAT return download (VAT-014)
    "/exchange-rates/fetches/{raw}/response",  # a fetch's answer as received (FX-003.a)
    # only while a preview is kept (TUN-008)
    "/scopes/{raw}/tuning/{workload}/preview/{preview_id}",
}

# Templated routes and the inventory entry that stands for each.
TEMPLATES = {
    "/scopes/{raw}": "/scopes/",
    "/scopes/{raw}/context": "/context",
    "/scopes/{raw}/interview": "/interview",
    "/scopes/{raw}/memory": "/memory",
    "/scopes/{raw}/tuning": "/tuning",
    "/scopes/{raw}/settings": "/scopes/",
    "/connections/{raw}": "/connections/",
    "/actions/{raw}": "/actions/",
    "/items/{raw}": "/items/",
    "/subjects/{raw}": "/subjects/",
    "/conversations/{raw}": "/conversations/",
    "/mail/{raw}": "/mail/",
    "/mailboxes/{raw}": "/mailboxes/",
    "/todos/{raw}": "/todos/",
    "/documents/{raw}": "/documents/",
    "/ledger/accounts/{raw}": "/ledger/accounts/",
    "/ledger/transactions/{raw}": "/ledger/transactions/",
    "/net-worth/holdings/{raw}": "/net-worth/holdings/",
}


def seeded_site(root: Path) -> tuple[Site, Ids]:
    """A claimed instance under ``root`` with ``alex``, ``sam`` and the page inventory's data.

    The caller closes ``site.instance``. Used by the UI browser tests and the UI preview.
    """
    claimed = claim(root / "state", llm_factory=FakeFactory(), modules=(EXAMPLE,))
    claimed.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    site = _site(instance, claimed.clock, claimed.recovery_key)
    site.logged_in()  # unlocks the vault
    site.health = HealthService(instance).run
    return site, populate(instance)
