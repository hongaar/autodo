"""The Papers screen's endpoints (ARC-017 to ARC-021, ARC-025): the shelf, a folder, one paper,
moving, removing and adding."""

from __future__ import annotations

from datetime import timedelta
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from autodo.adapters.web.api import _deps, _format
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api._events import events_following
from autodo.adapters.web.api.contracts import Done
from autodo.adapters.web.api.contracts.papers import (
    FOLDER_MAX,
    Added,
    CheckArea,
    Checked,
    Correction,
    FolderTile,
    FolderView,
    InboxLook,
    Move,
    Moved,
    PaperDetail,
    PaperRow,
    PapersHome,
    Removed,
)
from autodo.adapters.web.api.today import asking_about, todos_following
from autodo.adapters.web.security import DOWNLOAD_ONLY, FRAMED_BY_SELF
from autodo.archive import ActionRefused
from autodo.core.archive import papers as rules
from autodo.inbox import MAX_SIZE, InboxRefused
from autodo.instance import Instance
from autodo.papers import READ_KEYS, READ_KEYS_MORE, PapersService, where
from autodo.papers import Added as Got
from autodo.ports.archive import Document
from autodo.ports.inbox import InboxFile, InboxState

router = APIRouter()
SHOWN_TYPES = frozenset(
    {"application/pdf", "image/png", "image/jpeg", "image/gif", "image/webp", "text/plain"}
)
"""The types the browser may show from the app's own address: none of them runs code (WEB-003.d).
Any other file, such as a web page, a drawing or a script, is only downloaded."""


def _base_type(mime: str) -> str:
    return mime.split(";", 1)[0].strip().lower()


Inst = Annotated[Instance, Depends(_deps.instance)]
READ_ORDER = ("type", "who", "amount", "date", "end_date")
LOOK_DAYS = timedelta(days=7)
"""How long an Inbox folder file that needs a look stays on Papers (ARC-026)."""


def service(instance: Inst) -> PapersService:
    return PapersService(instance)


Papers = Annotated[PapersService, Depends(service)]


def _year(papers: PapersService, year: str | None) -> str | None:
    if not rules.check_year(year, papers.today()):
        raise ApiError(422, "invalid", {"year": "unknown"})
    return year


def _fact(doc: Document, language: str) -> str | None:
    if doc.amount_minor is not None and doc.currency:
        return _format.amount(doc.amount_minor, doc.currency, language)
    about = doc.end_date or doc.date
    return _format.day(about, language) if about else None


def _tile(tile: rules.Tile) -> FolderTile:
    return FolderTile(id=tile.id, name=tile.name, count=tile.count)


def _row(papers: PapersService, doc: Document, path: str | None = None) -> PaperRow:
    return PaperRow(
        id=str(doc.item_id),
        area=papers.area_of(doc.scope_id),
        title=doc.title,
        day=doc.date or doc.created_at.date(),
        folder=path if path is not None else papers.folder_path(doc),
        fact=_fact(doc, papers.instance.language()),
    )


@router.get("/papers", response_model=PapersHome)
def home(
    _user: _deps.User,
    papers: Papers,
    area: _deps.AreaFilter,
    year: Annotated[str | None, Query()] = None,
) -> PapersHome:
    today = papers.today()
    chosen = _year(papers, year)
    shelves = papers.shelves(area.chosen)
    fresh = rules.just_in([d for s in shelves for d in s.documents], today)
    return PapersHome(
        years=rules.years(today),
        folders=[_tile(t) for t in rules.tiles(shelves, [], chosen, today)],
        just_in=[_row(papers, d) for d in fresh],
        inbox=_looks(papers, area),
    )


def _looks(papers: PapersService, area: _deps.Areas) -> list[InboxLook]:
    """The Inbox folder files of the last 7 days that need a look, in the areas in view."""
    inbox = papers.instance.inbox
    since = papers.instance.clock() - LOOK_DAYS
    found: list[InboxLook] = []
    for row in inbox.looks(since):
        if not area.keeps(row.scope_id):
            continue
        docs = papers.instance.archive.documents_from(row.item_id)
        if row.state is InboxState.FAILED:
            found.append(_look(row, area, "not_added", statement=inbox.is_statement(row)))
        elif row.state is InboxState.WAITING:
            found.append(_look(row, area, "waiting"))
        elif docs:
            doc = docs[0]
            paper, folder = str(doc.item_id), papers.folder_path(doc)
            found.append(_look(row, area, "check", paper=paper, folder=folder))
    return found


