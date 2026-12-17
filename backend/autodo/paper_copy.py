"""The readable copy of the papers (ARC-014 to ARC-016, change papers-folder).

When a user picked a place, the instance holding the write lease keeps a copy of every document
there as its original file. ``this_computer`` is the folder the launcher mounted at ``/papers``
and is kept by the ``paper-copy`` job every minute; a service's id, such as ``google_drive``, is
its papers folder (``autodo papers`` unless a user named it otherwise) next to the vault folder,
kept by the same job every 15 minutes (ARC-014.d). Each run first reads the copy back and applies
what a user changed there: a move or rename, a removal, an edit, a new file (ARC-033 to ARC-038);
then it writes. Only files autodo wrote are replaced or removed. It is not a backup; the encrypted
cloud copy stays the only one (P8).
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Literal

from autodo.adapters.storage.papers_dir import PapersDir
from autodo.archive import MOVE, REMOVE, ActionRefused
from autodo.core import reasons as rs
from autodo.core.archive import copy
from autodo.core.archive.retention import kept
from autodo.core.jobs import JobFailed
from autodo.ports.cloud import keeps_papers
from autodo.ports.storage import PapersEntry, PapersFolder, StorageError, papers_of

if TYPE_CHECKING:
    from autodo.core.archive.folders import Tree
    from autodo.instance import Instance

log = logging.getLogger(__name__)
COPY_TO = "papers.copy_to"
WRITTEN = "papers.copy_written"
PROBLEMS = "papers.copy_problems"
JOB = "paper-copy"
ACTOR = f"job:{JOB}"
PROBLEM_DAYS = 7
"""How long Today names a change in the copy that autodo could not follow."""
NOWHERE = "nowhere"
THIS_COMPUTER = "this_computer"
Place = str
"""``nowhere``, ``this_computer`` or a connected service's id."""
CONFIRM_UNENCRYPTED = "confirm_unencrypted"
WHAT_IT_MEANS = (
    "The copy there is not encrypted: anyone who can open that place can read your papers. "
    "The encrypted backup stays the only backup. What you change there comes back into autodo."
)
"""What a user is told before a place is set (ARC-016); the frontend has its own words."""


@dataclass(frozen=True, slots=True)
class CopyProblem:
    """A change in the copy autodo could not follow, named once on Today (ARC-035, ARC-037)."""

    kind: Literal["kept", "folder"]
    name: str
    """The paper's title, or the top folder that is no area's."""
    until: str | None
    """A kept business record's keep-until date."""
    at: datetime


