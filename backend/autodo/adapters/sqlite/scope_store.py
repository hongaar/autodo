"""Scopes, items and memory on SQLCipher (scopes-and-memory, design D2)."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy import Connection, Row, delete, func, select, update
from sqlalchemy.exc import IntegrityError

from autodo.adapters.sqlite import tables as t
from autodo.ports.scopes import (
    SCOPE_ANCHOR,
    SUBJECT_ANCHOR,
    CharterVersion,
    Episode,
    Fact,
    Item,
    MemorySummary,
    Outcome,
    Proposal,
    Rule,
    Scope,
    ScopeMissing,
    SubjectMissing,
)
from autodo.ports.store import Attribution


def _ts(value: datetime) -> str:
    return value.isoformat()


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _opt_dt(value: str | None) -> datetime | None:
    return None if value is None else _dt(value)


def _m(row: Row[Any]) -> dict[str, Any]:
    return row._asdict()  # pyright: ignore[reportPrivateUsage]


def _new_id(result: Any) -> int:
    key: Any = result.inserted_primary_key
    return int(key[0])


def name_key(name: str) -> str:
    return name.casefold()


def _scope(row: Row[Any]) -> Scope:
    m = _m(row)
    return Scope(
        int(m["id"]),
        str(m["name"]),
        bool(m["own_modules"]),
        _dt(m["created_at"]),
        str(m["created_by"]),
        None if m.get("stock") is None else str(m["stock"]),
        bool(m["is_default"]),
    )


def _item(row: Row[Any]) -> Item:
    m = _m(row)
    return Item(
        int(m["id"]),
        int(m["scope_id"]),
        str(m["kind"]),
        str(m["title"]),
        str(m["source"]),
        str(m["placed_by"]),
        m["needs_review"],
        _dt(m["created_at"]),
        str(m["created_by"]),
        _opt_dt(m["deleted_at"]),
        m["call_id"],
    )


def _episode(row: Row[Any]) -> Episode:
    m = _m(row)
    return Episode(
        int(m["id"]),
        int(m["scope_id"]),
        m["item_id"],
        str(m["actor"]),
        str(m["what"]),
        str(m["why"]),
        Outcome(m["outcome"]),
        _dt(m["at"]),
    )


def _proposal(row: Row[Any]) -> Proposal:
    m = _m(row)
    return Proposal(
        int(m["id"]),
        int(m["scope_id"]),
        str(m["op"]),
        m["target_item_id"],
        str(m["text"]),
        str(m["reason"]),
        tuple(int(i) for i in json.loads(m["episode_ids"])),
        int(m["confidence_pm"]),
        str(m["status"]),
        str(m["call_id"]),
        int(m["base_charter_version"]),
        _dt(m["created_at"]),
        m["decided_by"],
        _opt_dt(m["decided_at"]),
        m["action_id"],
    )


class ScopeStoreMixin:
    """The :class:`~autodo.ports.scopes.ScopeSession` half of the SQLite session."""

    c: Connection

    # ── scopes ──────────────────────────────────────────────────────────────
    def add_scope(self, name: str, by: Attribution) -> int:
        result = self.c.execute(
            t.scope.insert().values(
                name=name,
                name_key=name_key(name),
                own_modules=0,
                created_at=_ts(by.at),
                created_by=by.actor,
                instance_id=by.instance_id,
            )
        )
        return _new_id(result)

    def get_scope(self, scope_id: int) -> Scope | None:
        row = self.c.execute(select(t.scope).where(t.scope.c.id == scope_id)).first()
        return None if row is None else _scope(row)

    def list_scopes(self) -> list[Scope]:
        return [_scope(r) for r in self.c.execute(select(t.scope).order_by(t.scope.c.name_key))]

    def set_scope_stock(self, scope_id: int, stock: str | None) -> None:
        self.c.execute(update(t.scope).where(t.scope.c.id == scope_id).values(stock=stock))

    def rename_scope(self, scope_id: int, name: str) -> None:
        self.c.execute(
            update(t.scope)
            .where(t.scope.c.id == scope_id)
            .values(name=name, name_key=name_key(name))
        )

    def set_default_scope(self, scope_id: int) -> None:
        """Mark ``scope_id`` as the one default area (SCP-011)."""
        self.c.execute(update(t.scope).where(t.scope.c.is_default == 1).values(is_default=0))
        self.c.execute(update(t.scope).where(t.scope.c.id == scope_id).values(is_default=1))

    def count_items(self, scope_id: int) -> int:
        return int(
            self.c.execute(
                select(func.count())
                .select_from(t.item)
                .where(t.item.c.scope_id == scope_id, t.item.c.deleted_at.is_(None))
            ).scalar_one()
        )

    def remove_scope(self, scope_id: int) -> None:
        """Remove a scope without live items, with everything that hangs off it."""
        gone = select(t.item.c.id).where(t.item.c.scope_id == scope_id)
        self.c.execute(delete(t.folder).where(t.folder.c.scope_id == scope_id))
        self.c.execute(delete(t.memory_fact).where(t.memory_fact.c.item_id.in_(gone)))
        self.c.execute(delete(t.memory_rule).where(t.memory_rule.c.item_id.in_(gone)))
        self.c.execute(delete(t.item).where(t.item.c.scope_id == scope_id))
        for table in (
            t.scope_charter,
            t.scope_module,
            t.episode,
            t.memory_proposal,
            t.scope_memory_run,
            t.memory_summary,
        ):
            self.c.execute(delete(table).where(table.c.scope_id == scope_id))
        self.c.execute(delete(t.scope).where(t.scope.c.id == scope_id))

    def add_charter(self, scope_id: int, text: str, by: Attribution) -> int:
        latest = self.c.execute(
            select(func.max(t.scope_charter.c.version)).where(
                t.scope_charter.c.scope_id == scope_id
            )
        ).scalar_one_or_none()
        version = int(latest or 0) + 1
        self.c.execute(
            t.scope_charter.insert().values(
                scope_id=scope_id,
                version=version,
                text=text,
                saved_at=_ts(by.at),
                saved_by=by.actor,
                instance_id=by.instance_id,
            )
        )
        return version

    def charters(self, scope_id: int) -> list[CharterVersion]:
        rows = self.c.execute(
            select(t.scope_charter)
            .where(t.scope_charter.c.scope_id == scope_id)
            .order_by(t.scope_charter.c.version.desc())
        )
        return [
            CharterVersion(
                int(m["scope_id"]),
                int(m["version"]),
                str(m["text"]),
                str(m["saved_by"]),
                _dt(m["saved_at"]),
            )
            for m in (_m(r) for r in rows)
        ]

    def set_modules(self, scope_id: int, modules: list[str] | None) -> None:
        self.c.execute(delete(t.scope_module).where(t.scope_module.c.scope_id == scope_id))
        self.c.execute(
            update(t.scope)
            .where(t.scope.c.id == scope_id)
            .values(own_modules=0 if modules is None else 1)
        )
        for module in modules or []:
            self.c.execute(t.scope_module.insert().values(scope_id=scope_id, module=module))

    def own_modules(self, scope_id: int) -> list[str]:
        return [
            str(r[0])
            for r in self.c.execute(
                select(t.scope_module.c.module)
                .where(t.scope_module.c.scope_id == scope_id)
                .order_by(t.scope_module.c.module)
            )
        ]

    # ── items ───────────────────────────────────────────────────────────────
    def add_item(
        self, scope_id: int, kind: str, title: str, source: str, placed_by: str, by: Attribution
    ) -> int:
        try:
            with self.c.begin_nested():
                result = self.c.execute(
                    t.item.insert().values(
                        scope_id=scope_id,
                        kind=kind,
                        title=title,
                        source=source,
                        placed_by=placed_by,
                        created_at=_ts(by.at),
                        created_by=by.actor,
                        instance_id=by.instance_id,
                    )
                )
        except IntegrityError:
            raise ScopeMissing(f"there is no scope {scope_id}") from None
        return _new_id(result)

    def get_item(self, item_id: int) -> Item | None:
        row = self.c.execute(select(t.item).where(t.item.c.id == item_id)).first()
        return None if row is None else _item(row)

    def place_item(
        self, item_id: int, scope_id: int, placed_by: str, needs_review: str | None
    ) -> None:
        try:
            with self.c.begin_nested():
                self.c.execute(
                    update(t.item)
                    .where(t.item.c.id == item_id)
                    .values(scope_id=scope_id, placed_by=placed_by, needs_review=needs_review)
                )
                self.c.execute(
                    update(t.memory_fact)
                    .where(
                        t.memory_fact.c.item_id == item_id,
                        t.memory_fact.c.anchor_kind == SCOPE_ANCHOR,
                    )
                    .values(anchor_id=scope_id)
                )
        except IntegrityError:
            raise ScopeMissing(f"there is no scope {scope_id}") from None

    def delete_item(self, item_id: int, at: datetime) -> None:
        self.c.execute(update(t.item).where(t.item.c.id == item_id).values(deleted_at=_ts(at)))

    def rename_item(self, item_id: int, title: str) -> None:
        self.c.execute(update(t.item).where(t.item.c.id == item_id).values(title=title))

    def restore_item(self, item_id: int) -> None:
        self.c.execute(update(t.item).where(t.item.c.id == item_id).values(deleted_at=None))

    def set_item_scope(self, item_id: int, scope_id: int) -> None:
        self.c.execute(update(t.item).where(t.item.c.id == item_id).values(scope_id=scope_id))

    def set_item_call(self, item_id: int, call_id: str | None) -> None:
        self.c.execute(update(t.item).where(t.item.c.id == item_id).values(call_id=call_id))

    def items(self, kind: str | None = None) -> list[Item]:
        query = select(t.item).where(t.item.c.deleted_at.is_(None)).order_by(t.item.c.id)
        if kind is not None:
            query = query.where(t.item.c.kind == kind)
        return [_item(r) for r in self.c.execute(query)]

    def _set_source(self, item_id: int, source: str | None) -> None:
        if source is not None:
            self.c.execute(update(t.item).where(t.item.c.id == item_id).values(source=source))

    # ── facts and rules ─────────────────────────────────────────────────────
    def add_fact(
        self,
        item_id: int,
        text: str,
        confidence_pm: int,
        sensitive: bool,
        proposal_id: int | None,
        by: Attribution,
        anchor_kind: str = SCOPE_ANCHOR,
        anchor_id: int | None = None,
        fact_key: str | None = None,
        value: str | None = None,
    ) -> int:
        """Store a fact; returns its anchor id (MEM-008).

        A subject anchor follows merges to the surviving subject, puts the fact item in that
        subject's scope, and replaces the subject's current fact with the same key (SBJ-003).
        """
        found = self.get_item(item_id)
        if found is None:
            raise ScopeMissing(f"there is no item {item_id}")
        anchor = found.scope_id
        if anchor_kind == SUBJECT_ANCHOR:
            anchor = self.live_subject(anchor_id)
            subject_scope = self.c.execute(
                select(t.item.c.scope_id).where(t.item.c.id == anchor)
            ).scalar_one()
            self.c.execute(
                update(t.item).where(t.item.c.id == item_id).values(scope_id=subject_scope)
            )
        elif anchor_kind != SCOPE_ANCHOR:
            raise ValueError(f"unknown anchor kind {anchor_kind}")
        self.c.execute(
            t.memory_fact.insert().values(
                item_id=item_id,
                text=text,
                anchor_kind=anchor_kind,
                anchor_id=anchor,
                confidence_pm=confidence_pm,
                sensitive=int(sensitive),
                fact_key=fact_key,
                value=value,
                proposal_id=proposal_id,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )
        if anchor_kind == SUBJECT_ANCHOR and fact_key is not None:
            f, i = t.memory_fact, t.item
            current = (
                select(f.c.item_id)
                .join(i, i.c.id == f.c.item_id)
                .where(
                    f.c.anchor_kind == SUBJECT_ANCHOR,
                    f.c.anchor_id == anchor,
                    f.c.fact_key == fact_key,
                    f.c.replaced_by.is_(None),
                    f.c.item_id != item_id,
                    i.c.deleted_at.is_(None),
                )
            )
            self.c.execute(update(f).where(f.c.item_id.in_(current)).values(replaced_by=item_id))
        return anchor

    def live_subject(self, subject_id: int | None) -> int:
        """The subject a fact or link for ``subject_id`` goes to, following merges (MEM-008.c)."""
        seen: set[int] = set()
        current = subject_id
        while current is not None and current not in seen:
            seen.add(current)
            row = self.c.execute(
                select(t.subject.c.merged_into)
                .join(t.item, t.item.c.id == t.subject.c.item_id)
                .where(t.subject.c.item_id == current, t.item.c.deleted_at.is_(None))
            ).first()
            if row is None:
                raise SubjectMissing
            if row[0] is None:
                return current
            current = int(row[0])
        raise SubjectMissing

    def set_fact_anchor(self, item_id: int, anchor_id: int, replaced_by: int | None) -> None:
        self.c.execute(
            update(t.memory_fact)
            .where(t.memory_fact.c.item_id == item_id)
            .values(anchor_id=anchor_id, replaced_by=replaced_by)
        )

    def update_fact(
        self,
        item_id: int,
        by: Attribution,
        *,
        text: str | None = None,
        sensitive: bool | None = None,
        source: str | None = None,
        confidence_pm: int | None = None,
        proposal_id: int | None = None,
    ) -> None:
        values: dict[str, object] = {"updated_at": _ts(by.at), "updated_by": by.actor}
        for key, value in (
            ("text", text),
            ("sensitive", None if sensitive is None else int(sensitive)),
            ("confidence_pm", confidence_pm),
            ("proposal_id", proposal_id),
        ):
            if value is not None:
                values[key] = value
        self.c.execute(
            update(t.memory_fact).where(t.memory_fact.c.item_id == item_id).values(**values)
        )
        self._set_source(item_id, source)

    def _facts(self, *where: Any) -> list[Fact]:
        f, i = t.memory_fact, t.item
        rows = self.c.execute(
            select(f, i.c.scope_id, i.c.source, i.c.created_at)
            .join(i, i.c.id == f.c.item_id)
            .where(i.c.deleted_at.is_(None), *where)
            .order_by(i.c.created_at, f.c.item_id)
        )
        return [
            Fact(
                int(m["item_id"]),
                int(m["scope_id"]),
                str(m["text"]),
                str(m["anchor_kind"]),
                int(m["anchor_id"]),
                str(m["source"]),
                int(m["confidence_pm"]),
                bool(m["sensitive"]),
                m["fact_key"],
                m["proposal_id"],
                _dt(m["created_at"]),
                _dt(m["updated_at"]),
                str(m["updated_by"]),
                m["value"],
                m["replaced_by"],
            )
            for m in (_m(r) for r in rows)
        ]

    def get_fact(self, item_id: int) -> Fact | None:
        found = self._facts(t.memory_fact.c.item_id == item_id)
        return found[0] if found else None

    def facts(
        self,
        scope_ids: list[int],
        include_sensitive: bool,
        anchor_kind: str | None = None,
        current_only: bool = True,
    ) -> list[Fact]:
        """Facts of ``scope_ids``; sensitive ones only when asked (MEM-004, SBJ-004)."""
        f = t.memory_fact
        where: list[Any] = [t.item.c.scope_id.in_(scope_ids)]
        if not include_sensitive:
            where.append(f.c.sensitive == 0)
        if anchor_kind is not None:
            where.append(f.c.anchor_kind == anchor_kind)
        if current_only:
            where.append(f.c.replaced_by.is_(None))
        return self._facts(*where)

    def subject_facts(
        self, subject_ids: list[int], include_sensitive: bool, current_only: bool = True
    ) -> list[Fact]:
        f = t.memory_fact
        where: list[Any] = [f.c.anchor_kind == SUBJECT_ANCHOR, f.c.anchor_id.in_(subject_ids)]
        if not include_sensitive:
            where.append(f.c.sensitive == 0)
        if current_only:
            where.append(f.c.replaced_by.is_(None))
        return self._facts(*where)

    def keyed_facts(self) -> list[Fact]:
        """Every current fact with a well-known key (TSK-001, SBJ-005, SBJ-009)."""
        f = t.memory_fact
        return self._facts(f.c.fact_key.is_not(None), f.c.replaced_by.is_(None))

    def add_rule(
        self,
        item_id: int,
        text: str,
        proposal_id: int | None,
        by: Attribution,
        workload: str | None = None,
    ) -> None:
        self.c.execute(
            t.memory_rule.insert().values(
                item_id=item_id,
                text=text,
                workload=workload,
                proposal_id=proposal_id,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )

    def update_rule(
        self,
        item_id: int,
        by: Attribution,
        *,
        text: str | None = None,
        source: str | None = None,
        proposal_id: int | None = None,
    ) -> None:
        values: dict[str, object] = {"updated_at": _ts(by.at), "updated_by": by.actor}
        for key, value in (
            ("text", text),
            ("proposal_id", proposal_id),
        ):
            if value is not None:
                values[key] = value
        self.c.execute(
            update(t.memory_rule).where(t.memory_rule.c.item_id == item_id).values(**values)
        )
        self._set_source(item_id, source)

    def _rules(self, *where: Any) -> list[Rule]:
        r, i = t.memory_rule, t.item
        rows = self.c.execute(
            select(r, i.c.scope_id, i.c.source, i.c.created_at)
            .join(i, i.c.id == r.c.item_id)
            .where(i.c.deleted_at.is_(None), *where)
            .order_by(i.c.created_at, r.c.item_id)
        )
        return [
            Rule(
                int(m["item_id"]),
                int(m["scope_id"]),
                str(m["text"]),
                str(m["source"]),
                m["proposal_id"],
                _dt(m["created_at"]),
                _dt(m["updated_at"]),
                str(m["updated_by"]),
                m["workload"],
            )
            for m in (_m(row) for row in rows)
        ]

    def get_rule(self, item_id: int) -> Rule | None:
        found = self._rules(t.memory_rule.c.item_id == item_id)
        return found[0] if found else None

    def rules(self, scope_ids: list[int]) -> list[Rule]:
        return self._rules(t.item.c.scope_id.in_(scope_ids))

    # ── episodes ────────────────────────────────────────────────────────────
    def add_episode(
        self,
        scope_id: int,
        item_id: int | None,
        what: str,
        why: str,
        outcome: Outcome,
        by: Attribution,
    ) -> int:
        result = self.c.execute(
            t.episode.insert().values(
                scope_id=scope_id,
                item_id=item_id,
                actor=by.actor,
                instance_id=by.instance_id,
                what=what,
                why=why,
                outcome=outcome.value,
                at=_ts(by.at),
            )
        )
        return _new_id(result)

    def episodes(self, scope_ids: list[int], offset: int, limit: int) -> list[Episode]:
        e = t.episode
        rows = self.c.execute(
            select(e)
            .where(e.c.scope_id.in_(scope_ids))
            .order_by(e.c.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return [_episode(r) for r in rows]

    def get_episode(self, episode_id: int) -> Episode | None:
        row = self.c.execute(select(t.episode).where(t.episode.c.id == episode_id)).first()
        return None if row is None else _episode(row)

    def count_episodes(self, scope_ids: list[int]) -> int:
        return int(
            self.c.execute(
                select(func.count())
                .select_from(t.episode)
                .where(t.episode.c.scope_id.in_(scope_ids))
            ).scalar_one()
        )

    def episodes_after(self, scope_id: int, after_id: int) -> list[Episode]:
        e = t.episode
        rows = self.c.execute(
            select(e).where(e.c.scope_id == scope_id, e.c.id > after_id).order_by(e.c.id)
        )
        return [_episode(r) for r in rows]

    # ── proposals and runs ──────────────────────────────────────────────────
    def add_proposal(
        self,
        scope_id: int,
        op: str,
        target_item_id: int | None,
        text: str,
        reason: str,
        episode_ids: tuple[int, ...],
        confidence_pm: int,
        call_id: str,
        base_charter_version: int,
        by: Attribution,
    ) -> int:
        result = self.c.execute(
            t.memory_proposal.insert().values(
                scope_id=scope_id,
                op=op,
                target_item_id=target_item_id,
                text=text,
                reason=reason,
                episode_ids=json.dumps(list(episode_ids)),
                confidence_pm=confidence_pm,
                status="pending",
                call_id=call_id,
                base_charter_version=base_charter_version,
                created_at=_ts(by.at),
                created_by=by.actor,
                instance_id=by.instance_id,
            )
        )
        return _new_id(result)

    def get_proposal(self, proposal_id: int) -> Proposal | None:
        row = self.c.execute(
            select(t.memory_proposal).where(t.memory_proposal.c.id == proposal_id)
        ).first()
        return None if row is None else _proposal(row)

    def proposals(self, scope_ids: list[int], pending_only: bool) -> list[Proposal]:
        p = t.memory_proposal
        query = select(p).where(p.c.scope_id.in_(scope_ids))
        if pending_only:
            query = query.where(p.c.status == "pending")
        return [_proposal(r) for r in self.c.execute(query.order_by(p.c.id))]

    def decide_proposal(self, proposal_id: int, status: str, by: Attribution) -> None:
        self.c.execute(
            update(t.memory_proposal)
            .where(t.memory_proposal.c.id == proposal_id)
            .values(status=status, decided_by=by.actor, decided_at=_ts(by.at))
        )

    def reopen_proposal(self, proposal_id: int) -> None:
        """A decision on it was undone: it waits again (BRF-011)."""
        self.c.execute(
            update(t.memory_proposal)
            .where(t.memory_proposal.c.id == proposal_id)
            .values(status="pending", decided_by=None, decided_at=None)
        )

    def set_proposal_action(self, proposal_id: int, action_id: int) -> None:
        self.c.execute(
            update(t.memory_proposal)
            .where(t.memory_proposal.c.id == proposal_id)
            .values(action_id=action_id)
        )

    def last_memory_run(self, scope_id: int) -> int:
        value = self.c.execute(
            select(t.scope_memory_run.c.last_episode_id).where(
                t.scope_memory_run.c.scope_id == scope_id
            )
        ).scalar_one_or_none()
        return int(value or 0)

    def set_memory_run(self, scope_id: int, last_episode_id: int) -> None:
        r = t.scope_memory_run
        self.c.execute(delete(r).where(r.c.scope_id == scope_id))
        self.c.execute(r.insert().values(scope_id=scope_id, last_episode_id=last_episode_id))

    # ── summaries (MEM-015) ─────────────────────────────────────────────────
    def summary(self, scope_id: int) -> MemorySummary | None:
        m = t.memory_summary
        row = self.c.execute(select(m).where(m.c.scope_id == scope_id)).one_or_none()
        if row is None:
            return None
        return MemorySummary(
            row.scope_id,
            row.text,
            tuple(int(i) for i in json.loads(row.item_ids)),
            _dt(row.made_at),
            row.call_id,
        )

    def set_summary(self, found: MemorySummary) -> None:
        self.drop_summary(found.scope_id)
        self.c.execute(
            t.memory_summary.insert().values(
                scope_id=found.scope_id,
                text=found.text,
                item_ids=json.dumps(list(found.item_ids)),
                made_at=_ts(found.made_at),
                call_id=found.call_id,
            )
        )

    def drop_summary(self, scope_id: int) -> None:
        m = t.memory_summary
        self.c.execute(delete(m).where(m.c.scope_id == scope_id))