def _look(
    row: InboxFile,
    area: _deps.Areas,
    kind: Literal["not_added", "check", "waiting"],
    *,
    statement: bool = False,
    paper: str | None = None,
    folder: str | None = None,
) -> InboxLook:
    return InboxLook(
        id=str(row.item_id),
        name=row.name,
        area=area.area_of(row.scope_id),
        kind=kind,
        statement=statement,
        paper=paper,
        folder=folder,
    )


@router.get("/papers/folders/{folder:path}", response_model=FolderView)
def folder(
    folder: str,
    _user: _deps.User,
    papers: Papers,
    area: _deps.AreaFilter,
    year: Annotated[str | None, Query()] = None,
) -> FolderView:
    today = papers.today()
    found = rules.place(papers.shelves(area.chosen), folder, _year(papers, year), today)
    if found is None:
        raise ApiError(404, "not_found")
    shown = found.papers[:FOLDER_MAX]
    return FolderView.model_validate(
        {
            "id": found.id,
            "name": found.name,
            "parent": None
            if found.parent is None
            else {"id": found.parent.id, "name": found.parent.name},
            "subfolders": [_tile(t) for t in found.subfolders],
            "papers": [_row(papers, d) for d in shown],
            "more": len(found.papers) - len(shown),
        }
    )


def _paper(papers: PapersService, paper: str) -> int:
    if not paper.isdigit():
        raise ApiError(404, "not_found")
    try:
        papers.instance.archive.document(int(paper))
    except ActionRefused:
        raise ApiError(404, "not_found") from None
    return int(paper)


def _read(key: str, value: object, language: str) -> str:
    text = str(value or "")
    if key in ("date", "end_date"):
        return _format.day(text, language)
    return text


def _detail(papers: PapersService, item_id: int) -> PaperDetail:
    opened = papers.opened(item_id)
    doc = opened.document
    names = {**READ_KEYS, **READ_KEYS_MORE}
    language = papers.instance.language()
    read: list[dict[str, str]] = []
    for key in READ_ORDER:
        if key == "amount":
            value = _fact(doc, language) if doc.amount_minor is not None else ""
        else:
            value = _read(key, opened.fields.get(names[key]), language)
        if value:
            read.append({"key": key, "value": value})
    shown = _base_type(doc.mime)
    kind = (
        "pdf"
        if shown == "application/pdf"
        else "image"
        if shown.startswith("image/") and shown in SHOWN_TYPES
        else "other"
    )
    warranty = papers.instance.warranties.of_thing(item_id)
    return PaperDetail.model_validate(
        {
            "warranty": (
                {"thing": warranty[0], "until": warranty[1].until, "by_law": warranty[1].by_law}
                if warranty is not None
                else None
            ),
            "row": _row(papers, doc, opened.folder),
            "file": f"/api/papers/{item_id}/file",
            "kind": kind,
            "read": read,
            "corrected": opened.corrected,
            "linked": [
                {"place": x.place, "id": str(x.item_id), "title": x.title} for x in opened.linked
            ],
            "questions": asking_about(papers.instance, item_id),
            "todos": todos_following(papers.instance, item_id),
            "events": events_following(papers.instance, item_id),
            "where": {
                "where": where(opened),
                "why": opened.why,
                "labels": [],
                "moved_to": None,
            },
            "keep_until": opened.keep_until,
            "folders": [
                {
                    "area": c.area,
                    "path": c.path,
                    "name": c.name,
                    "parent": c.parent,
                    "roomy": c.roomy,
                }
                for c in opened.folders
            ],
        }
    )


@router.get("/papers/added/{paper}", response_model=Added)
def added(paper: str, _user: _deps.User, papers: Papers) -> Added:
    if not paper.isdigit():
        raise ApiError(404, "not_found")
    try:
        return _added(papers.added(int(paper)))
    except ActionRefused:
        raise ApiError(404, "not_found") from None


@router.get("/papers/{paper}", response_model=PaperDetail)
def get(paper: str, _user: _deps.User, papers: Papers) -> PaperDetail:
    return _detail(papers, _paper(papers, paper))


