"""Mail (screens.md 4, MTR-020 to MTR-023): three folders, a mail opened, read and put away.

Nothing here writes to a mailbox: putting away is local to autodo (redesign-mail D3) and a reply
starts in the person's own mail app.
"""

from __future__ import annotations

from email.utils import parseaddr
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts._common import WhereAndWhy
from autodo.adapters.web.api.contracts.mail import (
    Attachment,
    Counts,
    Folder,
    MailDetail,
    MailList,
    MailRow,
)
from autodo.core.mail import triage as tr
from autodo.find import sender_name
from autodo.instance import Instance
from autodo.mail import ActionRefused, MailView, ShelfRefused, Shelved
from autodo.ports.assistant import State

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]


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
    parts = [view.scope]
    if labels:
        parts.append("labelled " + ", ".join(labels))
    if moved:
        parts.append("moved to " + moved[-1])
    triage = view.triage
    why = (triage.reason or triage.review) if triage else None
    return WhereAndWhy(where=", ".join(parts), why=why or "")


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
        in_short=found.line,
        card=found.card,
        body=view.body,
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


@router.post("/mail/{mail}/undo", response_model=Done)
def undo(mail: str, user: _deps.User, instance: Inst) -> Done:
    found = _shelved(instance, mail)
    instance.mail.take_back(user, found.mail.item_id)
    return Done()
