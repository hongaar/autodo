"""Papers (screens.md 5): add a paper, folders by kind with a year switch, just in, one opened."""

from __future__ import annotations

from datetime import date
from typing import Literal

from autodo.adapters.web.api.contracts import Endpoint, Model
from autodo.adapters.web.api.contracts._common import Fact, Link, WhereAndWhy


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


class PapersHome(Model):
    years: list[str]
    folders: list[FolderTile]
    just_in: list[PaperRow]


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
    where: WhereAndWhy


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
    Endpoint("papers.add", "POST", "/papers", Added, query=AddQuery),
    Endpoint("papers.added", "GET", "/papers/added/{paper}", Added),
]
