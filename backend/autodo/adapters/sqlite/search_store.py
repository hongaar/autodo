"""The search index in the instance database: FTS5 plus entry rows and vectors (SRH-001 to
SRH-018, SRH-009; design D1, D2, D9).

The FTS5 table ``search_fts`` uses the item id as its rowid. ``search_entry`` holds what results
and facets need; ``search_dirty`` is filled by triggers (migration 0023).
"""

from __future__ import annotations

import json
from array import array
from collections.abc import Collection, Iterable, Sequence
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import BindParameter, bindparam, delete, insert, select, text

from autodo.adapters.sqlite import tables as t
from autodo.ports.search import EntryKind, EntryRow, Filters, SearchEntry

if TYPE_CHECKING:
    from sqlalchemy import Connection

ABOUT = "about"
WEIGHTS = "10.0, 5.0, 1.0, 1.0"
"""bm25 weights of title, names, body and terms (design D1)."""
MARK_OPEN, MARK_CLOSE = "\x02", "\x03"
"""Marks around matched words in a snippet; the page turns them into ``<mark>``."""
BODY_START = 200


def _day(value: str | None) -> date | None:
    return None if value is None else date.fromisoformat(value)


def pack(vector: Sequence[float]) -> bytes:
    return array("f", vector).tobytes()


def unpack(blob: bytes) -> array[float]:
    found = array("f")
    found.frombytes(blob)
    return found


def _expanding(sql: str, names: list[str]) -> Any:
    params: list[BindParameter[Any]] = [bindparam(n, expanding=True) for n in names]
    return text(sql).bindparams(*params)


def _in(sql: str) -> Any:
    """A query whose ``:ids`` is a list of item ids."""
    return _expanding(sql, ["ids"])


def _bound(sql: str, params: dict[str, Any]) -> Any:
    """A query whose list parameters expand."""
    return _expanding(sql, [k for k, v in params.items() if isinstance(v, list)])


def _cols(row: Any) -> tuple[Any, ...]:
    return tuple(row)


