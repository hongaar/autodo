"""The working database: users, audit log, settings and the instance (spec USR-006, design D4)."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from autodo.ports.jobs import JobSession


@dataclass(frozen=True, slots=True)
class Attribution:
    """Who wrote something, on which instance, and when (USR-006)."""

    actor: str
    instance_id: str
    at: datetime


@dataclass(frozen=True, slots=True)
class UserRecord:
    name: str
    created_at: datetime
    created_by: str
    instance_id: str
    theme: str | None = None
    """``light``, ``dark`` or ``None`` to match the device (UIX-006)."""
    last_seen_version: str | None = None
    """The release whose What's new the user last saw; ``None`` before the first."""
    area_id: int | None = None
    """The area in view in the app, ``None`` for All areas (API-006)."""


@dataclass(frozen=True, slots=True)
class AuditEvent:
    id: int
    at: datetime
    actor: str
    instance_id: str
    instance_name: str
    kind: str
    code: str
    """What happened, e.g. ``todo.added``; the frontend writes the sentence (USR-015)."""
    facts: dict[str, str]
    """Who, what and which, as the sentence names them; never a secret."""
    subject: str | None


Facts = Mapping[str, str | int | None]
"""An audit entry's facts; ``None`` values are left out."""

CHANGE_CODES = frozenset(
    {
        "action.again",
        "action.applied",
        "action.approved",
        "action.approved_edited",
        "action.dismissed",
        "action.proposed",
        "action.rejected",
        "action.undone",
        "ai.added",
        "ai.changed",
        "ai.embedding",
        "ai.price",
        "ai.price_reset",
        "ai.recorder_ended",
        "ai.recorder_off",
        "ai.recorder_on",
        "ai.removed",
        "area.created",
        "area.default",
        "area.modules",
        "area.paper",
        "area.removed",
        "area.renamed",
        "autonomy.area",
        "autonomy.kind",
        "autonomy.kind_follows",
        "autonomy.lowered",
        "autonomy.offer_accepted",
        "autonomy.offer_declined",
        "autonomy.raised",
        "autonomy.stepped_down",
        "autonomy.stepped_down_area",
        "autonomy.trust",
        "bank.app_saved",
        "bank.areas",
        "bank.connected",
        "bank.fetch_failed",
        "bank.key_changed",
        "bank.key_made",
        "bank.removed",
        "bank.renewed",
        "calendar.all_areas",
        "calendar.areas",
        "calendar.fetched",
        "calendar.fetched_public",
        "calendar.funnel_down",
        "calendar.funnel_up",
        "calendar.key_removed",
        "calendar.key_set",
        "calendar.new_url",
        "calendar.off",
        "calendar.on",
        "calendar.paused",
        "calendar.plain_off",
        "calendar.plain_on",
        "calendar.public_off",
        "calendar.public_on",
        "calendar.resumed",
        "card.later",
        "card.undone",
        "charter.saved",
        "cloud.backup_folder",
        "cloud.backup_to",
        "cloud.connected",
        "cloud.disconnected",
        "cloud.no_backup",
        "cloud.papers_folder",
        "cloud.skipped",
        "computer.joined",
        "computer.renamed",
        "computer.restored",
        "computer.set_up",
        "document.fields",
        "document.moved",
        "fact.added",
        "fact.added_about",
        "fact.added_sensitive",
        "fact.added_sensitive_area",
        "fact.changed",
        "fact.changed_sensitive",
        "fact.deleted",
        "fact.read_sensitive",
        "fact.restored",
        "first_run.trust",
        "fork.resolved",
        "fx.currency",
        "fx.off",
        "fx.on",
        "hostnames.cleared",
        "hostnames.set",
        "inbox.added",
        "inbox.added_double",
        "inbox.area",
        "interest.counted",
        "item.moved",
        "lan.off",
        "lan.on",
        "language.set",
        "lease.handed_over",
        "lease.released",
        "lease.requested",
        "lease.taken_over",
        "link.confirmed",
        "link.rejected",
        "link.unconfirmed",
        "login",
        "login.passkey",
        "logout",
        "mail.back_in_inbox",
        "mail.backfill",
        "mail.backfill_tidy",
        "mail.category",
        "mail.interval",
        "mail.left_inbox",
        "mail.put_away",
        "mail.taken_back",
        "mail.wait_answered",
        "mail.wait_not_needed",
        "mail.wait_taken_back",
        "mailbox.added",
        "mailbox.certificate",
        "mailbox.changed",
        "mailbox.removed",
        "mailbox.tidy_off",
        "mailbox.tidy_on",
        "match.dismissed",
        "paper_copy.disconnected",
        "paper_copy.service",
        "paper_copy.stopped_kept",
        "paper_copy.stopped_removed",
        "paper_copy.this_computer",
        "passkey.added",
        "passkey.removed",
        "phone.added",
        "phone.removed",
        "picture.removed",
        "picture.set",
        "proposal.accepted",
        "question.answered",
        "question.dismissed",
        "question.reopened",
        "recovery_key.replaced",
        "release_check.channel",
        "release_check.off",
        "release_check.on",
        "rule.added",
        "rule.changed",
        "rule.deleted",
        "rule.restored",
        "set_aside.deleted",
        "setting.changed",
        "setting.set",
        "statement.imported",
        "subject.not_same",
        "subject.not_same_undone",
        "todo.added",
        "todo.changed",
        "todo.dismissed",
        "todo.done",
        "todo.later",
        "todo.later_undone",
        "todo.next",
        "todo.next_undone",
        "todo.open",
        "todo.steps",
        "tuning.default",
        "tuning.example_back",
        "tuning.example_forgotten",
        "tuning.set",
        "update.not_wanted",
        "update.wanted",
        "user.added",
        "user.password",
        "user.recovered",
        "user.removed",
        "vat.entered",
        "vat.period",
    }
)
"""Every code an audit entry may have (USR-015); both languages of the frontend hold its words
(``change.<code>`` in the office texts), and a test keeps it that way."""