@router.get("/papers/{paper}/file")
def file(paper: str, _user: _deps.User, papers: Papers) -> Response:
    """The paper's own file, shown in the browser, never rendered by autodo (design D4); only
    autodo itself may frame it (WEB-003.c). A type that could run code on the app's own address,
    such as a web page or a drawing, is only ever downloaded (WEB-003.d)."""
    doc, data = papers.instance.archive.content(_paper(papers, paper))
    kind = _base_type(doc.mime)
    if kind not in SHOWN_TYPES:
        name = quote(doc.filename or "paper", safe="")
        return Response(
            data,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{name}",
                "Cache-Control": "private, no-store",
                DOWNLOAD_ONLY: "1",
            },
        )
    return Response(
        data,
        media_type=kind,
        headers={
            "Content-Disposition": "inline",
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            FRAMED_BY_SELF: "1",
        },
    )


@router.put("/papers/{paper}/read/{key}", response_model=PaperDetail)
def correct(
    paper: str, key: str, body: Correction, user: _deps.User, papers: Papers
) -> PaperDetail:
    item_id = _paper(papers, paper)
    try:
        papers.correct(user, item_id, key, body.value)
    except ActionRefused:
        raise ApiError(422, "invalid", {"value": "invalid"}) from None
    return _detail(papers, item_id)


@router.put("/papers/{paper}/folder", response_model=Moved)
def move(paper: str, body: Move, user: _deps.User, papers: Papers) -> Moved:
    """Move a paper to a folder of its area or another (ARC-025, ARC-027); ``back`` undoes it."""
    item_id = _paper(papers, paper)
    if body.area is not None and papers.area_of(body.area) is None:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        came_from, area = papers.move(user, item_id, body.folder, body.area, body.back)
    except ActionRefused:
        raise ApiError(422, "invalid", {"folder": "invalid"}) from None
    return Moved(came_from=came_from, came_from_area=area, paper=_detail(papers, item_id))


@router.put("/papers/inbox/{file}/area", response_model=Checked)
def inbox_area(file: str, body: CheckArea, user: _deps.User, papers: Papers) -> Checked:
    """Answer which area an Inbox folder file is for; ``undo`` takes the answer back (ARC-026)."""
    if not file.isdigit():
        raise ApiError(404, "not_found")
    if papers.area_of(body.area) is None:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        done = papers.instance.inbox.check(user, int(file), body.area, body.undo)
    except InboxRefused:
        raise ApiError(409, "conflict") from None
    return Checked(came_from=done.came_from, mark=done.mark or "")


@router.delete("/papers/{paper}", response_model=Removed)
def remove(paper: str, user: _deps.User, papers: Papers) -> Removed:
    """Remove a paper through ``archive.remove``, undoable (ARC-025, ARC-012)."""
    item_id = _paper(papers, paper)
    try:
        action = papers.remove(user, item_id)
    except ActionRefused:
        raise ApiError(409, "kept") from None
    return Removed(action=str(action))


@router.post("/papers/removed/{action}/undo", response_model=Done)
def undo_remove(action: str, user: _deps.User, papers: Papers) -> Done:
    try:
        papers.undo_remove(user, int(action))
    except (ValueError, ActionRefused):
        raise ApiError(409, "conflict") from None
    return Done()


def _added(got: Got) -> Added:
    return Added(
        id=str(got.item_id),
        state=got.state,
        area=got.area,
        folder=got.folder,
        paper=None if got.paper is None else str(got.paper),
        error=got.error,
    )


@router.post("/papers", response_model=Added)
async def add(
    request: Request,
    background: BackgroundTasks,
    user: _deps.User,
    papers: Papers,
    area: _deps.AreaFilter,
    name: Annotated[str, Query(min_length=1, max_length=200)],
) -> Added:
    """Add a paper: the body is the file. It goes into the file inbox and is read and filed
    after the answer, so the answer says ``reading`` (ARC-020)."""
    data = await request.body()
    if not data:
        raise ApiError(422, "invalid", {"body": "missing"})
    if len(data) > MAX_SIZE:
        raise ApiError(422, "invalid", {"body": "too_large"})
    mime = request.headers.get("content-type", "")
    try:
        got = await run_in_threadpool(papers.add, user, name, mime, data, area.chosen)
    except ActionRefused:
        raise ApiError(422, "invalid", {"body": "refused"}) from None
    if got.state == "reading":
        background.add_task(papers.read, got.item_id)
    return _added(got)