@dataclass
class _State:
    written: dict[str, copy.Written]
    taken: dict[str, str]
    """Files autodo took in or left alone, by path, with their fingerprint (ARC-036, ARC-037)."""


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
        if found == THIS_COMPUTER or (found and found in self.instance.cloud.drivers):
            return found
        return NOWHERE

    def on_service(self) -> str | None:
        """The service the papers are kept on, or ``None``."""
        found = self.place()
        return None if found in (NOWHERE, THIS_COMPUTER) else found

    def places(self) -> list[str]:
        """The services a user may pick: connected, with the ``papers`` ability (ARC-016)."""
        cloud = self.instance.cloud
        return [
            s.driver
            for s in cloud.services()
            if s.driver in cloud.drivers and keeps_papers(cloud.drivers[s.driver])
        ]

    def where(self, place: Place | None = None) -> str:
        """The place in an audit line: ``Google Drive``, or the place's own name."""
        place = place or self.place()
        if place in (NOWHERE, THIS_COMPUTER):
            return place
        return self.instance.cloud.label_of(place)

    def set_place(
        self, by: str, place: str, *, confirm: bool = False, remove: bool = False
    ) -> None:
        """Pick where the copy is kept. A place needs ``confirm``, given after the user was told
        that the copy is not encrypted; ``nowhere`` leaves the files, or with ``remove`` takes
        away every file autodo wrote. Both are audited."""
        if place not in (NOWHERE, THIS_COMPUTER) and place not in self.places():
            raise CopyRefused("unknown")
        if place != NOWHERE and not confirm:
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
        if place == NOWHERE:
            code = "paper_copy.stopped_removed" if remove else "paper_copy.stopped_kept"
            self.instance.record(actor, "setting", code)
        elif place == THIS_COMPUTER:
            self.instance.record(actor, "setting", "paper_copy.this_computer")
        else:
            facts = {"service": self.where(place)}
            self.instance.record(actor, "setting", "paper_copy.service", facts)

    def forget(self, service: str, by: str, label: str) -> None:
        """Stop the copy when the service that keeps it is disconnected, leaving its files
        (ARC-016.c)."""
        if self.place() != service:
            return
        actor = f"user:{by}"
        at = self.instance.attribution(actor)
        with self.instance.store.session() as session:
            session.set_setting(COPY_TO, NOWHERE, at)
            session.set_setting(WRITTEN, json.dumps({"place": NOWHERE, "files": {}}), at)
        self.instance.record(actor, "setting", "paper_copy.disconnected", {"service": label})

    # ── where it goes ───────────────────────────────────────────────────────
    def target(self, place: Place | None = None) -> PapersFolder | None:
        """The place's folder, or ``None`` when it can't be reached now."""
        place = place or self.place()
        if place == THIS_COMPUTER:
            return self.folder if self.folder.mounted() else None
        if place == NOWHERE or self.instance.cloud.service(place) is None:
            return None
        try:
            return papers_of(self.instance.cloud.backend_of(place))
        except JobFailed:
            return None

    def _written(self, place: Place) -> dict[str, copy.Written]:
        return self._state(place).written

    def _state(self, place: Place) -> _State:
        with self.instance.store.session() as session:
            raw = session.get_setting(WRITTEN)
        data: dict[str, Any] = json.loads(raw) if raw else {}
        if data.get("place") != place:
            return _State({}, {})
        files: dict[str, list[Any]] = data.get("files") or {}
        written = {
            p: copy.Written(str(v[0]), str(v[1]), *(v[2:4] if len(v) > 2 else ()))
            for p, v in files.items()
        }
        taken: dict[str, str] = data.get("taken") or {}
        return _State(written, dict(taken))

    def _save(self, place: Place, state: _State) -> None:
        files = {
            p: [w.sha, w.fingerprint, w.id, w.item_id] for p, w in sorted(state.written.items())
        }
        data = {"place": place, "files": files, "taken": dict(sorted(state.taken.items()))}
        at = self.instance.attribution(ACTOR)
        with self.instance.store.session() as session:
            session.set_setting(WRITTEN, json.dumps(data), at)

    # ── what Today names (ARC-035, ARC-037) ─────────────────────────────────
    def problems(self) -> list[CopyProblem]:
        """The changes in the copy autodo could not follow in the last week, newest first."""
        with self.instance.store.session() as session:
            raw = session.get_setting(PROBLEMS)
        since = self.instance.clock() - timedelta(days=PROBLEM_DAYS)
        rows: list[dict[str, Any]] = json.loads(raw) if raw else []
        found = [
            CopyProblem(r["kind"], str(r["name"]), r.get("until"), datetime.fromisoformat(r["at"]))
            for r in rows
        ]
        return sorted((p for p in found if p.at >= since), key=lambda p: p.at, reverse=True)

    def dismiss(self, kind: str, name: str) -> None:
        """A user saw a problem on Today: it is not named again (ARC-035, ARC-037)."""
        self._keep([p for p in self.problems() if (p.kind, p.name) != (kind, name)])

    def _keep(self, problems: list[CopyProblem]) -> None:
        rows = [
            {"kind": p.kind, "name": p.name, "until": p.until, "at": p.at.isoformat()}
            for p in problems
        ]
        with self.instance.store.session() as session:
            session.set_setting(PROBLEMS, json.dumps(rows), self.instance.attribution(ACTOR))

    def add_problems(self, new: list[CopyProblem]) -> None:
        if not new:
            return
        fresh = {(p.kind, p.name): p for p in new}
        old = [p for p in self.problems() if (p.kind, p.name) not in fresh]
        self._keep([*fresh.values(), *old])

    def sources(self) -> list[copy.Source]:
        """Every document the copy holds: superseded ones are left out (ARC-024, ARC-033.c)."""
        scopes = self.instance.scopes
        names = {s.id: s.name for s in scopes.scopes()}
        archive = self.instance.archive
        found: list[copy.Source] = []
        trees: dict[int, Tree] = {}
        with self.instance.store.session() as session:
            older = {old for _new, old in session.supersedes_pairs()}
        for doc in archive.documents():
            if doc.item_id in older:
                continue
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
                    names.get(doc.scope_id, "?"),
                    folders,
                    doc.title,
                    doc.filename,
                    doc.mime,
                    doc.object_sha,
                )
            )
        return found

    # ── keeping it (ARC-014, ARC-033 to ARC-038) ────────────────────────────
    def update(self) -> str:
        """Read the copy back, apply what a user changed there, then bring the copy in line with
        the archive; a job's one-line result."""
        place = self.place()
        if place == NOWHERE:
            return "the readable copy of the papers is off"
        target = self.target(place)
        if target is None:
            return f"the place for the copy ({place}) can't be reached now"
        state = self._state(place)
        try:
            listing = {e.path: e for e in target.papers_list()}
            came_back = _Reading(self, place, target, state, listing).apply()
        except StorageError as exc:
            self._save(place, state)
            return f"the copy could not be read back: {exc}"

        def foreign(path: str) -> bool:
            return path not in state.written and path in listing

        def fingerprint(path: str) -> str | None:
            found = listing.get(path)
            return None if found is None else found.fingerprint

        want = copy.wanted(self.sources(), foreign, held(state.written))
        todo = copy.plan(want, state.written, fingerprint)
        archive = self.instance.archive
        done = 0
        try:
            for path in todo.remove:
                target.papers_remove(path)
                state.written.pop(path, None)
                done += 1
            for path in todo.write:
                source = want[path]
                _doc, data = archive.content(source.item_id)
                state.written[path] = copy.Written(
                    source.sha, target.papers_put(path, data), item_id=source.item_id
                )
                done += 1
        except StorageError as exc:
            self._save(place, state)
            return f"{came_back}the copy stopped after {done} changes: {exc}"
        self._save(place, state)
        if not done:
            return f"{came_back}the copy of the papers is up to date"
        return (
            f"{came_back}updated the copy of the papers: "
            f"{len(todo.write)} written, {len(todo.remove)} removed"
        )


