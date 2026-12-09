"""Papers (screens.md 5): add a paper, folders by kind with a year switch, just in, a paper opened."""

from __future__ import annotations

from datetime import date
from typing import Literal

from autodo.adapters.web.api.contracts import Endpoint, Model
from autodo.adapters.web.api.contracts._common import Fact, Link, WhereAndWhy


class PapersQuery(Model):
    area: int | None = None
    year: str | None = None
    """``"2026"``, ``"2025"``, ``"older"``; none for all years."""


class FolderTile(Model):
    id: str
    name: str
    count: int


class PaperRow(Model):
    id: str
    area: int | None
    title: str
    day: date
    folder: str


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
    subfolders: list[FolderTile]
    papers: list[PaperRow]


class PaperDetail(Model):
    row: PaperRow
    file: str
    """The address of the page or PDF under ``/api/papers/{paper}/file``."""
    kind: Literal["pdf", "image"]
    read: list[Fact]
    linked: list[Link]
    where: WhereAndWhy


class Correction(Model):
    value: str


class Added(Model):
    id: str
    state: Literal["reading", "filed", "refused"]
    folder: str | None


ENDPOINTS = [
    Endpoint("papers.home", "GET", "/papers", PapersHome, query=PapersQuery),
    Endpoint("papers.folder", "GET", "/papers/folders/{folder}", FolderView, query=PapersQuery),
    Endpoint("papers.get", "GET", "/papers/{paper}", PaperDetail),
    Endpoint("papers.correct", "PUT", "/papers/{paper}/read/{key}", PaperDetail, body=Correction),
    Endpoint("papers.add", "POST", "/papers", Added),
    Endpoint("papers.added", "GET", "/papers/added/{paper}", Added),
]
