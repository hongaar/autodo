"""Todos and documents in the instance database (tasks/todos, documents/archive)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Row, delete, func, insert, select, update

from autodo.adapters.sqlite import tables as t
from autodo.ports.archive import Document, DocumentFields, Folder
from autodo.ports.store import Attribution
from autodo.ports.todos import (
    DEFAULT_LEAD_DAYS,
    ActionKind,
    CardDetails,
    CardPress,
    Repeat,
    RepeatUnit,
    StepAction,
    Todo,
    TodoState,
)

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


def _repeat(m: Any) -> Repeat | None:
    start = _day(m["series_start"])
    if m["repeat_unit"] is None or start is None:
        return None
    return Repeat(
        RepeatUnit(str(m["repeat_unit"])), int(m["repeat_every"]), start, int(m["series_n"])
    )


def _details(raw: str | None) -> CardDetails:
    if not raw:
        return CardDetails()
    m: dict[str, Any] = json.loads(raw)
    return CardDetails(
        why=m.get("why"),
        explanation=m.get("explanation"),
        steps=tuple(m.get("steps") or ()),
        link=m.get("link"),
        link_label=m.get("link_label"),
        copy=tuple((str(k), str(v)) for k, v in m.get("copy") or ()),
        draft=m.get("draft"),
        draft_to=m.get("draft_to"),
        done_words=m.get("done_words"),
        open_words=m.get("open_words"),
        actions=tuple(
            tuple(StepAction(ActionKind(kind), value) for kind, value in step)
            for step in m.get("actions") or ()
        ),
    )


def _details_json(details: CardDetails) -> str | None:
    if details.empty:
        return None
    found = {
        "why": details.why,
        "explanation": details.explanation,
        "steps": list(details.steps),
        "link": details.link,
        "link_label": details.link_label,
        "copy": [list(pair) for pair in details.copy],
        "draft": details.draft,
        "draft_to": details.draft_to,
        "done_words": details.done_words,
        "open_words": details.open_words,
        "actions": [[[a.kind.value, a.value] for a in step] for step in details.actions],
    }
    return json.dumps({k: v for k, v in found.items() if v}, ensure_ascii=False)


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
        int(m["lead_days"]),
        _repeat(m),
        m["next_todo"],
        _dt(m["updated_at"]),
        m["dismiss_reason"],
        _details(m["details"]),
    )


def _press(row: Row[Any]) -> CardPress:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    at = _dt(m["at"])
    assert at is not None  # noqa: S101 - every press has a time
    return CardPress(
        str(m["card"]),
        str(m["press"]),
        _dt(m["until"]),
        json.loads(m["data"]) if m["data"] else {},
        at,
        str(m["by"]),
    )


def _repeat_values(repeat: Repeat | None) -> dict[str, Any]:
    if repeat is None:
        return {"repeat_unit": None, "repeat_every": None, "series_start": None, "series_n": 0}
    return {
        "repeat_unit": repeat.unit.value,
        "repeat_every": repeat.every,
        "series_start": repeat.start.isoformat(),
        "series_n": repeat.n,
    }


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
        m["folder_id"],
        m["ocr_sha"],
    )


def _new_id(result: Any) -> int:
    return int(result.inserted_primary_key[0])


def _folder(row: Row[Any]) -> Folder:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    return Folder(int(m["id"]), int(m["scope_id"]), m["parent_id"], m["name"], m["subject_id"])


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
        lead_days: int = DEFAULT_LEAD_DAYS,
        repeat: Repeat | None = None,
        details: CardDetails = CardDetails(),  # noqa: B008 - frozen, so one default is safe
    ) -> None:
        self.c.execute(
            insert(t.todo).values(
                details=_details_json(details),
                item_id=item_id,
                title=title,
                notes=notes,
                due=_iso(due),
                state=TodoState.OPEN.value,
                source=source,
                call_id=call_id,
                updated_at=_ts(by.at),
                updated_by=by.actor,
                lead_days=lead_days,
                **_repeat_values(repeat),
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
        self,
        item_id: int,
        title: str,
        notes: str | None,
        due: date | None,
        by: Attribution,
        lead_days: int = DEFAULT_LEAD_DAYS,
        repeat: Repeat | None = None,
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
                lead_days=lead_days,
                **_repeat_values(repeat),
            )
        )
        self.c.execute(update(t.item).where(t.item.c.id == item_id).values(title=title))

    def set_todo_details(self, item_id: int, details: CardDetails, by: Attribution) -> None:
        self.c.execute(
            update(t.todo)
            .where(t.todo.c.item_id == item_id)
            .values(details=_details_json(details), updated_at=_ts(by.at), updated_by=by.actor)
        )

    def set_todo_state(
        self, item_id: int, state: TodoState, by: Attribution, reason: str | None = None
    ) -> None:
        closed = None if state is TodoState.OPEN else _ts(by.at)
        self.c.execute(
            update(t.todo)
            .where(t.todo.c.item_id == item_id)
            .values(
                state=state.value,
                closed_at=closed,
                dismiss_reason=reason if state is TodoState.DISMISSED else None,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )

    def set_next_todo(self, item_id: int, next_todo: int | None) -> None:
        self.c.execute(
            update(t.todo).where(t.todo.c.item_id == item_id).values(next_todo=next_todo)
        )

    # ── the last press on a card of Today (BRF-011, TDO-010) ───────────────
    def card_press(self, card: str) -> CardPress | None:
        row = self.c.execute(select(t.card_press).where(t.card_press.c.card == card)).first()
        return None if row is None else _press(row)

    def card_presses(self) -> list[CardPress]:
        return [_press(r) for r in self.c.execute(select(t.card_press))]

    def set_card_press(
        self,
        card: str,
        press: str,
        by: Attribution,
        until: datetime | None = None,
        data: dict[str, Any] | None = None,
    ) -> None:
        self.c.execute(delete(t.card_press).where(t.card_press.c.card == card))
        self.c.execute(
            insert(t.card_press).values(
                card=card,
                press=press,
                until=None if until is None else _ts(until),
                data=None if data is None else json.dumps(data),
                at=_ts(by.at),
                by=by.actor,
            )
        )

    def remove_card_press(self, card: str) -> None:
        self.c.execute(delete(t.card_press).where(t.card_press.c.card == card))

    # ── deadline todos (TSK-003) ────────────────────────────────────────────
    def deadline_todos(self) -> dict[int, int | None]:
        """Every fact that got a deadline todo, with that todo (``None`` once it is gone)."""
        rows = self.c.execute(select(t.deadline_todo.c.fact_id, t.deadline_todo.c.todo_id))
        return {int(r[0]): r[1] for r in rows}

    def add_deadline_todo(
        self, fact_id: int, todo_id: int | None, action_id: int | None, at: datetime
    ) -> None:
        self.c.execute(
            insert(t.deadline_todo).values(
                fact_id=fact_id, todo_id=todo_id, action_id=action_id, created_at=_ts(at)
            )
        )

    def settled_deadlines(self) -> set[int]:
        """The facts whose deadline todo was already settled once (TSK-005)."""
        d = t.deadline_todo
        rows = self.c.execute(select(d.c.fact_id).where(d.c.settled_action_id.is_not(None)))
        return {int(r[0]) for r in rows}

    def settle_deadline(self, fact_id: int, action_id: int) -> None:
        self.c.execute(
            update(t.deadline_todo)
            .where(t.deadline_todo.c.fact_id == fact_id)
            .values(settled_action_id=action_id)
        )

    # ── calendar feeds (CAL-001, CAL-002) ───────────────────────────────────
    def calendar_feed(self, user: str) -> Row[Any] | None:
        return self.c.execute(
            select(t.calendar_feed).where(t.calendar_feed.c.user_name == user)
        ).first()

    def calendar_feed_by_hash(self, token_hash: str) -> Row[Any] | None:
        return self.c.execute(
            select(t.calendar_feed).where(t.calendar_feed.c.token_hash == token_hash)
        ).first()

    def set_calendar_feed(
        self,
        user: str,
        token_hash: str | None,
        scope_ids: str | None,
        at: datetime,
        public: bool = False,
        plain_titles: bool = False,
    ) -> None:
        self.c.execute(delete(t.calendar_feed).where(t.calendar_feed.c.user_name == user))
        if token_hash is not None:
            self.c.execute(
                insert(t.calendar_feed).values(
                    user_name=user,
                    token_hash=token_hash,
                    scope_ids=scope_ids,
                    created_at=_ts(at),
                    public=int(public),
                    plain_titles=int(plain_titles),
                )
            )

    def set_calendar_public(self, user: str, public: bool, plain_titles: bool) -> None:
        """The public feed of CAL-005 and its plain titles (CAL-007)."""
        self.c.execute(
            update(t.calendar_feed)
            .where(t.calendar_feed.c.user_name == user)
            .values(public=int(public), plain_titles=int(plain_titles))
        )

    def any_public_calendar_feed(self) -> bool:
        return (
            self.c.execute(
                select(t.calendar_feed.c.user_name).where(t.calendar_feed.c.public == 1).limit(1)
            ).first()
            is not None
        )

    def tailscale_key(self) -> str | None:
        """The Tailscale auth key of CAL-010, or ``None``."""
        found = self.c.execute(select(t.calendar_publish.c.auth_key)).scalar_one_or_none()
        return None if found is None else str(found)

    def tailscale_key_set_at(self) -> datetime | None:
        found = self.c.execute(select(t.calendar_publish.c.set_at)).scalar_one_or_none()
        return None if found is None else datetime.fromisoformat(str(found))

    def set_tailscale_key(self, key: str | None, by: Attribution) -> None:
        """Store, replace or remove the key; a new key keeps the pause (CAL-013)."""
        paused = self.public_feed_paused()
        self.c.execute(delete(t.calendar_publish))
        if key is not None:
            self.c.execute(
                t.calendar_publish.insert().values(
                    id=1, auth_key=key, set_at=_ts(by.at), set_by=by.actor, paused=int(paused)
                )
            )

    def public_feed_paused(self) -> bool:
        """Whether the public feed is paused from Connections (CAL-013)."""
        found = self.c.execute(select(t.calendar_publish.c.paused)).scalar_one_or_none()
        return bool(found)

    def set_public_feed_paused(self, paused: bool) -> None:
        self.c.execute(update(t.calendar_publish).values(paused=int(paused)))

    def set_calendar_scopes(self, user: str, scope_ids: str | None) -> None:
        self.c.execute(
            update(t.calendar_feed)
            .where(t.calendar_feed.c.user_name == user)
            .values(scope_ids=scope_ids)
        )

    def calendar_fetched(self, user: str, at: datetime, client: str | None) -> None:
        self.c.execute(
            update(t.calendar_feed)
            .where(t.calendar_feed.c.user_name == user)
            .values(last_fetch_at=_ts(at), last_fetch_client=client)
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
        folder_id: int | None = None,
        ocr_sha: str | None = None,
        vat: dict[str, Any] | None = None,
        terms: dict[str, Any] | None = None,
    ) -> None:
        self.c.execute(
            insert(t.document).values(
                extracted_terms=None if terms is None else json.dumps(terms, sort_keys=True),
                folder_id=folder_id,
                ocr_sha=ocr_sha,
                extracted_vat=None if vat is None else json.dumps(vat, sort_keys=True),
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

    def extracted_vat(self, item_id: int) -> dict[str, Any] | None:
        """The direction and VAT lines the extraction gave for a document (ARC-013)."""
        row = self.c.execute(
            select(t.document.c.extracted_vat).where(t.document.c.item_id == item_id)
        ).first()
        if row is None or row[0] is None:
            return None
        return dict(json.loads(str(row[0])))

    def extracted_terms(self, item_id: int) -> dict[str, Any] | None:
        """The terms the extraction gave for a contract or policy (SUB-011)."""
        row = self.c.execute(
            select(t.document.c.extracted_terms).where(t.document.c.item_id == item_id)
        ).first()
        if row is None or row[0] is None:
            return None
        return dict(json.loads(str(row[0])))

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

    # ── folders (ARC-023) ───────────────────────────────────────────────────
    def folders(self, scope_id: int) -> list[Folder]:
        rows = self.c.execute(
            select(t.folder).where(t.folder.c.scope_id == scope_id).order_by(t.folder.c.id)
        )
        return [_folder(r) for r in rows]

    def get_folder(self, folder_id: int) -> Folder | None:
        row = self.c.execute(select(t.folder).where(t.folder.c.id == folder_id)).first()
        return None if row is None else _folder(row)

    def add_folder(
        self,
        scope_id: int,
        parent_id: int | None,
        name: str | None,
        subject_id: int | None,
        by: Attribution,
    ) -> int:
        result = self.c.execute(
            insert(t.folder).values(
                scope_id=scope_id,
                parent_id=parent_id,
                name=name,
                subject_id=subject_id,
                created_at=_ts(by.at),
                created_by=by.actor,
            )
        )
        return _new_id(result)

    def remove_folders(self, folder_ids: list[int]) -> None:
        """Remove folders, deepest first; their documents go back to the root."""
        if not folder_ids:
            return
        self.c.execute(
            update(t.document).where(t.document.c.folder_id.in_(folder_ids)).values(folder_id=None)
        )
        for folder_id in reversed(folder_ids):
            self.c.execute(delete(t.folder).where(t.folder.c.id == folder_id))

    def folder_documents(self, folder_id: int) -> int:
        """How many listed documents sit directly in the folder."""
        query = (
            select(func.count())
            .select_from(t.document)
            .join(t.item, t.item.c.id == t.document.c.item_id)
            .where(t.document.c.folder_id == folder_id, t.item.c.deleted_at.is_(None))
        )
        return int(self.c.execute(query).scalar_one())

    def set_document_folder(self, item_id: int, folder_id: int | None) -> None:
        self.c.execute(
            update(t.document).where(t.document.c.item_id == item_id).values(folder_id=folder_id)
        )

    def supersedes_pairs(self) -> list[tuple[int, int]]:
        """``(newer, older)`` for every ``supersedes`` link between listed documents (ARC-024)."""
        newer, older = t.item.alias("newer"), t.item.alias("older")
        k = t.link.c
        rows = self.c.execute(
            select(k.from_item, k.to_item)
            .join(newer, newer.c.id == k.from_item)
            .join(older, older.c.id == k.to_item)
            .where(
                k.type == "supersedes",
                newer.c.deleted_at.is_(None),
                older.c.deleted_at.is_(None),
            )
            .order_by(k.id)
        )
        return [(int(r[0]), int(r[1])) for r in rows]

    def set_fact_replaced(self, item_id: int, replaced_by: int | None) -> None:
        self.c.execute(
            update(t.memory_fact)
            .where(t.memory_fact.c.item_id == item_id)
            .values(replaced_by=replaced_by)
        )

    def remove_document(self, item_id: int) -> None:
        """The row goes, so the file can be filed again; the item stays soft-deleted (ARC-002.b)."""
        self.c.execute(delete(t.document).where(t.document.c.item_id == item_id))
