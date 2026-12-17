"""The file inbox on an instance (spec ingestion/file-inbox).

Files come in two ways: uploaded on the ``File inbox`` page (INB-002), or dropped in the ``Inbox``
folder where the papers are kept, which the ``inbox-sweep`` job reads (INB-003): the papers folder
of a service with the ``inbox`` ability (STO-016), or the folder on this computer. Papers kept only
in autodo have no such folder. Both go through one intake: the bytes are kept as a raw object
(ING-009) and the file is recorded as an item of kind ``inbox_file``; content the inbox already took
is a duplicate and goes no further (INB-001). Then the file gets its scope, chosen by the user or by
``scope.assign`` against every scope's effective context (INB-004), and is routed: a bank statement
to ``ledger.import_statement``, anything else to ``archive.file`` (INB-005). A file from the folder
is then moved to ``Inbox/archive`` by the tool ``inbox.archive``, which can be undone; nothing in
the folder is ever deleted (INB-007, constitution P3).

Nothing here knows a storage provider or a file format (P6): the folder is the storage port's
inbox ability, statements are the ledger's sources, text is the archive's extractor and OCR.
"""

from __future__ import annotations

import hashlib
import mimetypes
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

from autodo.core import reasons as rs
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Place, Tool
from autodo.core.jobs import INTERRUPTED, JobFailed, JobSkipped
from autodo.core.ledger.entries import LedgerRejected
from autodo.core.objects import ObjectStore
from autodo.core.scheduler import INBOX_JOB
from autodo.core.scopes.modules import Module
from autodo.paper_copy import NOWHERE, THIS_COMPUTER
from autodo.ports.assistant import ASSISTANT, State
from autodo.ports.cloud import inbox_folder
from autodo.ports.inbox import CLOUD_FOLDER, UPLOAD, InboxFile, InboxState
from autodo.ports.statements import StatementError
from autodo.ports.storage import INBOX, InboxFolder, StorageError, inbox_of

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

MODULE = "inbox"
DESCRIPTION = "File inbox: files you upload or drop in the inbox folder, filed or imported."
KIND = "inbox_file"
ARCHIVE_TOOL = "inbox.archive"
ACTOR = f"job:{INBOX_JOB}"
ARCHIVE = "archive"
"""The folder inside the inbox where picked-up files go (INB-007)."""
DEFAULT_SCOPE = "inbox.default_scope"
MAX_SIZE = 50 * 1024 * 1024
"""The largest file the inbox takes (INB-002.b)."""
TEXT_LIMIT = 2000
"""How much of a file's text ``scope.assign`` sees (INB-004)."""
NO_DEFAULT = "choose a default area on the File inbox page first"
NO_FOLDER = "the cloud storage that keeps the papers has no inbox folder"
NOT_CONNECTED = "the cloud storage that keeps the papers is not connected"
ONLY_IN_AUTODO = "papers are kept only in autodo, so files are uploaded in the app"
NOT_MOUNTED = "no folder on this computer is there for the papers"
GOOGLE_HINT = (
    "Google Drive shows autodo only the files it created, so add files with the upload form"
)


class InboxRefused(Exception):
    """The inbox can't do what was asked. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class Checked:
    """What an answer changed, to undo it: the area the file was in, and its mark."""

    came_from: int
    mark: str | None


@dataclass(frozen=True, slots=True)
class Received:
    """One uploaded file: its item, or why it was refused (INB-002)."""

    name: str
    item_id: int | None = None
    refused: str | None = None


def archive_path(path: str, taken: set[str]) -> str:
    """Where ``path`` goes in the archive: the same relative path, with `` (2)``, `` (3)`` and so
    on before the extension when that name is taken (INB-007.c)."""
    target = f"{ARCHIVE}/{path}"
    if target not in taken:
        return target
    folder, _, name = target.rpartition("/")
    stem, dot, ext = name.rpartition(".")
    if not stem:  # no extension, or a name like ".hidden"
        stem, dot, ext = name, "", ""
    n = 2
    while True:
        candidate = f"{folder}/{stem} ({n}){dot}{ext}"
        if candidate not in taken:
            return candidate
        n += 1


def guess_type(name: str, given: str = "") -> str:
    """A file's type: the one given unless it is generic, else from its name."""
    given = given.split(";", 1)[0].strip().lower()
    if given and given != "application/octet-stream":
        return given
    return mimetypes.guess_type(name)[0] or "application/octet-stream"


