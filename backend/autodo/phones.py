"""Your phones and their question for news (USR-014).

A phone gets a key of its own, which is accepted for one question only: is there news. The answer
is a number and one opaque mark per waiting thing, so nothing about the household can be read from
it or from a notification. Only the key's hash is kept. When a phone last asked stays in memory: a
write for every question would change the shared data every few minutes.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from autodo.ports.store import PhoneRecord
from autodo.today import Health

if TYPE_CHECKING:
    from autodo.instance import Instance

NAME_MAX = 64
KEY_BYTES = 32
MARK_LENGTH = 16


class UnknownPhone(Exception):
    """No phone has this key or id, or it was removed."""


@dataclass(frozen=True, slots=True)
class Phone:
    id: str
    name: str
    added: datetime
    last_asked: datetime | None
    """``None`` when it hasn't asked since autodo last started."""


def key_hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def mark(kept: str, card: str) -> str:
    """The same for the same card and phone, and meaningless to anyone without the key's hash."""
    return hmac.new(kept.encode(), card.encode(), hashlib.sha256).hexdigest()[:MARK_LENGTH]


class PhoneService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self._lock = threading.Lock()
        self._asked: dict[str, datetime] = {}

    def of(self, user: str) -> list[Phone]:
        with self.instance.store.session() as session:
            return [self._view(p) for p in session.phones_of(user)]

    def _view(self, found: PhoneRecord) -> Phone:
        with self._lock:
            asked = self._asked.get(found.id)
        return Phone(found.id, found.name, found.created_at, asked)

    def add(self, user: str, name: str) -> tuple[Phone, str]:
        """The new phone and its key, which is shown this once (USR-014.a)."""
        key = secrets.token_urlsafe(KEY_BYTES)
        by = self.instance.attribution(f"user:{user}")
        kept = " ".join(name.split())[:NAME_MAX] or "Android"
        found = PhoneRecord(f"phone-{secrets.token_hex(8)}", user, kept, key_hash(key), by.at)
        with self.instance.store.session() as session:
            session.add_phone(found, by)
            session.add_event(by, "phone-added", "phone.added", {"label": kept}, user)
        return self._view(found), key

    def remove(self, user: str, phone: str) -> None:
        by = self.instance.attribution(f"user:{user}")
        with self.instance.store.session() as session:
            found = next((p for p in session.phones_of(user) if p.id == phone), None)
            if found is None:
                raise UnknownPhone
            session.remove_phone(found.id)
            session.add_event(by, "phone-removed", "phone.removed", {"label": found.name}, user)
        with self._lock:
            self._asked.pop(found.id, None)

    def news(self, key: str, health: Health) -> list[str]:
        """One mark for each thing that waits on Today, in all areas (USR-014.b)."""
        with self.instance.store.session() as session:
            found = session.phone_by_key(key_hash(key))
        if found is None:
            raise UnknownPhone
        with self._lock:
            self._asked[found.id] = self.instance.clock()
        cards = self.instance.today.cards(report=health(False))
        return [mark(found.key_hash, card.id) for card in cards]
