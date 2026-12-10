"""The assistant's records on SQLCipher (assistant-core, design D2 to D10)."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy import Connection, Row, and_, delete, func, insert, or_, select, update

from autodo.adapters.sqlite import tables as t
from autodo.ports.assistant import (
    Action,
    AutonomySetting,
    ChatMessage,
    Conversation,
    Feedback,
    Graduation,
    Link,
    NewAction,
    PersonalCase,
    Question,
    State,
    Subject,
    SubjectKind,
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


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _load(value: str | None) -> Any:
    return None if value is None else json.loads(value)


def _action(row: Row[Any]) -> Action:
    m = _m(row)
    return Action(
        id=int(m["id"]),
        scope_id=int(m["scope_id"]),
        tool=str(m["tool"]),
        effect=str(m["effect"]),
        level=str(m["level"]),
        actor=str(m["actor"]),
        instance_id=str(m["instance_id"]),
        inputs=dict(json.loads(m["inputs"])),
        proposed_inputs=_load(m["proposed_inputs"]),
        reason=str(m["reason"]),
        call_ids=tuple(str(c) for c in json.loads(m["call_ids"])),
        context_items=tuple(int(i) for i in json.loads(m["context_items"])),
        state=State(m["state"]),
        result=_load(m["result"]),
        error=m["error"],
        item_id=m["item_id"],
        created_at=_dt(m["created_at"]),
        decided_by=m["decided_by"],
        decided_at=_opt_dt(m["decided_at"]),
        undone_by=m["undone_by"],
        undone_at=_opt_dt(m["undone_at"]),
        note=m["note"],
        job_run_id=m["job_run_id"],
        restores=m["restores"],
    )


def _link(row: Row[Any]) -> Link:
    m = _m(row)
    return Link(
        int(m["id"]),
        int(m["from_item"]),
        int(m["to_item"]),
        str(m["type"]),
        int(m["confidence_pm"]),
        str(m["state"]),
        str(m["created_by"]),
        m["matcher"],
        _dt(m["created_at"]),
    )


def _message(row: Row[Any]) -> ChatMessage:
    m = _m(row)
    return ChatMessage(
        int(m["id"]),
        int(m["conversation_id"]),
        str(m["role"]),
        str(m["text"]),
        m["call_id"],
        tuple(json.loads(m["tool_events"])),
        m["vote"],
        str(m["state"]),
        m["waiting_reason"],
        _dt(m["at"]),
        m["model_name"],
        m["model_class"],
    )


def _question(row: Row[Any]) -> Question:
    m = _m(row)
    return Question(
        int(m["id"]),
        int(m["scope_id"]),
        m["item_id"],
        str(m["text"]),
        str(m["raised_by"]),
        str(m["state"]),
        m["conversation_id"],
        _dt(m["at"]),
        tuple(json.loads(m["answers"])) if m["answers"] else (),
        m["answer"],
    )


class AssistantStoreMixin:
    """The :class:`~autodo.ports.assistant.AssistantSession` part of the SQLite session."""

    c: Connection

    # ── autonomy ────────────────────────────────────────────────────────────
    def set_autonomy(self, scope_id: int, tool: str, level: str | None, by: Attribution) -> None:
        a = t.autonomy
        self.c.execute(delete(a).where(a.c.scope_id == scope_id, a.c.tool == tool))
        self.c.execute(
            a.insert().values(
                scope_id=scope_id,
                tool=tool,
                level=level,
                set_by=by.actor,
                set_at=_ts(by.at),
                instance_id=by.instance_id,
            )
        )

    def autonomy(self, tool: str | None = None) -> list[AutonomySetting]:
        a = t.autonomy
        query = select(a).order_by(a.c.set_at)
        if tool is not None:
            query = query.where(a.c.tool == tool)
        return [
            AutonomySetting(
                int(m["scope_id"]), str(m["tool"]), m["level"], str(m["set_by"]), _dt(m["set_at"])
            )
            for m in (_m(r) for r in self.c.execute(query))
        ]

    # ── actions ─────────────────────────────────────────────────────────────
    def add_action(self, new: NewAction, by: Attribution) -> int:
        result = self.c.execute(
            t.action.insert().values(
                scope_id=new.scope_id,
                tool=new.tool,
                effect=new.effect,
                level=new.level,
                actor=new.actor,
                instance_id=by.instance_id,
                inputs=_json(new.inputs),
                reason=new.reason,
                call_ids=_json(list(new.call_ids)),
                context_items=_json(list(new.context_items)),
                state=new.state.value,
                created_at=_ts(by.at),
                job_run_id=new.job_run_id,
                restores=new.restores,
            )
        )
        return _new_id(result)

    def get_action(self, action_id: int) -> Action | None:
        row = self.c.execute(select(t.action).where(t.action.c.id == action_id)).first()
        return None if row is None else _action(row)

    def transition(self, action_id: int, old: State, new: State, by: Attribution) -> bool:
        """Compare-and-set the state; ``False`` when it was not ``old`` (ACT-002.a)."""
        result = self.c.execute(
            update(t.action)
            .where(t.action.c.id == action_id, t.action.c.state == old.value)
            .values(state=new.value, decided_by=by.actor, decided_at=_ts(by.at))
        )
        return bool(result.rowcount)

    def finish_action(
        self,
        action_id: int,
        state: State,
        result: dict[str, Any] | None,
        error: str | None,
        item_id: int | None,
    ) -> None:
        self.c.execute(
            update(t.action)
            .where(t.action.c.id == action_id)
            .values(
                state=state.value,
                result=None if result is None else _json(result),
                error=error,
                item_id=item_id,
            )
        )

    def edit_action(self, action_id: int, inputs: dict[str, Any]) -> None:
        found = self.get_action(action_id)
        if found is None:
            return
        self.c.execute(
            update(t.action)
            .where(t.action.c.id == action_id)
            .values(inputs=_json(inputs), proposed_inputs=_json(found.inputs))
        )

    def set_action_note(self, action_id: int, note: str | None) -> None:
        self.c.execute(update(t.action).where(t.action.c.id == action_id).values(note=note))

    def set_action_error(self, action_id: int, error: str | None) -> None:
        self.c.execute(update(t.action).where(t.action.c.id == action_id).values(error=error))

    def mark_undone(self, action_id: int, by: Attribution) -> bool:
        result = self.c.execute(
            update(t.action)
            .where(t.action.c.id == action_id, t.action.c.state == State.APPLIED.value)
            .values(state=State.UNDONE.value, undone_by=by.actor, undone_at=_ts(by.at), error=None)
        )
        return bool(result.rowcount)

    def _action_filter(
        self,
        scope_ids: list[int] | None,
        tool: str | None,
        states: list[State] | None,
        actor: str | None = None,
        item_id: int | None = None,
        since: datetime | None = None,
    ) -> list[Any]:
        a = t.action
        where: list[Any] = []
        if scope_ids is not None:
            where.append(a.c.scope_id.in_(scope_ids))
        if tool is not None:
            where.append(a.c.tool == tool)
        if states is not None:
            where.append(a.c.state.in_([s.value for s in states]))
        if actor is not None:
            where.append(a.c.actor == actor)
        if item_id is not None:
            where.append(a.c.item_id == item_id)
        if since is not None:
            where.append(a.c.created_at > _ts(since))
        return where

    def actions(
        self,
        scope_ids: list[int] | None = None,
        tool: str | None = None,
        states: list[State] | None = None,
        actor: str | None = None,
        item_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
        since: datetime | None = None,
    ) -> list[Action]:
        where = self._action_filter(scope_ids, tool, states, actor, item_id, since)
        rows = self.c.execute(
            select(t.action)
            .where(*where)
            .order_by(t.action.c.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return [_action(r) for r in rows]

    def count_actions(
        self,
        scope_ids: list[int] | None = None,
        tool: str | None = None,
        states: list[State] | None = None,
    ) -> int:
        where = self._action_filter(scope_ids, tool, states)
        return int(
            self.c.execute(select(func.count()).select_from(t.action).where(*where)).scalar_one()
        )

    # ── links ───────────────────────────────────────────────────────────────
    def add_link(
        self,
        from_item: int,
        to_item: int,
        type: str,
        confidence_pm: int,
        state: str,
        by: Attribution,
    ) -> int:
        result = self.c.execute(
            t.link.insert().values(
                from_item=from_item,
                to_item=to_item,
                type=type,
                confidence_pm=confidence_pm,
                state=state,
                created_by=by.actor,
                created_at=_ts(by.at),
                instance_id=by.instance_id,
            )
        )
        return _new_id(result)

    def restore_link(self, link: Link) -> None:
        self.c.execute(
            insert(t.link).values(
                id=link.id,
                from_item=link.from_item,
                to_item=link.to_item,
                type=link.type,
                confidence_pm=link.confidence_pm,
                state=link.state,
                created_by=link.created_by,
                matcher=link.matcher,
                created_at=_ts(link.created_at),
                instance_id="",
            )
        )

    def find_link(self, from_item: int, to_item: int, type: str) -> Link | None:
        k = t.link.c
        row = self.c.execute(
            select(t.link).where(k.from_item == from_item, k.to_item == to_item, k.type == type)
        ).first()
        return None if row is None else _link(row)

    def get_link(self, link_id: int) -> Link | None:
        row = self.c.execute(select(t.link).where(t.link.c.id == link_id)).first()
        return None if row is None else _link(row)

    def remove_link(self, link_id: int) -> None:
        self.c.execute(delete(t.link).where(t.link.c.id == link_id))

    def links_of(self, item_id: int) -> list[Link]:
        k = t.link.c
        rows = self.c.execute(
            select(t.link)
            .where(or_(k.from_item == item_id, k.to_item == item_id))
            .order_by(k.type, k.id)
        )
        return [_link(r) for r in rows]

    def confirm_link(self, link_id: int, matcher: str | None) -> None:
        self.c.execute(
            update(t.link).where(t.link.c.id == link_id).values(state="confirmed", matcher=matcher)
        )

    def proposed_links(self) -> list[Link]:
        """Links waiting for a user's yes (LNK-003), oldest first."""
        k = t.link.c
        rows = self.c.execute(select(t.link).where(k.state == "proposed").order_by(k.id))
        return [_link(r) for r in rows]

    def set_link_state(self, link_id: int, state: str) -> None:
        self.c.execute(update(t.link).where(t.link.c.id == link_id).values(state=state))

    def set_possible_duplicate(self, item_id: int, duplicate_of: int | None) -> None:
        """Clear or restore a subject's possible-duplicate mark (SBJ-005)."""
        self.c.execute(
            update(t.subject)
            .where(t.subject.c.item_id == item_id)
            .values(possible_duplicate_of=duplicate_of)
        )

    def move_link_end(self, link_id: int, from_item: int, to_item: int) -> None:
        self.c.execute(
            update(t.link)
            .where(t.link.c.id == link_id)
            .values(from_item=from_item, to_item=to_item)
        )

    # ── subjects ────────────────────────────────────────────────────────────
    def kind_by_name(self, name: str) -> SubjectKind | None:
        k = t.subject_kind
        row = self.c.execute(select(k).where(k.c.name_key == name.casefold())).first()
        return None if row is None else SubjectKind(int(row.id), str(row.name))

    def add_kind(self, name: str, by: Attribution) -> int:
        result = self.c.execute(
            t.subject_kind.insert().values(
                name=name, name_key=name.casefold(), created_at=_ts(by.at), created_by=by.actor
            )
        )
        return _new_id(result)

    def kinds(self) -> list[SubjectKind]:
        k = t.subject_kind
        return [
            SubjectKind(int(r.id), str(r.name))
            for r in self.c.execute(select(k).order_by(k.c.name_key))
        ]

    def add_subject(self, item_id: int, kind_id: int, duplicate_of: int | None) -> None:
        self.c.execute(
            t.subject.insert().values(
                item_id=item_id, kind_id=kind_id, possible_duplicate_of=duplicate_of
            )
        )

    def _subjects(self, *where: Any) -> list[Subject]:
        s, i, k = t.subject, t.item, t.subject_kind
        rows = self.c.execute(
            select(
                s,
                i.c.title,
                i.c.scope_id,
                i.c.created_by,
                i.c.created_at,
                k.c.name.label("kind_name"),
            )
            .join(i, i.c.id == s.c.item_id)
            .join(k, k.c.id == s.c.kind_id)
            .where(i.c.deleted_at.is_(None), *where)
            .order_by(k.c.name_key, i.c.title, s.c.item_id)
        )
        found: list[Subject] = []
        for m in (_m(r) for r in rows):
            item_id = int(m["item_id"])
            found.append(
                Subject(
                    item_id,
                    str(m["title"]),
                    int(m["kind_id"]),
                    str(m["kind_name"]),
                    int(m["scope_id"]),
                    m["merged_into"],
                    m["possible_duplicate_of"],
                    str(m["created_by"]),
                    _dt(m["created_at"]),
                    tuple(a for _id, a, _f in self.aliases(item_id)),
                )
            )
        return found

    def get_subject(self, item_id: int) -> Subject | None:
        found = self._subjects(t.subject.c.item_id == item_id)
        return found[0] if found else None

    def subjects(self, include_merged: bool = False) -> list[Subject]:
        where: list[Any] = [] if include_merged else [t.subject.c.merged_into.is_(None)]
        return self._subjects(*where)

    def set_merged(self, item_id: int, into: int | None) -> None:
        self.c.execute(
            update(t.subject).where(t.subject.c.item_id == item_id).values(merged_into=into)
        )

    def add_alias(self, subject_id: int, alias: str, from_subject: int | None) -> int:
        result = self.c.execute(
            t.subject_alias.insert().values(
                subject_id=subject_id, alias=alias, from_subject_id=from_subject
            )
        )
        return _new_id(result)

    def remove_alias(self, alias_id: int) -> None:
        self.c.execute(delete(t.subject_alias).where(t.subject_alias.c.id == alias_id))

    def aliases(self, subject_id: int) -> list[tuple[int, str, int | None]]:
        a = t.subject_alias
        rows = self.c.execute(select(a).where(a.c.subject_id == subject_id).order_by(a.c.id))
        return [(int(r.id), str(r.alias), r.from_subject_id) for r in rows]

    def move_alias(self, alias_id: int, subject_id: int) -> None:
        self.c.execute(
            update(t.subject_alias)
            .where(t.subject_alias.c.id == alias_id)
            .values(subject_id=subject_id)
        )

    # ── conversations, messages and questions ───────────────────────────────
    def add_conversation(self, item_id: int, user: str, mode: str, by: Attribution) -> None:
        del by
        self.c.execute(
            t.conversation.insert().values(
                item_id=item_id, user_name=user, mode=mode, step=0, answers="{}"
            )
        )

    def _conversations(self, *where: Any) -> list[Conversation]:
        cv, i = t.conversation, t.item
        rows = self.c.execute(
            select(cv, i.c.scope_id, i.c.title, i.c.created_at)
            .join(i, i.c.id == cv.c.item_id)
            .where(i.c.deleted_at.is_(None), *where)
            .order_by(cv.c.item_id.desc())
        )
        return [
            Conversation(
                int(m["item_id"]),
                int(m["scope_id"]),
                str(m["user_name"]),
                str(m["title"]),
                str(m["mode"]),
                int(m["step"]),
                dict(json.loads(m["answers"])),
                _dt(m["created_at"]),
                m["model_id"],
            )
            for m in (_m(r) for r in rows)
        ]

    def get_conversation(self, item_id: int) -> Conversation | None:
        found = self._conversations(t.conversation.c.item_id == item_id)
        return found[0] if found else None

    def conversations(self, user: str | None = None) -> list[Conversation]:
        where: list[Any] = [] if user is None else [t.conversation.c.user_name == user]
        return self._conversations(*where)

    def set_conversation_step(self, item_id: int, step: int, answers: dict[str, str]) -> None:
        self.c.execute(
            update(t.conversation)
            .where(t.conversation.c.item_id == item_id)
            .values(step=step, answers=_json(answers))
        )

    def add_message(
        self,
        conversation_id: int,
        role: str,
        text: str,
        state: str,
        by: Attribution,
        call_id: str | None = None,
        tool_events: list[dict[str, Any]] | None = None,
        model: tuple[str, str] | None = None,
    ) -> int:
        result = self.c.execute(
            t.chat_message.insert().values(
                conversation_id=conversation_id,
                role=role,
                text=text,
                call_id=call_id,
                tool_events=_json(tool_events or []),
                state=state,
                at=_ts(by.at),
                actor=by.actor,
                model_name=None if model is None else model[0],
                model_class=None if model is None else model[1],
            )
        )
        return _new_id(result)

    def set_conversation_model(self, item_id: int, model_id: int | None) -> None:
        self.c.execute(
            update(t.conversation)
            .where(t.conversation.c.item_id == item_id)
            .values(model_id=model_id)
        )

    def get_message(self, message_id: int) -> ChatMessage | None:
        row = self.c.execute(
            select(t.chat_message).where(t.chat_message.c.id == message_id)
        ).first()
        return None if row is None else _message(row)

    def messages(self, conversation_id: int) -> list[ChatMessage]:
        m = t.chat_message
        rows = self.c.execute(
            select(m).where(m.c.conversation_id == conversation_id).order_by(m.c.id)
        )
        return [_message(r) for r in rows]

    def set_message_state(self, message_id: int, state: str, waiting_reason: str | None) -> None:
        self.c.execute(
            update(t.chat_message)
            .where(t.chat_message.c.id == message_id)
            .values(state=state, waiting_reason=waiting_reason)
        )

    def set_vote(self, message_id: int, vote: str) -> None:
        self.c.execute(
            update(t.chat_message).where(t.chat_message.c.id == message_id).values(vote=vote)
        )

    def add_question(
        self,
        scope_id: int,
        item_id: int | None,
        text: str,
        by: Attribution,
        answers: tuple[str, ...] = (),
    ) -> int:
        result = self.c.execute(
            t.question.insert().values(
                scope_id=scope_id,
                item_id=item_id,
                text=text,
                raised_by=by.actor,
                state="open",
                at=_ts(by.at),
                instance_id=by.instance_id,
                answers=json.dumps(list(answers)) if answers else None,
            )
        )
        return _new_id(result)

    def get_question(self, question_id: int) -> Question | None:
        row = self.c.execute(select(t.question).where(t.question.c.id == question_id)).first()
        return None if row is None else _question(row)

    def questions(self, state: str | None = "open") -> list[Question]:
        q = t.question
        query = select(q).order_by(q.c.id.desc())
        if state is not None:
            query = query.where(q.c.state == state)
        return [_question(r) for r in self.c.execute(query)]

    def close_question(
        self, question_id: int, state: str, conversation_id: int | None, answer: str | None = None
    ) -> None:
        self.c.execute(
            update(t.question)
            .where(t.question.c.id == question_id)
            .values(state=state, conversation_id=conversation_id, answer=answer)
        )

    # ── the briefing ────────────────────────────────────────────────────────
    def visit_briefing(self, user: str, at: datetime) -> datetime | None:
        """Record a visit; returns the time of the previous one (BRF-002)."""
        v = t.briefing_visit
        row = self.c.execute(select(v).where(v.c.user_name == user)).first()
        previous = None if row is None else _dt(str(row.last_at))
        self.c.execute(delete(v).where(v.c.user_name == user))
        self.c.execute(
            v.insert().values(
                user_name=user,
                previous_at=None if previous is None else _ts(previous),
                last_at=_ts(at),
            )
        )
        return previous

    # ── feedback, inputs and personal evals ─────────────────────────────────
    def set_feedback(self, call_id: str, user: str, outcome: str, at: datetime) -> None:
        f = t.model_feedback
        self.c.execute(delete(f).where(f.c.call_id == call_id, f.c.user_name == user))
        self.c.execute(
            f.insert().values(call_id=call_id, user_name=user, outcome=outcome, at=_ts(at))
        )

    def feedback(self, since: datetime | None = None) -> list[Feedback]:
        f = t.model_feedback
        query = select(f).order_by(f.c.at, f.c.call_id)
        if since is not None:
            query = query.where(f.c.at >= _ts(since))
        return [
            Feedback(str(r.call_id), str(r.user_name), str(r.outcome), _dt(str(r.at)))
            for r in self.c.execute(query)
        ]

    def keep_input(self, call_id: str, workload: str, data: dict[str, Any], at: datetime) -> None:
        self.c.execute(
            t.call_input.insert().values(
                call_id=call_id, workload=workload, input=_json(data), at=_ts(at)
            )
        )

    def kept_input(self, call_id: str) -> tuple[str, dict[str, Any]] | None:
        row = self.c.execute(select(t.call_input).where(t.call_input.c.call_id == call_id)).first()
        return None if row is None else (str(row.workload), dict(json.loads(str(row.input))))

    def add_personal_case(
        self, workload: str, data: dict[str, Any], expect: dict[str, Any], at: datetime, keep: int
    ) -> None:
        p = t.personal_eval_case
        self.c.execute(
            p.insert().values(
                workload=workload, input=_json(data), expect=_json(expect), at=_ts(at)
            )
        )
        ids = [
            int(r[0])
            for r in self.c.execute(
                select(p.c.id).where(p.c.workload == workload).order_by(p.c.id.desc())
            )
        ]
        if len(ids) > keep:
            self.c.execute(delete(p).where(p.c.id.in_(ids[keep:])))

    def personal_cases(self, workload: str | None = None) -> list[PersonalCase]:
        p = t.personal_eval_case
        query = select(p).order_by(p.c.id)
        if workload is not None:
            query = query.where(p.c.workload == workload)
        return [
            PersonalCase(
                int(r.id),
                str(r.workload),
                dict(json.loads(str(r.input))),
                dict(json.loads(str(r.expect))),
                _dt(str(r.at)),
            )
            for r in self.c.execute(query)
        ]

    def delete_personal_case(self, case_id: int) -> None:
        self.c.execute(delete(t.personal_eval_case).where(t.personal_eval_case.c.id == case_id))

    def add_personal_result(
        self, connection_id: int, workload: str, cases: int, accuracy_pm: int, at: datetime
    ) -> None:
        self.c.execute(
            t.personal_eval_result.insert().values(
                connection_id=connection_id,
                workload=workload,
                cases=cases,
                accuracy_pm=accuracy_pm,
                at=_ts(at),
            )
        )

    def personal_results(self) -> dict[tuple[int, str], tuple[int, int, datetime]]:
        """The latest personal accuracy per connection and workload: (accuracy, cases, at)."""
        p = t.personal_eval_result
        found: dict[tuple[int, str], tuple[int, int, datetime]] = {}
        for r in self.c.execute(select(p).order_by(p.c.at, p.c.id)):
            found[(int(r.connection_id), str(r.workload))] = (
                int(r.accuracy_pm),
                int(r.cases),
                _dt(str(r.at)),
            )
        return found

    def get_graduation(self, workload: str) -> Graduation | None:
        g = t.workload_graduation
        row = self.c.execute(select(g).where(g.c.workload == workload)).first()
        if row is None:
            return None
        return Graduation(
            str(row.workload),
            bool(row.enabled),
            int(row.window),
            int(row.rate_pm),
            bool(row.paused),
            int(row.share_pm),
        )

    def set_graduation(self, graduation: Graduation, changed_at: datetime) -> None:
        g = t.workload_graduation
        self.c.execute(delete(g).where(g.c.workload == graduation.workload))
        self.c.execute(
            g.insert().values(
                workload=graduation.workload,
                enabled=int(graduation.enabled),
                window=graduation.window,
                rate_pm=graduation.rate_pm,
                paused=int(graduation.paused),
                share_pm=graduation.share_pm,
                changed_at=_ts(changed_at),
            )
        )

    def accepted_attempts(self, call_ids: list[str]) -> dict[str, tuple[int, str, str, str]]:
        """Per call: the accepted attempt's connection id, name, class and workload (MSC-006)."""
        a = t.llm_attempt
        found: dict[str, tuple[int, str, str, str]] = {}
        if not call_ids:
            return found
        rows = self.c.execute(
            select(a).where(
                a.c.call_id.in_(call_ids),
                a.c.outcome.in_(("accepted", "low confidence")),
                and_(a.c.workload == a.c.billed_workload),
            )
        )
        for r in rows:
            found[str(r.call_id)] = (
                int(r.connection_id),
                str(r.connection_name),
                str(r.model_class),
                str(r.workload),
            )
        return found
