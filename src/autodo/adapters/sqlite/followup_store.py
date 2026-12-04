"""Todos and documents in the instance database (tasks/todos, documents/archive)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Row, delete, insert, select, update

from autodo.adapters.sqlite import tables as t
from autodo.ports.archive import Document, DocumentFields
from autodo.ports.store import Attribution
from autodo.ports.todos import Todo, TodoState

if TYPE_CHECKING:
    from sqlalchemy import Connection


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _dt(value: str | None) -> datetime | None:
    return None if value is None else datetime.fromisoformat(value)


def _day(value: str | None) -> date | None:
    return None if value is None else date.fromisoformat(value)


def _iso(value: date | None) -> str | None:
    return None if value is None else value.isoformat()


def _todo(row: Row[Any]) -> Todo:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    created = _dt(m["created_at"])
    assert created is not None  # noqa: S101 - every item has a creation time
    return Todo(
        int(m["item_id"]),
        int(m["scope_id"]),
        str(m["title"]),
        m["notes"],
        _day(m["due"]),
        TodoState(str(m["state"])),
        str(m["source"]),
        m["call_id"],
        created,
        _dt(m["closed_at"]),
    )


def _document(row: Row[Any]) -> Document:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    created = _dt(m["created_at"])
    assert created is not None  # noqa: S101 - every item has a creation time
    return Document(
        int(m["item_id"]),
        int(m["scope_id"]),
        str(m["title"]),
        str(m["doc_type"]),
        _day(m["doc_date"]),
        m["counterparty"],
        m["amount_minor"],
        m["currency"],
        _day(m["end_date"]),
        int(m["source_item"]),
        str(m["file_key"]),
        str(m["filename"]),
        str(m["mime"]),
        str(m["object_sha"]),
        int(m["size"]),
        m["review"],
        m["call_id"],
        m["model"],
        created,
    )


class FollowupStoreMixin:
    c: Connection

    # ── todos (TDO) ─────────────────────────────────────────────────────────
    def _todos(self) -> Any:
        return (
            select(
                t.todo,
                t.item.c.scope_id,
                t.item.c.created_at,
            )
            .join(t.item, t.item.c.id == t.todo.c.item_id)
            .where(t.item.c.deleted_at.is_(None))
        )

    def add_todo(
        self,
        item_id: int,
        title: str,
        notes: str | None,
        due: date | None,
        source: str,
        call_id: str | None,
        by: Attribution,
    ) -> None:
        self.c.execute(
            insert(t.todo).values(
                item_id=item_id,
                title=title,
                notes=notes,
                due=_iso(due),
                state=TodoState.OPEN.value,
                source=source,
                call_id=call_id,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )

    def get_todo(self, item_id: int) -> Todo | None:
        row = self.c.execute(self._todos().where(t.todo.c.item_id == item_id)).first()
        return None if row is None else _todo(row)

    def todos(self, scope_ids: list[int] | None = None) -> list[Todo]:
        query = self._todos()
        if scope_ids is not None:
            query = query.where(t.item.c.scope_id.in_(scope_ids))
        return [_todo(r) for r in self.c.execute(query.order_by(t.todo.c.item_id))]

    def edit_todo(
        self, item_id: int, title: str, notes: str | None, due: date | None, by: Attribution
    ) -> None:
        self.c.execute(
            update(t.todo)
            .where(t.todo.c.item_id == item_id)
            .values(
                title=title,
                notes=notes,
                due=_iso(due),
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )
        self.c.execute(update(t.item).where(t.item.c.id == item_id).values(title=title))

    def set_todo_state(self, item_id: int, state: TodoState, by: Attribution) -> None:
        closed = None if state is TodoState.OPEN else _ts(by.at)
        self.c.execute(
            update(t.todo)
            .where(t.todo.c.item_id == item_id)
            .values(
                state=state.value,
                closed_at=closed,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )

    # ── documents (ARC) ─────────────────────────────────────────────────────
    def _documents(self) -> Any:
        return (
            select(t.document, t.item.c.scope_id, t.item.c.created_at)
            .join(t.item, t.item.c.id == t.document.c.item_id)
            .where(t.item.c.deleted_at.is_(None))
        )

    def add_document(
        self,
        item_id: int,
        fields: DocumentFields,
        source_item: int,
        file_key: str,
        filename: str,
        mime: str,
        object_sha: str,
        size: int,
        review: str | None,
        call_id: str | None,
        model: str | None,
        by: Attribution,
    ) -> None:
        self.c.execute(
            insert(t.document).values(
                item_id=item_id,
                title=fields.title,
                doc_type=fields.doc_type,
                doc_date=_iso(fields.date),
                counterparty=fields.counterparty,
                amount_minor=fields.amount_minor,
                currency=fields.currency,
                end_date=_iso(fields.end_date),
                source_item=source_item,
                file_key=file_key,
                filename=filename,
                mime=mime,
                object_sha=object_sha,
                size=size,
                review=review,
                call_id=call_id,
                model=model,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )

    def document_for(self, source_item: int, file_key: str) -> int | None:
        """The document filed from this file of this item, if any (ARC-002.a)."""
        row = self.c.execute(
            select(t.document.c.item_id).where(
                t.document.c.source_item == source_item, t.document.c.file_key == file_key
            )
        ).first()
        return None if row is None else int(row[0])

    def get_document(self, item_id: int) -> Document | None:
        row = self.c.execute(self._documents().where(t.document.c.item_id == item_id)).first()
        return None if row is None else _document(row)

    def documents(
        self,
        scope_ids: list[int] | None = None,
        doc_type: str | None = None,
        finance: bool = False,
    ) -> list[Document]:
        query = self._documents()
        if scope_ids is not None:
            query = query.where(t.item.c.scope_id.in_(scope_ids))
        if finance:
            query = query.where(t.document.c.doc_type == "invoice")
        elif doc_type is not None:
            query = query.where(t.document.c.doc_type == doc_type)
        query = query.order_by(t.item.c.created_at.desc(), t.document.c.item_id.desc())
        return [_document(r) for r in self.c.execute(query)]

    def documents_from(self, source_item: int) -> list[Document]:
        query = self._documents().where(t.document.c.source_item == source_item)
        return [_document(r) for r in self.c.execute(query.order_by(t.document.c.item_id))]

    def set_document_fields(
        self, item_id: int, fields: DocumentFields, review: str | None, by: Attribution
    ) -> None:
        self.c.execute(
            update(t.document)
            .where(t.document.c.item_id == item_id)
            .values(
                title=fields.title,
                doc_type=fields.doc_type,
                doc_date=_iso(fields.date),
                counterparty=fields.counterparty,
                amount_minor=fields.amount_minor,
                currency=fields.currency,
                end_date=_iso(fields.end_date),
                review=review,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )
        self.c.execute(update(t.item).where(t.item.c.id == item_id).values(title=fields.title))

    def set_document_fact(self, item_id: int, fact_item: int | None) -> None:
        self.c.execute(
            update(t.document).where(t.document.c.item_id == item_id).values(fact_item=fact_item)
        )

    def document_fact(self, item_id: int) -> int | None:
        row = self.c.execute(
            select(t.document.c.fact_item).where(t.document.c.item_id == item_id)
        ).first()
        return None if row is None or row[0] is None else int(row[0])

    def remove_document(self, item_id: int) -> None:
        """The row goes, so the file can be filed again; the item stays soft-deleted (ARC-002.b)."""
        self.c.execute(delete(t.document).where(t.document.c.item_id == item_id))
