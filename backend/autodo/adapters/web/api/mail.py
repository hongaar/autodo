"""Mail (screens.md 4, MTR-020 to MTR-023, MTR-039, MTR-042): four folders, a mail opened, put away.

Nothing here writes to a mailbox: putting away is local to autodo (redesign-mail D3) and a reply
starts in the person's own mail app.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from autodo import mail as mail_service
from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api._events import events_following
from autodo.adapters.web.api._mailtext import blocks, sender, webmail
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts._common import WhereAndWhy
from autodo.adapters.web.api.contracts.mail import (
    AlwaysAway,
    Answered,
    Attachment,
    Counts,
    EndWait,
    Folder,
    MadeTodo,
    MailDetail,
    MailIds,
    MailKind,
    MailList,
    MailRow,
    MoveArea,
    MovedArea,
    NoTodo,
    PutAway,
    Waits,
)
from autodo.adapters.web.api.today import asking_about, todos_following
from autodo.core.mail import triage as tr
from autodo.instance import Instance
from autodo.mail import TODO_CREATE, ActionRefused, MailView, ShelfRefused, Shelved
from autodo.ports.assistant import State
from autodo.ports.mail import Triage

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]


def _row(found: Shelved, areas: _deps.Areas) -> MailRow:
    who = found.mail.recipients if found.sent else found.mail.sender
    return MailRow(
        id=str(found.mail.item_id),
        area=areas.area_of(found.mail.scope_id),
        sender=sender(who)[0],
        at=found.at,
        subject=found.mail.subject,
        summary=found.line,
        on_today=found.card is not None and found.later is None,
        on_today_from=found.later,
        sent=found.sent,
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


def _where(view: MailView, language: str) -> WhereAndWhy:
    """Where it was put: its scope, the labels and folder the mailbox tools applied (MTR-022)."""
    applied = [a for a in view.actions if a.state is State.APPLIED]
    labels = [str(a.inputs["label"]) for a in applied if a.tool == tr.LABEL and "label" in a.inputs]
    moved = [str(a.result["to"]) for a in applied if a.tool == tr.MOVE and a.result]
    triage = view.triage
    why = triage.reason if triage else None
    if triage and triage.review and not why:
        why = tr.reason("unsure", language)
    return WhereAndWhy(
        where=view.scope, why=why or "", labels=labels, moved_to=moved[-1] if moved else None
    )


@router.get("/mail", response_model=MailList)
def listing(
    _user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    folder: Annotated[Folder, Query()] = "needs_you",
) -> MailList:
    rows = [r for r in instance.mail.shelf() if areas.keeps(r.mail.scope_id)]
    count = {
        f: sum(1 for r in rows if r.folder == f)
        for f in ("needs_you", "for_reading", "waiting", "put_away")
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
    questions = asking_about(instance, found.mail.item_id)
    make = instance.assistant.tool(TODO_CREATE).name_code
    todo_asked = any(q.proposal is not None and q.proposal.code == make for q in questions)
    return MailDetail(
        row=_row(found, areas),
        folder=found.folder,
        address=sender(found.mail.sender)[1],
        subject=subject if subject.lower().startswith("re:") else f"Re: {subject}",
        in_short=view.triage.gist if view.triage and view.triage.gist else None,
        todos=todos_following(instance, found.mail.item_id),
        events=events_following(instance, found.mail.item_id),
        questions=questions,
        asks_kind=found.card is not None and found.card_id is None,
        body=blocks(view),
        webmail=webmail(view, instance),
        attachments=[
            Attachment(name=a.filename, paper=papers.get(a.filename))
            for a in view.attachments
            if a.filename and not a.inline
        ],
        where=_where(view, instance.language()),
        can_put_away=found.folder == "for_reading",
        can_make_todo=found.card is None
        and not found.sent
        and not todo_asked
        and instance.mail.can_make_todo(found.mail.item_id),
        no_todo=_no_todo(view.triage),
        waits=_waits(instance, found),
    )


def _no_todo(triage: Triage | None) -> NoTodo:
    """Why a mail has no todo (MTR-053)."""
    if triage is None or triage.category != tr.ACTION:
        return "nothing"
    if triage.no_todo == tr.TODOS_OFF:
        return "off"
    if triage.extract is None or triage.extract == mail_service.FINISHED:
        return "not_found"
    return "unread"


def _waits(instance: Instance, found: Shelved) -> Waits | None:
    wait = instance.mail.waiting_for(found.mail.item_id)
    if wait is None or found.folder != "waiting":
        return None
    return Waits(since=wait.sent_at, ask=wait.ask, follow_up_days=instance.mail.follow_up_days())


@router.post("/mail/{mail}/put-away", response_model=Done)
def put_away(mail: str, user: _deps.User, instance: Inst) -> Done:
    found = _shelved(instance, mail)
    try:
        instance.mail.put_away(user, found.mail.item_id)
    except ShelfRefused as exc:
        raise ApiError(409, exc.code) from None
    return Done()


def _ids(mails: list[str]) -> list[int]:
    return [int(m) for m in mails if m.isdigit()]


@router.post("/mail/put-away", response_model=PutAway)
def put_all_away(body: MailIds, user: _deps.User, instance: Inst) -> PutAway:
    """Put all away (MTR-042): the mails the list showed; one no longer for reading stays."""
    done = instance.mail.put_all_away(user, _ids(body.mails))
    return PutAway(put_away=[str(i) for i in done])


@router.post("/mail/take-back", response_model=Done)
def take_all_back(body: MailIds, user: _deps.User, instance: Inst) -> Done:
    """Undo Put all away (MTR-042)."""
    for item_id in _ids(body.mails):
        try:
            instance.mail.take_back(user, item_id)
        except ActionRefused:
            continue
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


@router.post("/mail/{mail}/todo", response_model=MadeTodo)
def make_todo(mail: str, user: _deps.User, instance: Inst) -> MadeTodo:
    """Make a todo from this (MTR-033): autodo writes one todo from the mail and learns from it."""
    found = _shelved(instance, mail)
    try:
        made = instance.mail.make_todo(user, found.mail.item_id)
    except ActionRefused:
        raise ApiError(409, "refused") from None
    return MadeTodo(action=made.action_id, was=made.was, events=list(made.events))


@router.post("/mail/{mail}/todo/undo", response_model=Done)
def unmake_todo(mail: str, body: MadeTodo, user: _deps.User, instance: Inst) -> Done:
    """Undo Make a todo from this (MTR-033.b)."""
    found = _shelved(instance, mail)
    try:
        undo = mail_service.MadeTodo(body.action, body.was, tuple(body.events))
        instance.mail.unmake_todo(user, found.mail.item_id, undo)
    except ActionRefused:
        raise ApiError(409, "refused") from None
    return Done()


@router.post("/mail/{mail}/always-away", response_model=AlwaysAway)
def always_away(mail: str, user: _deps.User, instance: Inst) -> AlwaysAway:
    """Always put mail like this away (MTR-044): the mail becomes noise, and autodo learns it."""
    found = _shelved(instance, mail)
    try:
        done = instance.mail.always_away(user, found.mail.item_id)
    except ShelfRefused as exc:
        raise ApiError(409, exc.code) from None
    return _undo(done)


def _undo(done: mail_service.AlwaysAway) -> AlwaysAway:
    return AlwaysAway(
        was=done.was,
        before=list(done.before),
        had_example=done.had_example,
        review=done.review,
        reason=done.reason,
    )


@router.post("/mail/{mail}/always-away/undo", response_model=Done)
def always_away_undo(mail: str, body: AlwaysAway, user: _deps.User, instance: Inst) -> Done:
    """Undo Always put mail like this away (MTR-044) or the answer nothing (MTR-047): the mail is
    noise now, in no folder."""
    if not mail.isdigit():
        raise ApiError(404, "not_found")
    undo = mail_service.AlwaysAway(
        body.was, tuple(body.before), body.had_example, body.review, body.reason
    )
    try:
        instance.mail.always_away_undo(user, int(mail), undo)
    except ActionRefused:
        raise ApiError(409, "refused") from None
    return Done()


@router.put("/mail/{mail}/kind", response_model=Answered)
def kind(mail: str, body: MailKind, user: _deps.User, instance: Inst) -> Answered:
    """Which kind of mail is this, answered on the mail: it corrects the category (MTR-030.b)."""
    found = _shelved(instance, mail)
    if found.card is None or found.card_id is not None:
        raise ApiError(409, "refused")
    try:
        if body.kind == tr.NOISE:
            return Answered(undo=_undo(instance.mail.answer_nothing(user, found.mail.item_id)))
        instance.mail.set_category(user, found.mail.item_id, body.kind)
    except ActionRefused:
        raise ApiError(409, "refused") from None
    return Answered()


@router.put("/mail/{mail}/wait", response_model=Done)
def end_wait(mail: str, body: EndWait, user: _deps.User, instance: Inst) -> Done:
    """They answered, or no answer needed: the wait ends (MTR-039)."""
    found = _shelved(instance, mail)
    try:
        instance.mail.end_wait(user, found.mail.item_id, body.ended)
    except ShelfRefused as exc:
        raise ApiError(409, exc.code) from None
    return Done()


@router.post("/mail/{mail}/wait/undo", response_model=Done)
def wait_undo(mail: str, user: _deps.User, instance: Inst) -> Done:
    """Undo They answered or No answer needed: it waits again (MTR-039)."""
    found = _shelved(instance, mail)
    try:
        instance.mail.take_back_wait(user, found.mail.item_id)
    except ShelfRefused as exc:
        raise ApiError(409, exc.code) from None
    return Done()
