"""Tuning choices and examples on SQLCipher (TUN-020, TUN-004, TUN-006)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, Connection, delete, select, update
from sqlalchemy.dialects.sqlite import insert

from autodo.adapters.sqlite import tables as t
from autodo.core.tuning import Example
from autodo.ports.store import Attribution


class TuningStoreMixin:
    c: Connection

    def tuning_options(self, workload: str) -> dict[tuple[int, str], str]:
        s = t.tuning_setting
        rows = self.c.execute(
            select(s.c.scope_id, s.c.key, s.c.option).where(s.c.workload == workload)
        )
        return {(int(r[0]), str(r[1])): str(r[2]) for r in rows}

    def set_tuning_option(
        self, scope_id: int, workload: str, key: str, option: str | None, by: Attribution
    ) -> None:
        s = t.tuning_setting
        self.c.execute(
            delete(s).where(s.c.scope_id == scope_id, s.c.workload == workload, s.c.key == key)
        )
        if option is not None:
            self.c.execute(
                s.insert().values(
                    scope_id=scope_id,
                    workload=workload,
                    key=key,
                    option=option,
                    updated_at=by.at.isoformat(),
                    updated_by=by.actor,
                    instance_id=by.instance_id,
                )
            )

    def remember_example(
        self,
        scope_id: int,
        workload: str,
        item_id: int,
        sender: str,
        domain: str,
        fields: Mapping[str, str],
        value: str,
        by: Attribution,
    ) -> int:
        e = t.tuning_example
        values: dict[str, Any] = {
            "scope_id": scope_id,
            "sender": sender,
            "domain": domain,
            "fields": json.dumps(dict(fields), sort_keys=True),
            "value": value,
            "created_at": by.at.isoformat(),
            "created_by": by.actor,
            "instance_id": by.instance_id,
            "forgotten_at": None,
            "forgotten_by": None,
        }
        stmt = insert(e).values(workload=workload, item_id=item_id, **values)
        self.c.execute(
            stmt.on_conflict_do_update(index_elements=[e.c.workload, e.c.item_id], set_=values)
        )
        found = self.c.execute(
            select(e.c.id).where(e.c.workload == workload, e.c.item_id == item_id)
        ).scalar_one()
        return int(found)

    def _examples(self, *where: Any, forgotten: bool = False) -> list[Example]:
        e = t.tuning_example
        rows = self.c.execute(
            select(e)
            .where(
                e.c.forgotten_at.is_not(None) if forgotten else e.c.forgotten_at.is_(None), *where
            )
            .order_by(e.c.created_at.desc(), e.c.id.desc())
        )
        return [
            Example(
                int(m["id"]),
                int(m["scope_id"]),
                str(m["workload"]),
                int(m["item_id"]),
                str(m["sender"]),
                str(m["domain"]),
                json.loads(m["fields"]),
                str(m["value"]),
                datetime.fromisoformat(m["created_at"]),
                str(m["created_by"]),
            )
            for m in (row._mapping for row in rows)  # pyright: ignore[reportPrivateUsage]
        ]

    def examples(self, scope_ids: list[int], workload: str | None = None) -> list[Example]:
        e = t.tuning_example
        where: list[ColumnElement[bool]] = [e.c.scope_id.in_(scope_ids)]
        if workload is not None:
            where.append(e.c.workload == workload)
        return self._examples(*where)

    def get_example(self, example_id: int, forgotten: bool = False) -> Example | None:
        e = t.tuning_example
        found = self._examples(e.c.id == example_id, forgotten=forgotten)
        return found[0] if found else None

    def forget_example(self, example_id: int, by: Attribution) -> None:
        e = t.tuning_example
        self.c.execute(
            update(e)
            .where(e.c.id == example_id)
            .values(forgotten_at=by.at.isoformat(), forgotten_by=by.actor)
        )

    def bring_back_example(self, example_id: int) -> None:
        e = t.tuning_example
        self.c.execute(
            update(e).where(e.c.id == example_id).values(forgotten_at=None, forgotten_by=None)
        )
