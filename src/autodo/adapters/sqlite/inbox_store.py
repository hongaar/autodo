"""The file inbox in the instance database (ingestion/file-inbox).

Each file is an item of kind ``inbox_file`` (INB-001) with one row here: where it came from, its
content's sha256 (the raw object, ING-009), and what became of it. A folder file is known by its
path and sha256 (INB-003); its size and modification time let a sweep skip files it has seen
without downloading them again.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import and_, insert, or_, select, update

from autodo.adapters.sqlite import tables as t
from autodo.ports.inbox import CLOUD_FOLDER, InboxFile, InboxState

if TYPE_CHECKING:
    from sqlalchemy import Connection


def _file(m: Any) -> InboxFile:
    return InboxFile(
        item_id=int(m["item_id"]),
        scope_id=int(m["scope_id"]),
        name=str(m["name"]),
        origin=str(m["origin"]),
        path=m["path"],
        uploaded_by=m["uploaded_by"],
        size=int(m["size"]),
        modified=m["modified"],
        sha256=str(m["sha256"]),
        mime=str(m["mime"]),
        received_at=datetime.fromisoformat(str(m["received_at"])),
        detect=bool(m["detect"]),
        state=InboxState(str(m["state"])),
        reason=m["reason"],
        duplicate_of=m["duplicate_of"],
        action_id=m["action_id"],
        needs_review=m["needs_review"],
    )


class InboxStoreMixin:
    c: Connection

    def _inbox_files(self) -> Any:
        f, i = t.inbox_file, t.item
        return (
            select(*f.c, i.c.scope_id, i.c.needs_review)
            .join(i, i.c.id == f.c.item_id)
            .where(i.c.deleted_at.is_(None))
        )

    def add_inbox_file(
        self,
        item_id: int,
        name: str,
        origin: str,
        path: str | None,
        uploaded_by: str | None,
        size: int,
        modified: str | None,
        sha256: str,
        mime: str,
        received_at: datetime,
        detect: bool,
        state: InboxState,
        duplicate_of: int | None = None,
    ) -> None:
        self.c.execute(
            insert(t.inbox_file).values(
                item_id=item_id,
                name=name,
                origin=origin,
                path=path,
                uploaded_by=uploaded_by,
                size=size,
                modified=modified,
                sha256=sha256,
                mime=mime,
                received_at=received_at.astimezone(UTC).isoformat(),
                detect=int(detect),
                state=state.value,
                duplicate_of=duplicate_of,
            )
        )

    def set_inbox_state(
        self,
        item_id: int,
        state: InboxState,
        reason: str | None = None,
        action_id: int | None = None,
    ) -> None:
        values: dict[str, Any] = {"state": state.value, "reason": reason}
        if action_id is not None:
            values["action_id"] = action_id
        self.c.execute(
            update(t.inbox_file).where(t.inbox_file.c.item_id == item_id).values(**values)
        )

    def set_inbox_detected(self, item_id: int) -> None:
        """Placement is done (INB-004): the file keeps the scope it has now."""
        self.c.execute(
            update(t.inbox_file).where(t.inbox_file.c.item_id == item_id).values(detect=0)
        )

    def inbox_file(self, item_id: int) -> InboxFile | None:
        m = (
            self.c.execute(self._inbox_files().where(t.inbox_file.c.item_id == item_id))
            .mappings()
            .first()
        )
        return None if m is None else _file(m)

    def inbox_folder_looks(self, since: datetime) -> list[InboxFile]:
        """Files from the Inbox folder since ``since`` that need a look, newest first (ARC-026):
        not added, waiting, or filed in an area ``scope.assign`` was unsure of."""
        f, i = t.inbox_file, t.item
        query = (
            self._inbox_files()
            .where(
                f.c.origin == CLOUD_FOLDER,
                f.c.duplicate_of.is_(None),
                f.c.received_at >= since.astimezone(UTC).isoformat(),
                or_(
                    f.c.state.in_([InboxState.FAILED.value, InboxState.WAITING.value]),
                    and_(f.c.state == InboxState.FILED.value, i.c.needs_review.is_not(None)),
                ),
            )
            .order_by(f.c.received_at.desc(), f.c.item_id.desc())
        )
        return [_file(m) for m in self.c.execute(query).mappings()]

    def waiting_inbox_files(self) -> list[InboxFile]:
        query = (
            self._inbox_files()
            .where(t.inbox_file.c.state == InboxState.WAITING.value)
            .order_by(t.inbox_file.c.item_id)
        )
        return [_file(m) for m in self.c.execute(query).mappings()]

    def inbox_original(self, sha256: str) -> InboxFile | None:
        """The first file the inbox took with this content, not a duplicate (INB-001.b)."""
        query = (
            self._inbox_files()
            .where(t.inbox_file.c.sha256 == sha256, t.inbox_file.c.duplicate_of.is_(None))
            .order_by(t.inbox_file.c.item_id)
        )
        m = self.c.execute(query).mappings().first()
        return None if m is None else _file(m)

    def inbox_known(self, path: str, sha256: str) -> bool:
        """Whether a folder file at ``path`` with this content was taken before (INB-003)."""
        query = select(t.inbox_file.c.item_id).where(
            and_(t.inbox_file.c.path == path, t.inbox_file.c.sha256 == sha256)
        )
        return self.c.execute(query).first() is not None

    def inbox_seen(self, path: str, size: int, modified: str | None) -> bool:
        """Whether a folder file with this path, size and time was taken: no download needed."""
        if modified is None:
            return False
        query = select(t.inbox_file.c.item_id).where(
            t.inbox_file.c.path == path,
            t.inbox_file.c.size == size,
            t.inbox_file.c.modified == modified,
        )
        return self.c.execute(query).first() is not None
