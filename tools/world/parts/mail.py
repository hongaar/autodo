"""The world's mail, sorted as Mail shows it (redesign-mail, MTR-020 to MTR-023).

Each mail is stored as the sweep would leave it: placed in its area and triaged, with its gist.
Mail that needs you is linked to the todo of its card, which the ``today`` part made, and mail
the world shows as put away is put away by the user. The mailbox it came from is tied to another
computer, so this instance never connects to it.
Synthetic only (constitution P2): ``.example`` senders.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from autodo.core.assistant.links import CONFIRMED
from autodo.core.mail import triage as tr
from autodo.core.mail.rules import ConnectionFields
from autodo.core.objects import ObjectStore
from autodo.core.todos.rules import FOLLOWS_UP
from autodo.ports.mail import NewMail, Security, Triage
from tests.fixtures.synthetic.mail import message

if TYPE_CHECKING:
    from autodo.instance import Instance

ELSEWHERE = "world-elsewhere"
"""The computer the world's mailbox is tied to: not this one, so it is never swept."""
CATEGORY = {"needs_you": tr.ACTION, "for_reading": tr.FYI, "put_away": tr.FYI}
PDF = b"%PDF-1.4 synthetic world attachment"


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    user = world["user"]
    areas = {a["key"]: a["name"] for a in world["areas"]}
    scopes = {a.name: a.id for a in instance.scopes.areas()}
    titles = {c["id"]: c["title"] for c in world["cards"]}
    todos = {(t.scope_id, t.title): t.item_id for t in instance.todos.todos()}
    objects = ObjectStore(instance.backend, instance.keys)
    at = instance.attribution(f"user:{login}")
    first = scopes[areas[world["mail"][0]["area"]]]
    with instance.store.session() as session:
        connection = session.add_mail_connection(
            ConnectionFields(
                "Mail", "imap.example.com", 993, Security.TLS, user["email"], first, False
            ),
            "synthetic",
            ELSEWHERE,
            at,
        )
        batch = session.add_batch(f"mail:{connection}", "world", at)
    for mail in world["mail"]:
        scope = scopes[areas[mail["area"]]]
        when = datetime.fromisoformat(mail["at"]).replace(tzinfo=UTC)
        sender = f"{mail['from']} <{mail['address']}>"
        raw = message(
            mail["subject"],
            sender=sender,
            to=f"{user['name']} <{user['email']}>",
            message_id=f"<{mail['id']}@world.example>",
            date=when,
            text="\n\n".join(mail["body"]) + "\n",
            attachments=tuple((a["name"], "application/pdf", PDF) for a in mail["attachments"]),
        )
        sha = objects.put(raw)
        card = titles.get(mail["card"] or "", mail["card"])
        todo = todos.get((scope, card)) if card else None
        if card and todo is None:
            todo = instance.todos.add(login, scope, card)
        with instance.store.session() as session:
            item = session.add_mail(
                NewMail(
                    connection,
                    scope,
                    f"world:{mail['id']}",
                    sha,
                    None,
                    "world",
                    batch,
                    when,
                    sender,
                    user["email"],
                    "",
                    mail["subject"],
                    when,
                    len(raw),
                    False,
                ),
                mail["subject"],
                f"mail:{connection}",
                at,
            )
            session.add_triage(Triage(item, connection, "pending", False, True, False, True), when)
            session.save_triage(
                Triage(
                    item,
                    connection,
                    "done",
                    placed=True,
                    categorise=True,
                    tidy=False,
                    seen=True,
                    category=CATEGORY[mail["folder"]],
                    confidence_pm=900,
                    reason=mail["why"],
                    triaged_at=when,
                    gist=mail["short"],
                )
            )
            if todo is not None:
                session.add_link(todo, item, FOLLOWS_UP, 1000, CONFIRMED, at)
            if mail["folder"] == "put_away":
                session.put_mail_away(item, when, login)