@dataclass(frozen=True, slots=True)
class Filing:
    """Where a file from the papers copy is filed, and as what (ARC-033, ARC-036)."""

    place_in: str | None = None
    name: str | None = None
    replaces: int | None = None


class InboxService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _objects(self) -> ObjectStore:
        return ObjectStore(self.instance.backend, self.instance.keys)

    # ── settings and where the folder is (INB-003, STO-016) ─────────────────
    def default_scope(self) -> int | None:
        with self._session() as session:
            raw = session.get_setting(DEFAULT_SCOPE)
            if raw is None or not raw.isdigit():
                return None
            found = session.get_scope(int(raw))
        return None if found is None else found.id

    def set_default_scope(self, by: str, scope_id: int) -> None:
        scope = self.instance.scopes.scope(scope_id)
        actor = f"user:{by}"
        with self._session() as session:
            session.set_setting(DEFAULT_SCOPE, str(scope.id), self.instance.attribution(actor))
        self.instance.record(actor, "setting", "inbox.area", {"area": scope.name})

    def location(self) -> str | None:
        """The inbox folder as the user sees it, while the papers are kept where there is one."""
        if not self.instance.unlocked:
            return None
        copy = self.instance.paper_copy
        place = copy.place()
        if place == THIS_COMPUTER:
            return copy.folder.inbox_location() if copy.folder.mounted() else None
        cloud = self.instance.cloud
        service = cloud.service(place)
        driver = cloud.drivers.get(place)
        if service is None or driver is None:
            return None
        return inbox_folder(driver, service.papers)

    def archive_location(self) -> str | None:
        found = self.location()
        return None if found is None else f"{found}/{ARCHIVE}"

    def why_no_folder(self) -> str | None:
        """Why there is no inbox folder, or ``None`` when there is one (INB-003.c, .f)."""
        copy = self.instance.paper_copy
        place = copy.place()
        if place == NOWHERE:
            return ONLY_IN_AUTODO
        if place == THIS_COMPUTER:
            return None if copy.folder.mounted() else NOT_MOUNTED
        if self.instance.cloud.service(place) is None:
            return NOT_CONNECTED
        if self.location() is None:
            return f"{NO_FOLDER}: {GOOGLE_HINT}" if place == "google_drive" else NO_FOLDER
        return None

    def folder(self) -> InboxFolder | None:
        if self.why_no_folder() is not None:
            return None
        copy = self.instance.paper_copy
        if copy.place() == THIS_COMPUTER:
            return copy.folder
        try:
            return inbox_of(self.instance.cloud.backend_of(copy.place()))
        except JobFailed:
            return None

    def sweeps(self) -> bool:
        """Whether ``inbox-sweep`` has anything to do: a folder to read, or files to retry."""
        if self.location() is not None and self.default_scope() is not None:
            return True
        with self._session() as session:
            return bool(session.waiting_inbox_files())

    # ── on Papers (ARC-026) ─────────────────────────────────────────────────
    def looks(self, since: datetime) -> list[InboxFile]:
        """Files from the Inbox folder since ``since`` that need a look, newest first."""
        with self._session() as session:
            return session.inbox_folder_looks(since)

    def is_statement(self, row: InboxFile) -> bool:
        """Whether a file is a bank statement, read from its kept content (LED-015)."""
        return self.instance.ledger.is_statement(self._objects().get(row.sha256))

    def check(self, by: str, item_id: int, scope_id: int, back: str | None = None) -> Checked:
        """Answer an unsure area: its own keeps it, another moves the file and its papers there
        keeping their folders (ARC-027). ``back`` undoes an answer: ``scope_id`` is the area it
        came from and ``back`` the mark to put back."""
        row = self.file(item_id)
        if row is None or row.origin != CLOUD_FOLDER:
            raise InboxRefused("there is no such file from the Inbox folder")
        if back is None and row.needs_review is None:
            raise InboxRefused("this file was answered already")
        scopes = self.instance.scopes
        mark = row.needs_review
        if scope_id != row.scope_id:
            for doc in self.instance.archive.documents_from(item_id):
                self.instance.archive.move(
                    by, doc.item_id, None, area=scope_id, back=back is not None
                )
            with self._session() as session:
                item = session.get_item(item_id)
                assert item is not None  # noqa: S101 - an inbox file is an item
                scopes.record_move(session, item, scope_id, by, back=back is not None)
        with self._session() as session:
            # Undone, it is the sweep's unsure placement again (SCP-007.c).
            session.place_item(item_id, scope_id, f"user:{by}" if back is None else ACTOR, back)
        return Checked(row.scope_id, mark)

    def file(self, item_id: int) -> InboxFile | None:
        with self._session() as session:
            return session.inbox_file(item_id)

    # ── uploads (INB-002) ───────────────────────────────────────────────────
    def upload(
        self,
        by: str,
        files: list[tuple[str, str, bytes]],
        scope_id: int | None,
        *,
        fallback: int | None = None,
        later: bool = False,
    ) -> list[Received]:
        """Take uploaded files into ``scope_id``, or detect each file's scope when ``None``,
        starting from the default scope or else ``fallback``. With ``later`` a file is only
        recorded; :meth:`process` reads and files it (ARC-020)."""
        if scope_id is not None:
            self.instance.scopes.scope(scope_id)
        default = (self.default_scope() or fallback) if scope_id is None else scope_id
        received: list[Received] = []
        for name, mime, data in files:
            shown = _name(name)
            if len(data) > MAX_SIZE:
                received.append(Received(shown, refused="it is larger than the 50 MB limit"))
                continue
            if default is None:
                received.append(Received(shown, refused=f"to detect its area, {NO_DEFAULT}"))
                continue
            item_id = self._take(
                f"user:{by}",
                UPLOAD,
                None,
                shown,
                guess_type(shown, mime),
                data,
                default,
                detect=scope_id is None,
                uploaded_by=by,
                later=later,
            )
            received.append(Received(shown, item_id))
        return received

    def process(self, item_id: int) -> None:
        """Read and file a file :meth:`upload` recorded ``later``; nothing once it is done."""
        row = self.file(item_id)
        if row is not None and row.state == InboxState.WAITING:
            self._process(row)

    # ── the sweep (INB-003) ─────────────────────────────────────────────────
    def sweep(self, interrupted: Callable[[], bool] = lambda: False) -> str:
        retried = 0
        with self._session() as session:
            waiting = session.waiting_inbox_files()
        for row in waiting:
            if interrupted():
                raise JobFailed(INTERRUPTED)
            self._process(row)
            retried += 1
        again = f"; {retried} waiting file{_s(retried)} tried again" if retried else ""
        reason = self.why_no_folder()
        if reason is not None:
            raise JobSkipped(f"{reason}{again}")
        default = self.default_scope()
        if default is None:
            raise JobSkipped(f"{NO_DEFAULT}, so the inbox folder can be swept{again}")
        folder = self.folder()
        if folder is None:
            raise JobSkipped(f"{NO_FOLDER}{again}")
        new = 0
        too_large: list[str] = []
        try:
            entries = folder.inbox_list()
            for entry in entries:
                if interrupted():
                    raise JobFailed(INTERRUPTED)
                if entry.path.startswith(f"{ARCHIVE}/"):
                    continue
                modified = entry.modified.isoformat()
                with self._session() as session:
                    if session.inbox_seen(entry.path, entry.size, modified):
                        continue
                if entry.size > MAX_SIZE:
                    too_large.append(entry.path)
                    continue
                data = folder.inbox_get(entry.path)
                sha = hashlib.sha256(data).hexdigest()
                with self._session() as session:
                    if session.inbox_known(entry.path, sha):
                        continue
                name = _name(entry.path)
                self._take(
                    ACTOR,
                    CLOUD_FOLDER,
                    entry.path,
                    name,
                    guess_type(name),
                    data,
                    default,
                    detect=True,
                    modified=modified,
                )
                new += 1
        except StorageError as exc:
            raise JobFailed(str(exc)) from None
        large = f"; too large to take (over 50 MB): {', '.join(too_large)}" if too_large else ""
        return f"{new} new file{_s(new)} taken from the inbox folder{again}{large}"

    # ── files from the papers copy (ARC-033, ARC-036) ───────────────────────
    def take_from_copy(
        self,
        path: str,
        data: bytes,
        scope_id: int,
        *,
        detect: bool,
        place_in: str | None = None,
        name: str | None = None,
        replaces: int | None = None,
    ) -> int | None:
        """Take a file a user put in or changed in the papers copy, as from the inbox folder but
        left where it is; filed in ``place_in`` (a folder's path, empty for the root) as ``name``
        when given. ``None`` when it is too large."""
        if len(data) > MAX_SIZE:
            return None
        shown = _name(path)
        filing = Filing(place_in, name, replaces)
        return self._take(
            ACTOR,
            CLOUD_FOLDER,
            path,
            shown,
            guess_type(shown),
            data,
            scope_id,
            detect=detect,
            filing=filing,
        )

    # ── the intake (INB-001, INB-004, INB-005) ──────────────────────────────
    def _take(
        self,
        actor: str,
        origin: str,
        path: str | None,
        name: str,
        mime: str,
        data: bytes,
        scope_id: int,
        *,
        detect: bool,
        uploaded_by: str | None = None,
        modified: str | None = None,
        later: bool = False,
        filing: Filing | None = None,
    ) -> int:
        sha = self._objects().put(data)
        at = self.instance.attribution(actor)
        with self._session() as session:
            original = session.inbox_original(sha)
            scope = scope_id if original is None else original.scope_id
            state = InboxState.WAITING if original is None else InboxState.DUPLICATE
            item_id = session.add_item(scope, KIND, name[:200], origin, actor, at)
            session.add_inbox_file(
                item_id,
                name,
                origin,
                path,
                uploaded_by,
                len(data),
                modified,
                sha,
                mime,
                at.at,
                detect and original is None,
                state,
                None if original is None else original.item_id,
            )
            code = "inbox.added_double" if original is not None else "inbox.added"
            session.add_event(at, "inbox", code, {"name": name, "by": uploaded_by}, name)
            row = session.inbox_file(item_id)
        if row is None:
            raise InboxRefused(f"{name} could not be recorded")
        if original is None and not later:
            self._process(row, data, filing)
        if origin == CLOUD_FOLDER and path is not None and filing is None:
            self._archive(item_id, path)
        return item_id

    def _process(
        self, row: InboxFile, data: bytes | None = None, filing: Filing | None = None
    ) -> None:
        """Place the file if it still needs a scope, then route it."""
        data = self._objects().get(row.sha256) if data is None else data
        user = row.origin == UPLOAD and row.uploaded_by is not None
        actor = f"user:{row.uploaded_by}" if user else ASSISTANT
        calls_by = f"user:{row.uploaded_by}" if user else ACTOR
        ledger = self.instance.ledger
        statement = ledger.is_statement(data)
        text, scanned = (None, None)
        if not statement:
            text, scanned = self.instance.archive.read_text(row.name, row.mime, data)
        if row.detect:
            placed = self.instance.scopes.place(
                calls_by, row.item_id, _summary(row, None if statement else text), row.scope_id
            )
            if placed.waiting:
                with self._session() as session:
                    session.set_inbox_state(row.item_id, InboxState.WAITING, placed.review)
                return
            with self._session() as session:
                session.set_inbox_detected(row.item_id)
        scope_id = self.instance.scopes.item(row.item_id).scope_id
        why = rs.reason("inbox.new", self.instance.language(), name=row.name)
        if statement:
            self._import(row, actor, scope_id, data, why)
        else:
            self._file(row, actor, calls_by, scope_id, data, text, scanned, why, filing)

    def _import(self, row: InboxFile, actor: str, scope_id: int, data: bytes, why: str) -> None:
        ledger = self.instance.ledger
        try:
            ledger.read(data)
            done = ledger.from_inbox(actor, scope_id, row.item_id, row.name, data, why)
        except (StatementError, LedgerRejected) as exc:
            with self._session() as session:
                session.set_inbox_state(row.item_id, InboxState.FAILED, str(exc))
            return
        state, reason = InboxState.IMPORTED, None
        action_id = None if done is None else done.action_id
        if done is not None and done.state == State.FAILED.value:
            state, reason = InboxState.FAILED, done.error
        elif done is not None and done.state == State.PROPOSED.value:
            reason = "proposed: waiting for you"
        elif done is not None and done.state == "off":
            state, reason = InboxState.FAILED, "importing statements is off in this scope"
        with self._session() as session:
            session.set_inbox_state(row.item_id, state, reason, action_id)

    def _file(
        self,
        row: InboxFile,
        actor: str,
        calls_by: str,
        scope_id: int,
        data: bytes,
        text: str | None,
        scanned: bytes | None,
        why: str,
        filing: Filing | None = None,
    ) -> None:
        from autodo.archive import Filed, FileSource

        source = FileSource(
            row.item_id,
            "file",
            row.name,
            row.mime,
            data,
            {
                "from": row.uploaded_by or "the inbox folder",
                "subject": row.name,
                "date": row.received_at.isoformat(),
                "text": "",
            },
            text=text,
            ocr_pdf=scanned,
        )
        try:
            filing = filing or Filing()
            filed, action_id = self.instance.archive.file(
                calls_by,
                scope_id,
                source,
                why,
                by=actor,
                place_in=filing.place_in,
                name=filing.name,
                replaces=filing.replaces,
            )
        except Exception as exc:  # a user's own filing raises what refused it
            with self._session() as session:
                session.set_inbox_state(row.item_id, InboxState.FAILED, str(exc) or "refused")
            return
        with self._session() as session:
            if filed is Filed.WAITING:
                session.set_inbox_state(row.item_id, InboxState.WAITING, "waiting for a model")
            else:
                session.set_inbox_state(row.item_id, InboxState.FILED, None, action_id)

    # ── archiving folder files (INB-007) ────────────────────────────────────
    def _archive(self, item_id: int, path: str) -> None:
        scope_id = self.instance.scopes.item(item_id).scope_id
        self.instance.assistant.request(
            ARCHIVE_TOOL,
            scope_id,
            {"item_id": item_id, "path": path},
            rs.reason("inbox.kept", self.instance.language(), name=_name(path)),
            context_items=(item_id,),
        )

    def _folder_or_refuse(self) -> InboxFolder:
        folder = self.folder()
        if folder is None:
            raise InboxRefused(self.why_no_folder() or NO_FOLDER)
        return folder

    def _run_archive(self, call: Call) -> dict[str, Any]:
        folder = self._folder_or_refuse()
        path = str(call.inputs["path"])
        taken = {e.path for e in folder.inbox_list()}
        if path not in taken:
            raise InboxRefused(f"{path} is no longer in the inbox folder")
        target = archive_path(path, taken)
        folder.inbox_move(path, target)
        return {"item_id": int(call.inputs["item_id"]), "from": path, "to": target}

    def _undo_archive(self, call: Call, result: Mapping[str, Any]) -> None:
        self._folder_or_refuse().inbox_move(str(result["to"]), str(result["from"]))

    @staticmethod
    def _describe_archive(call: Call) -> dict[str, str]:
        return {"path": str(call.inputs.get("path", ""))}

    def module(self) -> Module:
        return Module(MODULE, DESCRIPTION, tools=(self._archive_tool(),))

    def _archive_tool(self) -> Tool:
        return Tool(
            ARCHIVE_TOOL,
            "Move a file the inbox picked up to the archive folder inside the inbox folder in "
            "cloud storage. Undo moves it back. Nothing is deleted.",
            {
                "type": "object",
                "properties": {
                    "item_id": {"type": "integer"},
                    "path": {"type": "string", "minLength": 1, "maxLength": 1024},
                },
                "required": ["item_id", "path"],
                "additionalProperties": False,
            },
            Kind.ACT,
            self._run_archive,
            module=MODULE,
            effect=Effect.EXTERNAL_REVERSIBLE,
            place=Place.PAPERS,
            code="file_inbox",
            default_level=Level.ACT_WITH_UNDO,
            inverse=self._undo_archive,
            describe=self._describe_archive,
        )


def _summary(row: InboxFile, text: str | None) -> str:
    """What ``scope.assign`` sees of a file: name, type, size and the start of its text."""
    lines = [f"File name: {row.name}", f"File type: {row.mime}", f"Size: {row.size} bytes"]
    if text:
        lines += ["", text[:TEXT_LIMIT]]
    return "\n".join(lines)


def _name(path: str) -> str:
    base = path.replace("\\", "/").rsplit("/", 1)[-1].strip()
    return (base or "file")[:255]


def _s(n: int) -> str:
    return "" if n == 1 else "s"


__all__ = [
    "ARCHIVE_TOOL",
    "INBOX",
    "INBOX_JOB",
    "InboxRefused",
    "InboxService",
    "Received",
    "archive_path",
]
