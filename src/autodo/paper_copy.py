"""The readable copy of the papers (ARC-014 to ARC-016, change papers-folder).

When a user picked a place, the instance holding the write lease keeps a copy of every document
there as its original file. ``this_computer`` is the folder the launcher mounted at ``/papers``
and is kept by the ``paper-copy`` job every minute; ``drive`` is ``autodo papers`` next to the
vault folder in the connected cloud storage and is kept at the end of each ``sync``. The copy is
one-way: nothing is read back, and only files autodo wrote are replaced or removed (ARC-015). It
is not a backup; the encrypted cloud copy stays the only one (P8).
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any, Literal

from autodo.adapters.storage.papers_dir import PapersDir
from autodo.core.archive import copy
from autodo.ports.storage import PapersFolder, StorageError, papers_of

if TYPE_CHECKING:
    from autodo.core.archive.folders import Tree
    from autodo.instance import Instance

log = logging.getLogger(__name__)
COPY_TO = "papers.copy_to"
WRITTEN = "papers.copy_written"
JOB = "paper-copy"
Place = Literal["nowhere", "drive", "this_computer"]
PLACES: tuple[Place, ...] = ("nowhere", "drive", "this_computer")
CONFIRM_UNENCRYPTED = "confirm_unencrypted"
WHAT_IT_MEANS = (
    "The copy there is not encrypted: anyone who can open that place can read your papers. "
    "The encrypted backup stays the only backup."
)
"""What a user is told before a place is set (ARC-016); the frontend has its own words."""


class CopyRefused(Exception):
    """A change to the copy that is refused; ``code`` is stable (API-003)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class PaperCopyService:
    def __init__(self, instance: Instance, folder: PapersDir | None = None) -> None:
        self.instance = instance
        self.folder = folder or PapersDir()

    # ── the setting (ARC-016) ───────────────────────────────────────────────
    def place(self) -> Place:
        with self.instance.store.session() as session:
            found = session.get_setting(COPY_TO)
        return found if found in PLACES else "nowhere"  # type: ignore[return-value]

    def set_place(
        self, by: str, place: str, *, confirm: bool = False, remove: bool = False
    ) -> None:
        """Pick where the copy is kept. A place needs ``confirm``, given after the user was told
        that the copy is not encrypted; ``nowhere`` leaves the files, or with ``remove`` takes
        away every file autodo wrote. Both are audited."""
        if place not in PLACES:
            raise CopyRefused("unknown")
        if place != "nowhere" and not confirm:
            raise CopyRefused(CONFIRM_UNENCRYPTED)
        old = self.place()
        if place == old:
            return
        target = self.target(old)
        if remove and target is not None:
            for path in self._written(old):
                target.papers_remove(path)
        actor = f"user:{by}"
        at = self.instance.attribution(actor)
        with self.instance.store.session() as session:
            session.set_setting(COPY_TO, place, at)
            session.set_setting(WRITTEN, json.dumps({"place": place, "files": {}}), at)
        if place == "nowhere":
            what = "removed the copies it wrote" if remove else "left the copies where they are"
            summary = f"{by} stopped the readable copy of the papers; autodo {what}"
        else:
            summary = f"{by} keeps a readable, unencrypted copy of the papers in {place}"
        self.instance.record(actor, "setting", summary)

    # ── where it goes ───────────────────────────────────────────────────────
    def target(self, place: Place | None = None) -> PapersFolder | None:
        """The place's folder, or ``None`` when it can't be reached now."""
        place = place or self.place()
        if place == "this_computer":
            return self.folder if self.folder.mounted() else None
        if place == "drive":
            cloud = self.instance.cloud
            if not cloud.connected():
                return None
            return papers_of(cloud.backend())
        return None

    def _written(self, place: Place) -> dict[str, copy.Written]:
        with self.instance.store.session() as session:
            raw = session.get_setting(WRITTEN)
        data: dict[str, Any] = json.loads(raw) if raw else {}
        if data.get("place") != place:
            return {}
        files: dict[str, list[str]] = data.get("files") or {}
        return {p: copy.Written(str(v[0]), str(v[1])) for p, v in files.items()}

    def _save(self, place: Place, written: dict[str, copy.Written]) -> None:
        files = {p: [w.sha, w.fingerprint] for p, w in sorted(written.items())}
        at = self.instance.attribution(f"job:{JOB}")
        with self.instance.store.session() as session:
            session.set_setting(WRITTEN, json.dumps({"place": place, "files": files}), at)

    def sources(self) -> list[copy.Source]:
        scopes = self.instance.scopes
        names = {s.id: s.name for s in scopes.scopes()}
        archive = self.instance.archive
        found: list[copy.Source] = []
        trees: dict[int, Tree] = {}
        for doc in archive.documents():
            area = scopes.path(doc.scope_id)[0]
            tree = trees.get(doc.scope_id) or trees.setdefault(
                doc.scope_id, archive.tree(doc.scope_id)
            )
            folders = (
                tuple(tree.name(i) for i in tree.chain(doc.folder_id))
                if doc.folder_id in tree.folders
                else ()
            )
            found.append(
                copy.Source(
                    doc.item_id,
                    names.get(area, "?"),
                    folders,
                    doc.title,
                    doc.filename,
                    doc.mime,
                    doc.object_sha,
                )
            )
        return found

    # ── keeping it (ARC-014, ARC-015) ───────────────────────────────────────
    def update(self) -> str:
        """Bring the copy in line with the archive; a job's one-line result."""
        place = self.place()
        if place == "nowhere":
            return "the readable copy of the papers is off"
        target = self.target(place)
        if target is None:
            return f"the place for the copy ({place}) can't be reached now"
        written = self._written(place)

        def foreign(path: str) -> bool:
            return path not in written and target.papers_fingerprint(path) is not None

        want = copy.wanted(self.sources(), foreign)
        todo = copy.plan(want, written, target.papers_fingerprint)
        archive = self.instance.archive
        done = 0
        try:
            for path in todo.remove:
                target.papers_remove(path)
                written.pop(path, None)
                done += 1
            for path in todo.write:
                source = want[path]
                _doc, data = archive.content(source.item_id)
                written[path] = copy.Written(source.sha, target.papers_put(path, data))
                done += 1
        except StorageError as exc:
            self._save(place, written)
            return f"the copy stopped after {done} changes: {exc}"
        self._save(place, written)
        if not done:
            return "the copy of the papers is up to date"
        return (
            f"updated the copy of the papers: {len(todo.write)} written, {len(todo.remove)} removed"
        )