def held(written: dict[str, copy.Written]) -> dict[int, str]:
    """Each document's path in the copy, which it keeps while its name and folder hold."""
    return {w.item_id: p for p, w in written.items() if w.item_id is not None}


class _Reading:
    """One read-back of the copy (ARC-033 to ARC-038): what changed there becomes the same change
    in the archive, as actions of ``job:paper-copy`` that a user can put back."""

    def __init__(
        self,
        service: PaperCopyService,
        place: Place,
        target: PapersFolder,
        state: _State,
        listing: dict[str, PapersEntry],
    ) -> None:
        self.service = service
        self.instance = service.instance
        self.place = place
        self.target = target
        self.state = state
        self.listing = listing
        self.data: dict[str, bytes] = {}
        self.problems: list[CopyProblem] = []
        self.counts = {"moved": 0, "removed": 0, "taken": 0}

    def read(self, path: str) -> bytes:
        if path not in self.data:
            self.data[path] = self.target.papers_get(path)
        return self.data[path]

    def sha(self, path: str) -> str:
        return hashlib.sha256(self.read(path)).hexdigest()

    @property
    def where(self) -> str:
        if self.place == THIS_COMPUTER:
            return rs.reason("copy.this_computer", self.instance.language())
        return self.service.where(self.place)

    def apply(self) -> str:
        state, listing = self.state, self.listing
        state.taken = {p: f for p, f in state.taken.items() if p in listing}
        written = state.written

        def foreign(path: str) -> bool:
            return path not in written and path in listing

        want = copy.wanted(self.service.sources(), foreign, held(written))
        found = copy.read_back(listing.values(), written, state.taken, self.sha)
        for path, now in found.seen.items():
            written[path] = now
        self.areas = {
            copy.area_folder(s.name).casefold(): s.id for s in self.instance.scopes.scopes()
        }
        for old, new in found.moved.items():
            self._moved(old, new, want.get(old))
        for path in found.removed:
            self._removed(path, want.get(path))
        for path in found.edited:
            self._edited(path, want.get(path))
        for path in found.added:
            self._added(path)
        self.service.add_problems(self.problems)
        c = self.counts
        if not any(c.values()):
            return ""
        return f"from the copy: {c['moved']} moved, {c['removed']} removed, {c['taken']} taken in; "

    def _fingerprint(self, path: str) -> str:
        found = self.listing.get(path)
        return "" if found is None else found.fingerprint

    def _problem(
        self, kind: Literal["kept", "folder"], name: str, until: str | None = None
    ) -> None:
        self.problems.append(CopyProblem(kind, name, until, self.instance.clock()))

    def _area(self, path: str) -> tuple[int | None, str, list[str]]:
        """The area a path of the copy is in, its top folder, and the folders below it."""
        top, *folders, _name = path.split("/") if "/" in path else ("", path)
        return self.areas.get(top.casefold()), top, folders

    def _leave(self, path: str) -> None:
        self.state.taken[path] = self._fingerprint(path)

    def _moved(self, old: str, new: str, source: copy.Source | None) -> None:
        written = self.state.written
        done = written.pop(old)
        if source is None:  # the app changed it too: the app wins (ARC-038)
            self.target.papers_remove(new)
            self.listing.pop(new, None)
            return
        scope_id, top, folders = self._area(new)
        doc = self.instance.archive.document(source.item_id)
        if scope_id != doc.scope_id:  # no area's folder, or another area's (ARC-037)
            self._problem("folder", top or new)
            self._leave(new)
            return
        inputs: dict[str, Any] = {"document_id": source.item_id, "folders": folders}
        if copy.stem(new) != copy.stem(old):
            inputs["title"] = copy.stem(new)
        self.instance.assistant.request(
            MOVE,
            doc.scope_id,
            inputs,
            rs.reason("copy.moved", self.instance.language(), where=self.where),
            actor=ACTOR,
        )
        listed = self.listing[new]
        written[new] = copy.Written(
            done.sha, listed.fingerprint, listed.id or done.id, source.item_id
        )
        self.counts["moved"] += 1

    def _removed(self, path: str, source: copy.Source | None) -> None:
        if source is None:
            self.state.written.pop(path, None)
            return
        archive = self.instance.archive
        doc = archive.document(source.item_id)
        until = kept(doc, archive.today())
        if until is not None:
            self._problem("kept", doc.title, until.isoformat())
            return  # the write puts it back
        try:
            self.instance.assistant.request(
                REMOVE,
                doc.scope_id,
                {"document_id": doc.item_id},
                rs.reason("copy.removed", self.instance.language(), where=self.where),
                actor=ACTOR,
            )
        except ActionRefused:
            self._problem("kept", doc.title)
            return
        self.state.written.pop(path, None)
        self.counts["removed"] += 1

    def _edited(self, path: str, source: copy.Source | None) -> None:
        if source is None:
            return  # the app wins: the write replaces it (ARC-038)
        archive = self.instance.archive
        doc = archive.document(source.item_id)
        folder = archive.tree(doc.scope_id).path(doc.folder_id) if doc.folder_id else ""
        self.state.written.pop(path)
        self._take(path, doc.scope_id, False, folder, doc.title, doc.item_id)

    def _added(self, path: str) -> None:
        scope_id, top, folders = self._area(path)
        if "/" not in path:
            inbox = self.instance.inbox
            default = inbox.default_scope() or self.instance.scopes.default_area().id
            self._take(path, default, True, None, None, None)
            return
        if scope_id is None:
            self._problem("folder", top)
            self._leave(path)
            return
        folder = self.instance.archive.copy_folder(ACTOR, scope_id, folders)
        self._take(path, scope_id, False, folder, copy.stem(path), None)

    def _take(
        self,
        path: str,
        scope_id: int,
        detect: bool,
        folder: str | None,
        name: str | None,
        replaces: int | None,
    ) -> None:
        """Take a file in through the inbox; once it is filed, its file is autodo's."""
        data = self.read(path)
        item_id = self.instance.inbox.take_from_copy(
            path, data, scope_id, detect=detect, place_in=folder, name=name, replaces=replaces
        )
        docs = [] if item_id is None else self.instance.archive.documents_from(item_id)
        if not docs:
            self._leave(path)
            return
        listed = self.listing[path]
        sha = hashlib.sha256(data).hexdigest()
        self.state.written[path] = copy.Written(sha, listed.fingerprint, listed.id, docs[0].item_id)
        self.counts["taken"] += 1
