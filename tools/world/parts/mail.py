"""The world's mail, sorted as Mail shows it (redesign-mail, MTR-020 to MTR-023).

Each mail is stored as the sweep would leave it: placed in its area and triaged, with its gist.
Mail the world shows as put away is put away by the user. The todo of a mail's card is made by
the Today part, which links it to the mail. The mailbox it came from is tied to another computer,
so this instance never connects to it. Synthetic only (constitution P2): ``.example`` senders.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from autodo.core.mail import triage as tr
from autodo.core.mail import waiting as wt
from autodo.core.mail.rules import ConnectionFields
from autodo.core.objects import ObjectStore
from autodo.mail import ACTOR
from autodo.ports.mail import NewMail, Security, Triage, Wait
from tests.fixtures.synthetic.mail import message
from tests.fixtures.synthetic.pdf import pdf
from tools.world.parts import made

if TYPE_CHECKING:
    from autodo.instance import Instance

ELSEWHERE = "world-elsewhere"
"""The computer the world's mailbox is tied to: not this one, so it is never swept."""
CATEGORY = {"needs_you": tr.ACTION, "for_reading": tr.FYI, "put_away": tr.FYI, "waiting": None}
PDF = pdf("Synthetic world attachment")


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    user = world["user"]
    areas = {a["key"]: a["name"] for a in world["areas"]}
    scopes = {a.name: a.id for a in instance.scopes.areas()}
    mails = made(world, "mail")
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
        sent = mail["folder"] == "waiting"  # a mail Alex sent, waiting for an answer (MTR-036)
        other = f"{mail['from']} <{mail['address']}>"
        me = f"{user['name']} <{user['email']}>"
        sender, to = (me, other) if sent else (other, me)
        raw = message(
            mail["subject"],
            sender=sender,
            to=to,
            message_id=f"<{mail['id']}@world.example>",
            date=when,
            text="\n\n".join(mail["body"]) + "\n",
            attachments=tuple((a["name"], "application/pdf", PDF) for a in mail["attachments"]),
        )
        sha = objects.put(raw)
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
                    to,
                    "",
                    mail["subject"],
                    when,
                    len(raw),
                    False,
                ),
                mail["subject"],
                f"mail:{connection}",
                replace(instance.attribution(ACTOR), at=when),
            )
            session.add_triage(
                Triage(item, connection, "pending", False, not sent, False, True), when
            )
            session.save_triage(
                Triage(
                    item,
                    connection,
                    "done",
                    placed=True,
                    categorise=not sent,
                    tidy=False,
                    seen=True,
                    category=CATEGORY[mail["folder"]],
                    confidence_pm=900,
                    reason=mail["why"],
                    triaged_at=when,
                    gist=mail["short"],
                )
            )
            if mail["folder"] == "put_away":
                session.put_mail_away(item, when, login)
            if sent:
                session.add_reply_wait(item, connection, when)
                session.save_reply_wait(
                    Wait(item, connection, wt.WAITING, when, mail["ask"], mail["why"])
                )
        mails[mail["id"]] = item


def shop_mail(instance: Instance, area: str = "Household") -> int:
    """A shop's mail from a Proton Mail mailbox, with no gist, long tracking links and labels with
    their values (MTR-027.a); it lands in For reading. Synthetic only: ``.example`` addresses."""
    scope = next(a.id for a in instance.scopes.areas() if a.name == area)
    objects = ObjectStore(instance.backend, instance.keys)
    at = instance.attribution("user:world")
    when = instance.clock()
    track = (
        "https://shop.example/gp/r.html?C=25NDE17QUA1UD&K=3E1EKGR217H5G&M=urn:rtn:msg:" + "7" * 120
    )
    html = (
        "<div style='display:none;max-height:0'>Your parcel is on its way &zwnj;&#847;</div>"
        "<table><tr><td><h1>Your parcel is on its way</h1>"
        "<p>Hi Alex, your order left our warehouse today.</p>"
        "<table><tr><td>Arriving</td><td>Tuesday 15 December</td></tr>"
        "<tr><td>Order</td><td>4031-7720</td></tr></table>"
        f"<p>You can <a href='{track}&a=track'>track your parcel</a> at any time.</p>"
        f"<p><a href='{track}&a=orders'>Your orders</a> · "
        f"<a href='{track}&a=account'>Your account</a></p>"
        "<img src='https://tracker.example/p.gif'></td></tr></table>"
    )
    subject = "Your parcel is on its way"
    raw = message(
        subject,
        sender="Webshop Noord <orders@webshop.example>",
        message_id="<parcel@webshop.example>",
        date=when,
        text=None,
        html=html,
        headers={"X-Pm-Internal-Id": "world-parcel=="},
    )
    sha = objects.put(raw)
    with instance.store.session() as session:
        connection = session.add_mail_connection(
            ConnectionFields(
                "Proton", "127.0.0.1", 1143, Security.STARTTLS, "alex@example.com", scope, False,
                "proton",
            ),
            "synthetic",
            ELSEWHERE,
            at,
        )  # fmt: skip
        batch = session.add_batch(f"mail:{connection}", "world", at)
        item = session.add_mail(
            NewMail(
                connection, scope, "world:parcel", sha, None, "world", batch, when,
                "Webshop Noord <orders@webshop.example>", "alex@example.com", "", subject, when,
                len(raw), False,
            ),
            subject,
            f"mail:{connection}",
            at,
        )  # fmt: skip
        session.add_triage(Triage(item, connection, "pending", False, True, False, True), when)
        session.save_triage(
            Triage(
                item, connection, "done", placed=True, categorise=True, tidy=False, seen=True,
                category=tr.FYI, confidence_pm=900, reason="A shipping notice, nothing to do.",
                triaged_at=when,
            )
        )  # fmt: skip
    return item