class SearchStoreMixin:
    c: Connection

    # ── the dirty list (design D3) ─────────────────────────────────────────
    def search_dirty(self, limit: int = 500) -> list[int]:
        rows = self.c.execute(
            select(t.search_dirty.c.item_id).order_by(t.search_dirty.c.item_id).limit(limit)
        )
        return [int(r[0]) for r in rows]

    def search_clean(self, item_ids: Iterable[int]) -> None:
        ids = list(item_ids)
        if ids:
            self.c.execute(delete(t.search_dirty).where(t.search_dirty.c.item_id.in_(ids)))

    def search_mark_all(self) -> None:
        self.c.execute(text("INSERT OR IGNORE INTO search_dirty (item_id) SELECT id FROM item"))
        # episodes are not items: their entries are keyed by the negated id (SRH-020)
        self.c.execute(text("INSERT OR IGNORE INTO search_dirty (item_id) SELECT -id FROM episode"))

    def search_clear(self) -> None:
        """Empty the index; the vectors stay, keyed by their text (SRH-002.b)."""
        self.c.execute(text("DELETE FROM search_fts"))
        self.c.execute(delete(t.search_entry))

    # ── entries ────────────────────────────────────────────────────────────
    def search_put(self, entry: SearchEntry, embed_sha: str, at: datetime) -> None:
        self.search_remove(entry.item_id)
        self.c.execute(
            insert(t.search_entry).values(
                item_id=entry.item_id,
                kind=entry.kind.value,
                scope_id=entry.scope_id,
                title=entry.title,
                on_date=None if entry.on_date is None else entry.on_date.isoformat(),
                subject_id=entry.subject_id,
                sensitive=int(entry.sensitive),
                embed_sha=embed_sha,
                indexed_at=at.astimezone(UTC).isoformat(),
                user_name=entry.user,
            )
        )
        self.c.execute(
            text(
                "INSERT INTO search_fts (rowid, title, names, body, terms) "
                "VALUES (:id, :title, :names, :body, :terms)"
            ),
            {
                "id": entry.item_id,
                "title": entry.title,
                "names": entry.names,
                "body": entry.body,
                "terms": entry.terms,
            },
        )

    def search_remove(self, item_id: int) -> None:
        self.c.execute(text("DELETE FROM search_fts WHERE rowid = :id"), {"id": item_id})
        self.c.execute(delete(t.search_entry).where(t.search_entry.c.item_id == item_id))

    def search_count(self) -> int:
        return int(self.c.execute(text("SELECT count(*) FROM search_entry")).scalar_one())

    # ── querying (SRH-003, SRH-018) ────────────────────────────────────────
    @staticmethod
    def _where(filters: Filters, params: dict[str, Any]) -> list[str]:
        where: list[str] = []
        if filters.kind is not None:
            where.append("e.kind = :kind")
            params["kind"] = filters.kind.value
        if filters.scope_ids is not None:
            where.append("e.scope_id IN :scopes")
            params["scopes"] = sorted(filters.scope_ids) or [-1]
        if filters.subject_id is not None:
            where.append(
                "(e.item_id = :subject OR e.subject_id = :subject OR e.item_id IN "
                "(SELECT from_item FROM link WHERE to_item = :subject AND type = :about))"
            )
            params["subject"] = filters.subject_id
            params["about"] = ABOUT
        if not filters.include_sensitive:
            where.append("e.sensitive = 0")
        if filters.user is None:
            where.append("e.user_name IS NULL")
        else:
            where.append("(e.user_name IS NULL OR e.user_name = :user)")
            params["user"] = filters.user
        if filters.exclude:
            where.append("e.item_id NOT IN :exclude")
            params["exclude"] = sorted(filters.exclude)
        return where

    def search_match(self, match: str | None, filters: Filters, limit: int) -> list[int]:
        """Item ids that match, best first; without ``match`` every entry the filters keep,
        newest first."""
        params: dict[str, Any] = {"limit": limit}
        where = self._where(filters, params)
        if match is None:
            sql = "SELECT e.item_id FROM search_entry e"
            order = " ORDER BY e.item_id DESC"
        else:
            sql = (
                "SELECT e.item_id FROM search_fts JOIN search_entry e "
                "ON e.item_id = search_fts.rowid"
            )
            where.insert(0, "search_fts MATCH :match")
            params["match"] = match
            order = f" ORDER BY bm25(search_fts, {WEIGHTS}), e.item_id DESC"
        if where:
            sql += " WHERE " + " AND ".join(where)
        rows = self.c.execute(_bound(sql + order + " LIMIT :limit", params), params)
        return [int(r[0]) for r in rows]

    def search_keep(self, item_ids: Sequence[int], filters: Filters) -> list[int]:
        """The ids among ``item_ids`` that the filters keep, in their order (SRH-008)."""
        if not item_ids:
            return []
        params: dict[str, Any] = {}
        where = self._where(filters, params)
        where.append("e.item_id IN :ids")
        params["ids"] = list(item_ids)
        sql = "SELECT e.item_id FROM search_entry e WHERE " + " AND ".join(where)  # noqa: S608 - constant fragments, bound values
        rows = self.c.execute(_bound(sql, params), params)
        kept = {int(r[0]) for r in rows}
        return [i for i in item_ids if i in kept]

    def search_rows(self, item_ids: Sequence[int]) -> dict[int, EntryRow]:
        if not item_ids:
            return {}
        rows = self.c.execute(
            _in(
                "SELECT e.item_id, e.kind, e.scope_id, e.title, e.on_date, e.subject_id, "
                "e.sensitive, substr(f.body, 1, :start) AS body_start "
                "FROM search_entry e JOIN search_fts f ON f.rowid = e.item_id "
                "WHERE e.item_id IN :ids"
            ),
            {"ids": list(item_ids), "start": BODY_START},
        )
        found: dict[int, EntryRow] = {}
        for r in rows:
            m = r._asdict()  # pyright: ignore[reportPrivateUsage]
            found[int(m["item_id"])] = EntryRow(
                int(m["item_id"]),
                EntryKind(m["kind"]),
                int(m["scope_id"]),
                str(m["title"]),
                _day(m["on_date"]),
                None if m["subject_id"] is None else int(m["subject_id"]),
                bool(m["sensitive"]),
                str(m["body_start"] or ""),
            )
        return found

    def search_snippets(self, match: str, item_ids: Sequence[int]) -> dict[int, str]:
        """A piece of each item's matching text, its matched words between marks."""
        if not item_ids:
            return {}
        rows = self.c.execute(
            _in(
                "SELECT rowid, snippet(search_fts, -1, :open, :close, '…', 16) FROM search_fts "
                "WHERE search_fts MATCH :match AND rowid IN :ids"
            ),
            {"match": match, "open": MARK_OPEN, "close": MARK_CLOSE, "ids": list(item_ids)},
        )
        return {int(c[0]): str(c[1] or "") for c in map(_cols, rows)}

    def search_about(self, item_ids: Sequence[int]) -> dict[int, set[int]]:
        """The subjects each item has an ``about`` link to (SRH-018.c)."""
        if not item_ids:
            return {}
        rows = self.c.execute(
            _in("SELECT from_item, to_item FROM link WHERE type = :about AND from_item IN :ids"),
            {"about": ABOUT, "ids": list(item_ids)},
        )
        found: dict[int, set[int]] = {}
        for c in map(_cols, rows):
            found.setdefault(int(c[0]), set()).add(int(c[1]))
        return found

    # ── vectors (SRH-009, design D9) ───────────────────────────────────────
    def search_to_embed(self, model_key: str, limit: int, skip: Collection[int] = ()) -> list[int]:
        """Entries that are not sensitive and have no current vector of the model (SRH-009),
        without the items in ``skip``."""
        rows = self.c.execute(
            text(
                "SELECT e.item_id FROM search_entry e "
                "LEFT JOIN search_vector v ON v.item_id = e.item_id AND v.model_key = :model "
                "WHERE e.sensitive = 0 AND (v.item_id IS NULL OR v.text_sha != e.embed_sha) "
                "AND e.item_id NOT IN (SELECT value FROM json_each(:skip)) "
                "ORDER BY e.item_id LIMIT :limit"
            ),
            {"model": model_key, "limit": limit, "skip": json.dumps(sorted(skip))},
        )
        return [int(r[0]) for r in rows]

    def search_embed_sources(self, item_ids: Sequence[int]) -> dict[int, tuple[str, str, str, str]]:
        """Each entry's text sha, title, names and body, which its vector is made from."""
        if not item_ids:
            return {}
        rows = self.c.execute(
            _in(
                "SELECT e.item_id, e.embed_sha, f.title, f.names, f.body FROM search_entry e "
                "JOIN search_fts f ON f.rowid = e.item_id WHERE e.item_id IN :ids"
            ),
            {"ids": list(item_ids)},
        )
        return {int(c[0]): (str(c[1]), str(c[2]), str(c[3]), str(c[4])) for c in map(_cols, rows)}

    def search_put_vector(
        self, item_id: int, model_key: str, text_sha: str, vector: Sequence[float]
    ) -> None:
        self.c.execute(
            delete(t.search_vector).where(
                t.search_vector.c.item_id == item_id, t.search_vector.c.model_key == model_key
            )
        )
        self.c.execute(
            insert(t.search_vector).values(
                item_id=item_id,
                model_key=model_key,
                text_sha=text_sha,
                dims=len(vector),
                vector=pack(vector),
            )
        )

    def search_vectors(self, model_key: str) -> list[tuple[int, array[float]]]:
        """Current vectors of one model for entries that are not sensitive (SRH-009)."""
        rows = self.c.execute(
            text(
                "SELECT v.item_id, v.vector FROM search_vector v "
                "JOIN search_entry e ON e.item_id = v.item_id "
                "WHERE v.model_key = :model AND v.text_sha = e.embed_sha AND e.sensitive = 0"
            ),
            {"model": model_key},
        )
        return [(int(c[0]), unpack(bytes(c[1]))) for c in map(_cols, rows)]

    def search_drop_vectors(self) -> None:
        """Vectors of items no longer indexed."""
        self.c.execute(
            text(
                "DELETE FROM search_vector WHERE item_id NOT IN (SELECT item_id FROM search_entry)"
            )
        )
