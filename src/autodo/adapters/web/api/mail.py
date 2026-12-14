"""Mail (screens.md 4, MTR-020 to MTR-023): three folders, a mail opened, read and put away.

Nothing here writes to a mailbox: putting away is local to autodo (redesign-mail D3) and a reply
starts in the person's own mail app.
"""

from __future__ import annotations

from email.utils import parseaddr
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts._common import WhereAndWhy
from autodo.adapters.web.api.contracts.mail import (
    Attachment,
    Block,
    Counts,
    Folder,
    MailDetail,
    MailList,
    MailRow,
    MoveArea,
    MovedArea,
    Run,
    Webmail,
)
from autodo.core.mail import parse
from autodo.core.mail import triage as tr
from autodo.find import sender_name
from autodo.instance import Instance
from autodo.mail import ActionRefused, MailView, ShelfRefused, Shelved
from autodo.ports.assistant import State

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]
PROTON = "https://mail.proton.me/u/0/all-mail/"
"""A message in Proton Mail on the web, by its Proton id (``X-Pm-Internal-Id``, MTR-026.a)."""
GMAIL = "https://mail.google.com/mail/"
"""Gmail on the web; a message is found by its Message-ID (MTR-026.b)."""


def _sender(raw: str) -> tuple[str, str]:
    """The sender's name (or the site of the address) and the address."""
    return sender_name(raw), parseaddr(raw)[1]


def _row(found: Shelved, areas: _deps.Areas) -> MailRow:
    return MailRow(
        id=str(found.mail.item_id),
        area=areas.area_of(found.mail.scope_id),
        sender=_sender(found.mail.sender)[0],
        at=found.at,
        summary=found.line,
        on_today=found.card is not None,
    )


def _shelved(instance: Instance, mail: str) -> Shelved:
    if not mail.isdigit():
        raise ApiError(404, "not_found")
    try:
        found = instance.mail.shelved(int(mail))
    except ActionRefused:
        raise ApiError(404, "not_found") from None
    if found.folder is None:
        raise ApiError(404, "not_found")
    return found


def _where(view: MailView) -> WhereAndWhy:
    """Where it was put: its scope, the labels and folder the mailbox tools applied (MTR-022)."""
    applied = [a for a in view.actions if a.state is State.APPLIED]
    labels = [str(a.inputs["label"]) for a in applied if a.tool == tr.LABEL and "label" in a.inputs]
    moved = [str(a.inputs["to"]) for a in applied if a.tool == tr.MOVE and "to" in a.inputs]
    triage = view.triage
    why = (triage.reason or triage.review) if triage else None
    return WhereAndWhy(
        where=view.scope, why=why or "", labels=labels, moved_to=moved[-1] if moved else None
    )


def _webmail(view: MailView, instance: Instance) -> Webmail | None:
    """The address that opens the mail in its mailbox's web mail (MTR-026)."""
    if view.webmail == "proton":
        found = parse.header(instance.mail.raw(view.mail.item_id), "X-Pm-Internal-Id")
        if found:
            return Webmail(name="Proton Mail", url=PROTON + quote(found, safe=""))
    elif view.webmail == "gmail" and view.mail.message_id:
        message_id = view.mail.message_id.strip().removeprefix("<").removesuffix(">")
        return Webmail(
            name="Gmail",
            url=f"{GMAIL}?authuser={quote(view.account, safe='')}"
            f"#search/{quote('rfc822msgid:' + message_id, safe='')}",
        )
    return None


@router.get("/mail", response_model=MailList)
def listing(
    _user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    folder: Annotated[Folder, Query()] = "needs_you",
) -> MailList:
    rows = [r for r in instance.mail.shelf() if areas.keeps(r.mail.scope_id)]
    count = {
        f: sum(1 for r in rows if r.folder == f) for f in ("needs_you", "for_reading", "put_away")
    }
    return MailList(
        counts=Counts(**count),
        rows=[_row(r, areas) for r in rows if r.folder == folder],
        noise=instance.mail.noise_count(rows),
    )


@router.get("/mail/{mail}", response_model=MailDetail)
def opened(mail: str, _user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> MailDetail:
    found = _shelved(instance, mail)
    assert found.folder is not None  # noqa: S101 - _shelved refuses noise
    view = instance.mail.view(found.mail.item_id)
    papers = {d.filename: str(d.item_id) for d in view.documents}
    subject = found.mail.subject
    return MailDetail(
        row=_row(found, areas),
        folder=found.folder,
        address=_sender(found.mail.sender)[1],
        subject=subject if subject.lower().startswith("re:") else f"Re: {subject}",
        in_short=view.triage.gist if view.triage and view.triage.gist else None,
        card=found.card,
        card_id=found.card_id,
        body=[
            Block(kind=b.kind, runs=[Run(text=r.text, href=r.href) for r in b.runs], label=b.label)
            for b in view.reading
        ],
        webmail=_webmail(view, instance),
        attachments=[
            Attachment(name=a.filename, paper=papers.get(a.filename))
            for a in view.attachments
            if a.filename and not a.inline
        ],
        where=_where(view),
        can_put_away=found.folder == "for_reading",
    )


@router.post("/mail/{mail}/put-away", response_model=Done)
def put_away(mail: str, user: _deps.User, instance: Inst) -> Done:
    found = _shelved(instance, mail)
    try:
        instance.mail.put_away(user, found.mail.item_id)
    except ShelfRefused as exc:
        raise ApiError(409, exc.code) from None
    return Done()


@router.put("/mail/{mail}/area", response_model=MovedArea)
def move(mail: str, body: MoveArea, user: _deps.User, instance: Inst) -> MovedArea:
    """Move a mail to another area with its todos and papers (MTR-028); ``back`` undoes it."""
    found = _shelved(instance, mail)
    if body.area not in {a.id for a in instance.scopes.areas()}:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        came_from = instance.mail.move_area(user, found.mail.item_id, body.area, back=body.back)
    except ActionRefused as exc:
        raise ApiError(409, "refused", {"area": str(exc)}) from None
    return MovedArea(came_from_area=came_from)


@router.post("/mail/{mail}/undo", response_model=Done)
def undo(mail: str, user: _deps.User, instance: Inst) -> Done:
    found = _shelved(instance, mail)
    instance.mail.take_back(user, found.mail.item_id)
    return Done()
