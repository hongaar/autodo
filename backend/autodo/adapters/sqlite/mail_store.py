"""Mail connections, mailboxes, mails and their locations in the working database (mail-source)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Row, delete, func, insert, or_, select, update
from sqlalchemy.exc import IntegrityError

from autodo.adapters.sqlite import tables as t
from autodo.core.mail.rules import ConnectionFields, TidyFields
from autodo.ports.mail import (
    CertificateInfo,
    Location,
    MailboxRecord,
    MailConnectionRecord,
    MailRecord,
    NewMail,
    Security,
    Triage,
    Wait,
    WaitingAction,
)
from autodo.ports.store import Attribution

if TYPE_CHECKING:
    from sqlalchemy import Connection

MAIL_KIND = "mail"


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _dt(value: str | None) -> datetime | None:
    return None if value is None else datetime.fromisoformat(value)


def _req(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _cert(text: str | None) -> CertificateInfo | None:
    if not text:
        return None
    data = json.loads(text)
    return CertificateInfo(data["fingerprint"], data["subject"], data["from"], data["to"])


def _connection(row: Row[Any]) -> MailConnectionRecord:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    return MailConnectionRecord(
        int(m["id"]),
        str(m["name"]),
        str(m["host"]),
        int(m["port"]),
        Security(str(m["security"])),
        str(m["user_name"]),
        str(m["password"]),
        int(m["scope_id"]),
        bool(m["sweep_sent"]),
        m["pinned"],
        _cert(m["pending_cert"]),
        str(m["tied_instance_id"]),
        m["state"],
        m["last_error"],
        _dt(m["last_attempt_at"]),
        _dt(m["last_success_at"]),
        _dt(m["last_test_at"]),
        None if m["last_test_ok"] is None else bool(m["last_test_ok"]),
        str(m["last_test_message"]),
        _req(m["created_at"]),
        _dt(m["removed_at"]),
        bool(m["tidy"]),
        str(m["label_mode"]),
        str(m["label_prefix"]),
        str(m["completed_folder"]),
        None if m["keywords_ok"] is None else bool(m["keywords_ok"]),
        str(m["webmail"]),
    )


def _mailbox(row: Row[Any]) -> MailboxRecord:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    return MailboxRecord(
        int(m["connection_id"]),
        str(m["name"]),
        int(m["uidvalidity"]),
        int(m["last_uid"]),
        int(m["start_uid"]),
        _req(m["from_at"]),
        m["backfill_days"],
        _dt(m["backfill_since"]),
        m["backfill_by"],
        _dt(m["backfill_at"]),
        bool(m["backfill_done"]),
        bool(m["backfill_tidy"]),
    )


def _mail(row: Row[Any]) -> MailRecord:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    return MailRecord(
        int(m["item_id"]),
        int(m["scope_id"]),
        int(m["connection_id"]),
        str(m["stable_id"]),
        str(m["sha256"]),
        m["message_id"],
        str(m["adapter_version"]),
        int(m["batch_id"]),
        _dt(m["internal_date"]),
        str(m["sender"]),
        str(m["recipients"]),
        str(m["cc"]),
        str(m["subject"]),
        _dt(m["sent_at"]),
        int(m["size"]),
        bool(m["backfill"]),
        _req(m["imported_at"]),
        m["in_reply_to"],
        m["refs"],
    )


def _wait(row: Row[Any]) -> Wait:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    return Wait(
        int(m["item_id"]),
        int(m["connection_id"]),
        str(m["state"]),
        _req(m["sent_at"]),
        m["ask"],
        m["reason"],
        m["call_id"],
        m["answer_item_id"],
        m["todo_action_id"],
        m["ended_by"],
        _dt(m["ended_at"]),
    )


def _triage(row: Row[Any]) -> Triage:
    return _triage_of(row._mapping)  # pyright: ignore[reportPrivateUsage]


def _triage_of(m: Any) -> Triage:
    return Triage(
        int(m["item_id"]),
        int(m["connection_id"]),
        str(m["state"]),
        bool(m["placed"]),
        bool(m["categorise"]),
        bool(m["tidy"]),
        bool(m["seen"]),
        m["category"],
        m["confidence_pm"],
        m["reason"],
        m["review"],
        m["call_id"],
        m["model"],
        _dt(m["triaged_at"]),
        m["extract"],
        m["file"],
        bool(m["corrected"]),
        bool(m["completed"]),
        m["answered"],
        m["no_todo"],
        m["gist"],
        bool(m["record"]),
    )


def _waiting(row: Row[Any]) -> WaitingAction:
    m = row._mapping  # pyright: ignore[reportPrivateUsage]
    return WaitingAction(
        int(m["id"]),
        int(m["item_id"]),
        int(m["connection_id"]),
        int(m["scope_id"]),
        str(m["tool"]),
        json.loads(m["inputs"]),
        str(m["reason"]),
        str(m["mailbox"]),
        int(m["create_action_id"]),
    )


def _tidy_values(tidy: TidyFields) -> dict[str, Any]:
    return {
        "label_mode": tidy.label_mode,
        "label_prefix": tidy.label_prefix,
        "completed_folder": tidy.completed_folder,
    }


def cert_json(cert: CertificateInfo | None) -> str | None:
    if cert is None:
        return None
    return json.dumps(
        {
            "fingerprint": cert.fingerprint,
            "subject": cert.subject,
            "from": cert.not_before,
            "to": cert.not_after,
        }
    )


class MailStoreMixin:
    c: Connection

    if TYPE_CHECKING:

        def add_item(
            self, scope_id: int, kind: str, title: str, source: str, placed_by: str, by: Attribution
        ) -> int: ...

    # ── connections (CON-008 to CON-011) ────────────────────────────────────
    def add_mail_connection(
        self,
        fields: ConnectionFields,
        password: str,
        tied: str,
        by: Attribution,
        tidy: TidyFields | None = None,
    ) -> int:
        result = self.c.execute(
            insert(t.mail_connection).values(
                **(_tidy_values(tidy) if tidy else {}),
                name=fields.name,
                host=fields.host,
                port=fields.port,
                security=fields.security.value,
                user_name=fields.user,
                password=password,
                scope_id=fields.scope_id,
                sweep_sent=int(fields.sweep_sent),
                webmail=fields.webmail,
                tied_instance_id=tied,
                last_test_message="",
                created_at=_ts(by.at),
                created_by=by.actor,
                instance_id=by.instance_id,
                updated_at=_ts(by.at),
                updated_by=by.actor,
            )
        )
        key = result.inserted_primary_key
        assert key is not None  # noqa: S101 - an insert always has one
        return int(key[0])

    def update_mail_connection(
        self,
        connection_id: int,
        fields: ConnectionFields,
        password: str | None,
        unpin: bool,
        by: Attribution,
    ) -> None:
        values: dict[str, Any] = {
            "name": fields.name,
            "host": fields.host,
            "port": fields.port,
            "security": fields.security.value,
            "user_name": fields.user,
            "scope_id": fields.scope_id,
            "sweep_sent": int(fields.sweep_sent),
            "webmail": fields.webmail,
            "updated_at": _ts(by.at),
            "updated_by": by.actor,
        }
        if password is not None:
            values["password"] = password
        if unpin:
            values["pinned"] = None
            values["pending_cert"] = None
        self.c.execute(
            update(t.mail_connection).where(t.mail_connection.c.id == connection_id).values(values)
        )

    def get_mail_connection(self, connection_id: int) -> MailConnectionRecord | None:
        row = self.c.execute(
            select(t.mail_connection).where(t.mail_connection.c.id == connection_id)
        ).first()
        return None if row is None else _connection(row)

    def list_mail_connections(self, include_removed: bool = False) -> list[MailConnectionRecord]:
        query = select(t.mail_connection).order_by(t.mail_connection.c.name)
        if not include_removed:
            query = query.where(t.mail_connection.c.removed_at.is_(None))
        return [_connection(r) for r in self.c.execute(query)]

    def set_mail_tidy(
        self, connection_id: int, on: bool, tidy: TidyFields, by: Attribution
    ) -> None:
        self.c.execute(
            update(t.mail_connection)
            .where(t.mail_connection.c.id == connection_id)
            .values(tidy=int(on), updated_at=_ts(by.at), updated_by=by.actor, **_tidy_values(tidy))
        )

    def set_mail_keywords_ok(self, connection_id: int, ok: bool | None) -> None:
        self.c.execute(
            update(t.mail_connection)
            .where(t.mail_connection.c.id == connection_id)
            .values(keywords_ok=None if ok is None else int(ok))
        )

    def remove_mail_connection(self, connection_id: int, at: datetime) -> None:
        self.c.execute(
            update(t.mail_connection)
            .where(t.mail_connection.c.id == connection_id)
            .values(removed_at=_ts(at))
        )

    def set_mail_certificate(
        self, connection_id: int, pinned: str | None, pending: CertificateInfo | None
    ) -> None:
        self.c.execute(
            update(t.mail_connection)
            .where(t.mail_connection.c.id == connection_id)
            .values(pinned=pinned, pending_cert=cert_json(pending))
        )

    def set_mail_pending_certificate(
        self, connection_id: int, pending: CertificateInfo | None
    ) -> None:
        self.c.execute(
            update(t.mail_connection)
            .where(t.mail_connection.c.id == connection_id)
            .values(pending_cert=cert_json(pending))
        )

    def record_mail_test(
        self, connection_id: int, at: datetime, ok: bool, message: str, state: str
    ) -> None:
        self.c.execute(
            update(t.mail_connection)
            .where(t.mail_connection.c.id == connection_id)
            .values(
                last_test_at=_ts(at),
                last_test_ok=int(ok),
                last_test_message=message,
                state=state,
            )
        )

    def record_mail_sweep(
        self, connection_id: int, at: datetime, state: str, error: str | None
    ) -> None:
        values: dict[str, Any] = {"last_attempt_at": _ts(at), "state": state, "last_error": error}
        if error is None:
            values["last_success_at"] = _ts(at)
        self.c.execute(
            update(t.mail_connection).where(t.mail_connection.c.id == connection_id).values(values)
        )

    # ── mailboxes (MIN-002, MIN-005, MIN-006) ───────────────────────────────
    def mailboxes_of(self, connection_id: int) -> list[MailboxRecord]:
        query = (
            select(t.mail_mailbox)
            .where(t.mail_mailbox.c.connection_id == connection_id)
            .order_by(t.mail_mailbox.c.name)
        )
        return [_mailbox(r) for r in self.c.execute(query)]

    def mailbox_state(self, connection_id: int, name: str) -> MailboxRecord | None:
        row = self.c.execute(
            select(t.mail_mailbox).where(
                t.mail_mailbox.c.connection_id == connection_id, t.mail_mailbox.c.name == name
            )
        ).first()
        return None if row is None else _mailbox(row)

    def save_mailbox(self, box: MailboxRecord) -> None:
        values: dict[str, Any] = {
            "uidvalidity": box.uidvalidity,
            "last_uid": box.last_uid,
            "start_uid": box.start_uid,
            "from_at": _ts(box.from_at),
            "backfill_days": box.backfill_days,
            "backfill_since": None if box.backfill_since is None else _ts(box.backfill_since),
            "backfill_by": box.backfill_by,
            "backfill_at": None if box.backfill_at is None else _ts(box.backfill_at),
            "backfill_done": int(box.backfill_done),
            "backfill_tidy": int(box.backfill_tidy),
        }
        done = self.c.execute(
            update(t.mail_mailbox)
            .where(
                t.mail_mailbox.c.connection_id == box.connection_id,
                t.mail_mailbox.c.name == box.name,
            )
            .values(values)
        )
        if done.rowcount == 0:
            self.c.execute(
                insert(t.mail_mailbox).values(
                    connection_id=box.connection_id, name=box.name, **values
                )
            )

    def set_last_uid(self, connection_id: int, name: str, uid: int) -> None:
        self.c.execute(
            update(t.mail_mailbox)
            .where(t.mail_mailbox.c.connection_id == connection_id, t.mail_mailbox.c.name == name)
            .values(last_uid=uid)
        )

    # ── mails (MIN-003, MIN-004) ────────────────────────────────────────────
    def add_batch(self, source: str, adapter_version: str, by: Attribution) -> int:
        result = self.c.execute(
            insert(t.import_batch).values(
                source=source,
                adapter_version=adapter_version,
                started_at=_ts(by.at),
                actor=by.actor,
                instance_id=by.instance_id,
            )
        )
        key = result.inserted_primary_key
        assert key is not None  # noqa: S101 - an insert always has one
        return int(key[0])

    def mail_by_stable_id(self, connection_id: int, stable_id: str) -> int | None:
        value = self.c.execute(
            select(t.mail_message.c.item_id).where(
                t.mail_message.c.connection_id == connection_id,
                t.mail_message.c.stable_id == stable_id,
            )
        ).scalar()
        return None if value is None else int(value)

    def add_mail(self, mail: NewMail, title: str, source: str, by: Attribution) -> int:
        item_id = self.add_item(mail.scope_id, MAIL_KIND, title, source, by.actor, by)
        self.c.execute(
            insert(t.mail_message).values(
                item_id=item_id,
                connection_id=mail.connection_id,
                stable_id=mail.stable_id,
                sha256=mail.sha256,
                message_id=mail.message_id,
                adapter_version=mail.adapter_version,
                batch_id=mail.batch_id,
                internal_date=None if mail.internal_date is None else _ts(mail.internal_date),
                sender=mail.sender,
                recipients=mail.recipients,
                cc=mail.cc,
                subject=mail.subject,
                sent_at=None if mail.sent_at is None else _ts(mail.sent_at),
                size=mail.size,
                backfill=int(mail.backfill),
                imported_at=_ts(by.at),
                in_reply_to=mail.in_reply_to,
                refs=mail.references,
            )
        )
        return item_id

    def add_location(
        self, connection_id: int, mailbox: str, uidvalidity: int, uid: int, item_id: int
    ) -> None:
        try:
            with self.c.begin_nested():
                self.c.execute(
                    insert(t.mail_location).values(
                        connection_id=connection_id,
                        mailbox=mailbox,
                        uidvalidity=uidvalidity,
                        uid=uid,
                        item_id=item_id,
                    )
                )
        except IntegrityError:
            return

    def drop_locations(
        self, connection_id: int, mailbox: str, keep_uidvalidity: int, *, keep_lost: bool = False
    ) -> None:
        """Drop the old numbers of a renumbered mailbox; with ``keep_lost`` those of mail that
        has no new number stay."""
        k = t.mail_location.c
        here = (k.connection_id == connection_id, k.mailbox == mailbox)
        old = [*here, k.uidvalidity != keep_uidvalidity]
        if keep_lost:
            old.append(
                k.item_id.in_(select(k.item_id).where(*here, k.uidvalidity == keep_uidvalidity))
            )
        self.c.execute(delete(t.mail_location).where(*old))

    def locations_in(self, connection_id: int, mailbox: str) -> list[tuple[int, Location]]:
        """Every mail known to be in a mailbox, with where."""
        k = t.mail_location.c
        query = (
            select(k.item_id, k.mailbox, k.uidvalidity, k.uid)
            .where(k.connection_id == connection_id, k.mailbox == mailbox)
            .order_by(k.item_id)
        )
        return [
            (int(r[0]), Location(str(r[1]), int(r[2]), int(r[3]))) for r in self.c.execute(query)
        ]

    def remove_uid(self, connection_id: int, location: Location) -> None:
        k = t.mail_location.c
        self.c.execute(
            delete(t.mail_location).where(
                k.connection_id == connection_id,
                k.mailbox == location.mailbox,
                k.uidvalidity == location.uidvalidity,
                k.uid == location.uid,
            )
        )

    def remove_location(self, connection_id: int, mailbox: str, item_id: int) -> None:
        self.c.execute(
            delete(t.mail_location).where(
                t.mail_location.c.connection_id == connection_id,
                t.mail_location.c.mailbox == mailbox,
                t.mail_location.c.item_id == item_id,
            )
        )

    def locations(self, item_id: int) -> list[Location]:
        query = (
            select(t.mail_location.c.mailbox, t.mail_location.c.uidvalidity, t.mail_location.c.uid)
            .where(t.mail_location.c.item_id == item_id)
            .order_by(t.mail_location.c.mailbox)
        )
        return [Location(str(r[0]), int(r[1]), int(r[2])) for r in self.c.execute(query)]

    def _mail_query(
        self, scope_ids: list[int] | None, connection_id: int | None, category: str | None = None
    ) -> Any:
        query = (
            select(t.mail_message, t.item.c.scope_id)
            .join(t.item, t.item.c.id == t.mail_message.c.item_id)
            .where(t.item.c.deleted_at.is_(None))
        )
        if category is not None:
            query = query.join(t.mail_triage, t.mail_triage.c.item_id == t.mail_message.c.item_id)
            if category == "review":
                query = query.where(t.mail_triage.c.review.is_not(None))
            else:
                query = query.where(t.mail_triage.c.category == category)
        if scope_ids is not None:
            query = query.where(t.item.c.scope_id.in_(scope_ids))
        if connection_id is not None:
            query = query.where(t.mail_message.c.connection_id == connection_id)
        return query

    def mails(
        self,
        scope_ids: list[int] | None,
        connection_id: int | None,
        offset: int,
        limit: int,
        category: str | None = None,
    ) -> list[MailRecord]:
        query = (
            self._mail_query(scope_ids, connection_id, category)
            .order_by(
                func.coalesce(t.mail_message.c.internal_date, t.mail_message.c.sent_at).desc(),
                t.mail_message.c.item_id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )
        return [_mail(r) for r in self.c.execute(query)]

    def mails_unsure_of_area(
        self, reviews: tuple[str, ...], categories: tuple[str, ...], limit: int
    ) -> list[int]:
        """Mail ``scope.assign`` left unsure, triaged into one of ``categories``, not backfilled
        (MTR-034): newest first."""
        query = (
            select(t.mail_message.c.item_id)
            .join(t.item, t.item.c.id == t.mail_message.c.item_id)
            .join(t.mail_triage, t.mail_triage.c.item_id == t.mail_message.c.item_id)
            .where(
                t.item.c.deleted_at.is_(None),
                t.item.c.needs_review.in_(reviews),
                t.mail_triage.c.category.in_(categories),
                t.mail_message.c.backfill == 0,
            )
            .order_by(t.mail_message.c.item_id.desc())
            .limit(limit)
        )
        return [int(r[0]) for r in self.c.execute(query)]

    def count_mails(
        self, scope_ids: list[int] | None, connection_id: int | None, category: str | None = None
    ) -> int:
        sub = self._mail_query(scope_ids, connection_id, category).subquery()
        return int(self.c.execute(select(func.count()).select_from(sub)).scalar_one())

    def get_mail(self, item_id: int) -> MailRecord | None:
        row = self.c.execute(
            self._mail_query(None, None).where(t.mail_message.c.item_id == item_id)
        ).first()
        return None if row is None else _mail(row)

    def mail_counts(self) -> dict[int, int]:
        query = select(t.mail_message.c.connection_id, func.count()).group_by(
            t.mail_message.c.connection_id
        )
        return {int(r[0]): int(r[1]) for r in self.c.execute(query)}

    def batch(self, batch_id: int) -> tuple[str, datetime] | None:
        row = self.c.execute(
            select(t.import_batch.c.source, t.import_batch.c.started_at).where(
                t.import_batch.c.id == batch_id
            )
        ).first()
        return None if row is None else (str(row[0]), _req(row[1]))

    # ── triage (MTR) and mailbox actions (MBX) ──────────────────────────────
    def add_triage(self, triage: Triage, sort_at: datetime) -> None:
        self.c.execute(
            insert(t.mail_triage).values(
                item_id=triage.item_id,
                connection_id=triage.connection_id,
                state=triage.state,
                placed=int(triage.placed),
                categorise=int(triage.categorise),
                tidy=int(triage.tidy),
                seen=int(triage.seen),
                sort_at=_ts(sort_at),
            )
        )

    def save_triage(self, triage: Triage) -> None:
        self.c.execute(
            update(t.mail_triage)
            .where(t.mail_triage.c.item_id == triage.item_id)
            .values(
                state=triage.state,
                placed=int(triage.placed),
                categorise=int(triage.categorise),
                tidy=int(triage.tidy),
                seen=int(triage.seen),
                category=triage.category,
                confidence_pm=triage.confidence_pm,
                reason=triage.reason,
                review=triage.review,
                call_id=triage.call_id,
                model=triage.model,
                triaged_at=None if triage.triaged_at is None else _ts(triage.triaged_at),
                extract=triage.extract,
                file=triage.file,
                corrected=int(triage.corrected),
                completed=int(triage.completed),
                answered=triage.answered,
                no_todo=triage.no_todo,
                gist=triage.gist,
                record=int(triage.record),
            )
        )

    def triage(self, item_id: int) -> Triage | None:
        row = self.c.execute(
            select(t.mail_triage).where(t.mail_triage.c.item_id == item_id)
        ).first()
        return None if row is None else _triage(row)

    # ── the Mail shelf (MTR-021, MTR-023) ──────────────────────────────────
    def shelf(self, scope_ids: list[int] | None) -> list[tuple[MailRecord, Triage | None]]:
        """Every mail in the scopes with its triage, newest first."""
        query = (
            self._mail_query(scope_ids, None)
            .add_columns(*[c.label(f"triage_{c.name}") for c in t.mail_triage.c])
            .outerjoin(t.mail_triage, t.mail_triage.c.item_id == t.mail_message.c.item_id)
            .order_by(
                func.coalesce(t.mail_message.c.internal_date, t.mail_message.c.sent_at).desc(),
                t.mail_message.c.item_id.desc(),
            )
        )
        found: list[tuple[MailRecord, Triage | None]] = []
        for row in self.c.execute(query):
            m = row._mapping  # pyright: ignore[reportPrivateUsage]
            triage = None
            if m["triage_item_id"] is not None:
                triage = _triage_of({c.name: m[f"triage_{c.name}"] for c in t.mail_triage.c})
            found.append((_mail(row), triage))
        return found

    def put_away_ids(self) -> set[int]:
        return {int(r[0]) for r in self.c.execute(select(t.mail_put_away.c.item_id))}

    def left_in_inbox(self, connection_id: int) -> list[tuple[int, str]]:
        """Mail put away whose message still waits in ``INBOX``, with who did it (MTR-064)."""
        k = t.mail_triage.c
        query = (
            select(t.mail_put_away.c.item_id, t.mail_put_away.c.put_by)
            .join(t.mail_triage, k.item_id == t.mail_put_away.c.item_id)
            .join(t.mail_location, t.mail_location.c.item_id == t.mail_put_away.c.item_id)
            .where(
                k.connection_id == connection_id,
                k.tidy == 1,
                k.completed == 0,
                k.corrected == 0,
                func.upper(t.mail_location.c.mailbox) == "INBOX",
            )
            .distinct()
            .order_by(t.mail_put_away.c.item_id)
        )
        return [(int(r[0]), str(r[1])) for r in self.c.execute(query)]

    def left_out_of_inbox(self, connection_id: int) -> list[tuple[int, str]]:
        """Mail taken back whose message is still where putting it away left it, with the
        actor who put it there (MTR-064)."""
        k = t.mail_triage.c
        query = (
            select(k.item_id, func.min(t.action.c.actor))
            .join(t.mail_action, t.mail_action.c.item_id == k.item_id)
            .join(t.action, t.action.c.id == t.mail_action.c.action_id)
            .where(
                k.connection_id == connection_id,
                k.completed == 1,
                k.corrected == 0,
                t.action.c.tool.in_(("mail.move", "mail.mark_read")),
                t.action.c.state == "applied",
                t.action.c.actor.like("user:%"),
                k.item_id.not_in(select(t.mail_put_away.c.item_id)),
            )
            .group_by(k.item_id)
        )
        return [(int(r[0]), str(r[1])) for r in self.c.execute(query)]

    def put_mail_away(self, item_id: int, at: datetime, by: str) -> None:
        self.c.execute(
            insert(t.mail_put_away)
            .values(item_id=item_id, put_at=_ts(at), put_by=by)
            .prefix_with("OR IGNORE")
        )

    def take_mail_back(self, item_id: int) -> bool:
        """Undo putting away; whether it was put away."""
        done = self.c.execute(delete(t.mail_put_away).where(t.mail_put_away.c.item_id == item_id))
        return bool(done.rowcount)

    def triage_due(self, connection_id: int, limit: int | None) -> list[Triage]:
        """Mail not triaged yet, oldest first (MTR-005)."""
        query = (
            select(t.mail_triage)
            .where(
                t.mail_triage.c.connection_id == connection_id,
                t.mail_triage.c.state.in_(("pending", "waiting")),
            )
            .order_by(t.mail_triage.c.sort_at, t.mail_triage.c.item_id)
        )
        if limit is not None:
            query = query.limit(limit)
        return [_triage(r) for r in self.c.execute(query)]

    def followups_due(self, connection_id: int, limit: int) -> list[Triage]:
        """Triaged mail whose todos or files are still to do, oldest first (MTR-010, MTR-011)."""
        open_ = ("due", "waiting")
        k = t.mail_triage.c
        query = (
            select(t.mail_triage)
            .where(
                k.connection_id == connection_id,
                k.state == "done",
                k.corrected == 0,
                or_(k.extract.in_(open_), k.file.in_(open_)),
            )
            .order_by(k.sort_at, k.item_id)
            .limit(limit)
        )
        return [_triage(r) for r in self.c.execute(query)]

    def link_mail_action(self, action_id: int, item_id: int) -> None:
        self.c.execute(insert(t.mail_action).values(action_id=action_id, item_id=item_id))

    def mails_of_actions(self, action_ids: list[int]) -> dict[int, int]:
        """The mail each of ``action_ids`` was requested for, where it has one."""
        if not action_ids:
            return {}
        query = select(t.mail_action.c.action_id, t.mail_action.c.item_id).where(
            t.mail_action.c.action_id.in_(action_ids)
        )
        return {int(r[0]): int(r[1]) for r in self.c.execute(query)}

    def mail_action_ids(self, item_id: int) -> list[int]:
        query = (
            select(t.mail_action.c.action_id)
            .where(t.mail_action.c.item_id == item_id)
            .order_by(t.mail_action.c.action_id)
        )
        return [int(r[0]) for r in self.c.execute(query)]

    def add_waiting(
        self,
        item_id: int,
        connection_id: int,
        scope_id: int,
        tool: str,
        inputs: dict[str, Any],
        reason: str,
        mailbox: str,
        create_action_id: int,
    ) -> None:
        self.c.execute(
            insert(t.mail_waiting).values(
                item_id=item_id,
                connection_id=connection_id,
                scope_id=scope_id,
                tool=tool,
                inputs=json.dumps(inputs, sort_keys=True),
                reason=reason,
                mailbox=mailbox,
                create_action_id=create_action_id,
            )
        )

    def waiting_actions(
        self, connection_id: int | None = None, item_id: int | None = None
    ) -> list[WaitingAction]:
        query = select(t.mail_waiting).order_by(t.mail_waiting.c.id)
        if connection_id is not None:
            query = query.where(t.mail_waiting.c.connection_id == connection_id)
        if item_id is not None:
            query = query.where(t.mail_waiting.c.item_id == item_id)
        return [_waiting(r) for r in self.c.execute(query)]

    def delete_waiting(self, waiting_id: int) -> None:
        self.c.execute(delete(t.mail_waiting).where(t.mail_waiting.c.id == waiting_id))

    def delete_waiting_for_item(self, item_id: int) -> None:
        self.c.execute(delete(t.mail_waiting).where(t.mail_waiting.c.item_id == item_id))

    def delete_waiting_for_mailbox(self, connection_id: int, mailbox: str) -> None:
        self.c.execute(
            delete(t.mail_waiting).where(
                t.mail_waiting.c.connection_id == connection_id,
                t.mail_waiting.c.mailbox == mailbox,
            )
        )

    # ── waiting for an answer (MTR-036 to MTR-039) ─────────────────────────
    def add_reply_wait(self, item_id: int, connection_id: int, sent_at: datetime) -> None:
        self.c.execute(
            insert(t.mail_wait)
            .values(
                item_id=item_id, connection_id=connection_id, state="check", sent_at=_ts(sent_at)
            )
            .prefix_with("OR IGNORE")
        )

    def reply_wait(self, item_id: int) -> Wait | None:
        row = self.c.execute(select(t.mail_wait).where(t.mail_wait.c.item_id == item_id)).first()
        return None if row is None else _wait(row)

    def reply_waits(
        self, connection_id: int | None, states: tuple[str, ...], limit: int | None = None
    ) -> list[Wait]:
        query = (
            select(t.mail_wait)
            .where(t.mail_wait.c.state.in_(states))
            .order_by(t.mail_wait.c.sent_at, t.mail_wait.c.item_id)
        )
        if connection_id is not None:
            query = query.where(t.mail_wait.c.connection_id == connection_id)
        if limit is not None:
            query = query.limit(limit)
        return [_wait(r) for r in self.c.execute(query)]

    def save_reply_wait(self, w: Wait) -> None:
        self.c.execute(
            update(t.mail_wait)
            .where(t.mail_wait.c.item_id == w.item_id)
            .values(
                state=w.state,
                ask=w.ask,
                reason=w.reason,
                call_id=w.call_id,
                answer_item_id=w.answer_item_id,
                todo_action_id=w.todo_action_id,
                ended_by=w.ended_by,
                ended_at=None if w.ended_at is None else _ts(w.ended_at),
            )
        )

    def connection_message_ids(self, connection_id: int) -> set[str]:
        query = select(t.mail_message.c.message_id).where(
            t.mail_message.c.connection_id == connection_id,
            t.mail_message.c.message_id.is_not(None),
        )
        return {str(r[0]) for r in self.c.execute(query)}

    def inbox_mails_since(self, connection_id: int, since: datetime) -> list[MailRecord]:
        """Mail of the connection imported from INBOX, dated at or after ``since`` (MTR-037)."""
        when = func.coalesce(t.mail_message.c.sent_at, t.mail_message.c.internal_date)
        query = (
            self._mail_query(None, connection_id)
            .join(t.mail_triage, t.mail_triage.c.item_id == t.mail_message.c.item_id)
            .where(t.mail_triage.c.categorise == 1, when >= _ts(since))
            .order_by(when, t.mail_message.c.item_id)
        )
        return [_mail(r) for r in self.c.execute(query)]