@dataclass(frozen=True, slots=True)
class PhoneRecord:
    """A phone that may ask for news (USR-014); only the hash of its key is kept."""

    id: str
    user: str
    name: str
    key_hash: str
    created_at: datetime


class NewerDatabase(Exception):
    """The database is at a migration revision this version doesn't know (REL-007.b)."""


class DuplicateUser(Exception):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"user {name!r} already exists")


class Session(JobSession, Protocol):
    """One unit of work on the database."""

    # instance (USR-008)
    def add_instance(self, instance_id: str, name: str, by: Attribution) -> None: ...
    def instance_name(self, instance_id: str) -> str | None: ...
    def rename_instance(self, instance_id: str, name: str, by: Attribution) -> None: ...

    # users (USR-001 to USR-003)
    def add_user(self, name: str, by: Attribution, version: str | None = None) -> UserRecord: ...
    def get_user(self, name: str) -> UserRecord | None: ...
    def list_users(self) -> list[UserRecord]: ...
    def remove_user(self, name: str) -> None: ...
    def set_theme(self, name: str, theme: str | None, by: Attribution) -> None: ...
    def set_user_area(self, name: str, area_id: int | None) -> None: ...
    def set_last_seen_version(self, name: str, version: str) -> None: ...

    # a user's phones (USR-014)
    def phones_of(self, user: str) -> list[PhoneRecord]: ...
    def phone_by_key(self, key_hash: str) -> PhoneRecord | None: ...
    def add_phone(self, phone: PhoneRecord, by: Attribution) -> None: ...
    def remove_phone(self, phone_id: str) -> None: ...

    # audit log (USR-006)
    def add_event(
        self,
        by: Attribution,
        kind: str,
        code: str,
        facts: Facts | None = None,
        subject: str | None = None,
    ) -> None: ...
    def list_events(
        self,
        offset: int,
        limit: int,
        kind: str | None = None,
        subject: str | None = None,
        codes: Collection[str] | None = None,
        people_only: Collection[str] = (),
        before: datetime | None = None,
    ) -> list[AuditEvent]:
        """Newest first; an event with a code of ``people_only`` counts only by a person."""
        ...

    def count_events(self) -> int: ...

    # shared settings
    def get_setting(self, key: str) -> str | None: ...
    def set_setting(self, key: str, value: str, by: Attribution) -> None: ...
    def delete_setting(self, key: str) -> None: ...

    # a user's own settings (SET-005)
    def get_user_setting(self, user: str, key: str) -> str | None: ...
    def set_user_setting(self, user: str, key: str, value: str, by: Attribution) -> None: ...
    def delete_user_setting(self, user: str, key: str) -> None: ...


class Store(Protocol):
    def session(self) -> AbstractContextManager[Session]: ...
