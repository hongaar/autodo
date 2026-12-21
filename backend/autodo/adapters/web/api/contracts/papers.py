"""Papers (screens.md 5): add a paper, folders by kind with a year switch, just in, one opened,
moved or removed."""

from __future__ import annotations

from datetime import date
from typing import Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model
from autodo.adapters.web.api.contracts._common import EventLine, Fact, Link, WhereAndWhy
from autodo.adapters.web.api.contracts.today import Card


class PapersQuery(Model):
    area: int | None = None
    year: str | None = None
    """``"2026"``, ``"2025"``, ``"older"``; none for all years (ARC-018)."""


class FolderTile(Model):
    id: str
    """The folder's path without case, ``bills/energy``: the same folder in every area."""
    name: str
    count: int
    """Papers of the chosen year in it and below it, in the areas in view (ARC-017)."""


class PaperRow(Model):
    id: str
    area: int | None
    title: str
    day: date
    """The paper's date, or the day it was filed when it has none (ARC-018)."""
    folder: str
    """Its folder's path, ``Bills / Energy``."""
    fact: str | None
    """One fact, already written: the amount, or else the date it is about (ARC-019)."""


class InboxLook(Model):
    """A file from the Inbox folder that needs a look (ARC-026)."""

    id: str
    """The inbox file."""
    name: str
    area: int | None
    kind: Literal["not_added", "check", "waiting"]
    statement: bool
    """For ``not_added``: whether it is a bank statement, so it could not go to Money."""
    paper: str | None
    """For ``check``: the paper it became."""
    folder: str | None
    """For ``check``: that paper's folder, ``Letters / Municipality``."""


class PapersHome(Model):
    years: list[str]
    folders: list[FolderTile]
    just_in: list[PaperRow]
    inbox: list[InboxLook]
    """Files from the Inbox folder of the last 7 days that need a look, newest first."""


class FolderParent(Model):
    id: str
    name: str


class FolderView(Model):
    id: str
    name: str
    parent: FolderParent | None
    """The folder above it; none for a top folder, whose way back is the home."""
    subfolders: list[FolderTile]
    papers: list[PaperRow]
    """In it and below it, newest first, at most ``FOLDER_MAX``."""
    more: int
    """How many papers did not fit."""


ReadKey = Literal["type", "who", "amount", "date", "end_date", "title"]


class FolderChoice(Model):
    """A folder it can be moved to, area by area, each listed depth first (ARC-025, ARC-027)."""

    area: int
    path: str
    """``Bills / Energy``."""
    name: str
    parent: str | None
    """The path of the folder it sits in; none at the top."""
    roomy: bool
    """A new folder may go inside it (folders are at most 3 deep)."""


class PaperWarranty(Model):
    """The warranty of the thing an invoice or receipt is about (WRT-003)."""

    thing: str
    """The person or thing, as What I know names it."""
    until: date
    by_law: bool
    """Two years after the day it was bought, the legal minimum."""


class PaperDetail(Model):
    row: PaperRow
    file: str
    """The address of the page or PDF under ``/api/papers/{paper}/file``."""
    kind: Literal["pdf", "image", "other"]
    read: list[Fact]
    """What was read in it; each ``key`` is a :data:`ReadKey`, empty ones left out."""
    corrected: list[ReadKey]
    """The keys of ``read`` a user corrected (ARC-021)."""
    linked: list[Link]
    questions: list[Card]
    """The question cards on Today about it, answered right on the paper (BRF-025)."""
    todos: list[Card]
    """The open todos that follow it up, as Today cards, done right on the paper (ARC-030.a)."""
    events: list[EventLine]
    """The events that follow it up: planned, Maybe or cancelled, by date (ARC-040.a)."""
    where: WhereAndWhy
    keep_until: date | None
    """For a business record still kept, until when: it can't be removed before (ARC-012)."""
    folders: list[FolderChoice]
    """Where it can be moved, in every area (ARC-025, ARC-027)."""
    warranty: PaperWarranty | None = None
    """For an invoice or receipt about a thing with a warranty (WRT-003)."""


class Move(Model):
    folder: str | None = None
    """``Bills / Energy``: an existing folder of the area, or one new folder inside one. None
    keeps its folder path, made in the other area where missing (ARC-027)."""
    area: int | None = None
    """Another area to move it to (ARC-027); none keeps its own."""
    back: bool = False
    """Undo a move: the folder is made again if the move tidied it away (ARC-023)."""


class Moved(Model):
    came_from: str
    """The folder it was in, ``Bills / Energy``, to move it back with ``back``."""
    came_from_area: int
    """The area it was in, to move it back with ``back``."""
    paper: PaperDetail


class CheckArea(Model):
    area: int
    """The area it is for: its own keeps it there, another moves it with its papers (ARC-026)."""
    undo: str | None = None
    """To undo an answer: the ``mark`` it returned; ``area`` is then the area it came from."""


class Checked(Model):
    came_from: int
    """The area it was in, to undo with ``undo``."""
    mark: str


class Removed(Model):
    action: str
    """The removal in the action log, to undo it (ARC-025)."""


class Correction(Model):
    value: str


class AddQuery(Model):
    name: str
    """The file's name; the body is the file itself."""
    area: int | None = None


class Added(Model):
    id: str
    state: Literal["reading", "filed", "duplicate", "failed"]
    area: int | None
    folder: str | None
    """Where it was filed, ``Bills / Energy``."""
    paper: str | None
    """The paper it became, or for ``duplicate`` the earlier paper."""
    error: str | None
    """For ``failed``: ``failed`` or ``needs_review``."""


FOLDER_MAX = 50

ENDPOINTS = [
    Endpoint("papers.home", "GET", "/papers", PapersHome, query=PapersQuery),
    Endpoint("papers.folder", "GET", "/papers/folders/{folder}", FolderView, query=PapersQuery),
    Endpoint("papers.get", "GET", "/papers/{paper}", PaperDetail),
    Endpoint("papers.file", "GET", "/papers/{paper}/file", None),
    Endpoint("papers.correct", "PUT", "/papers/{paper}/read/{key}", PaperDetail, body=Correction),
    Endpoint("papers.move", "PUT", "/papers/{paper}/folder", Moved, body=Move),
    Endpoint("papers.remove", "DELETE", "/papers/{paper}", Removed),
    Endpoint("papers.undo_remove", "POST", "/papers/removed/{action}/undo", Done),
    Endpoint("papers.add", "POST", "/papers", Added, query=AddQuery),
    Endpoint("papers.inbox_area", "PUT", "/papers/inbox/{file}/area", Checked, body=CheckArea),
    Endpoint("papers.added", "GET", "/papers/added/{paper}", Added),
]
