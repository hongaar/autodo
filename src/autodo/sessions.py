"""Web sessions, held in memory only (spec USR-005, design D3).

A restart clears them, like the vault's unlocked state. Only the SHA-256 of a token is kept.
"""

from __future__ import annotations

import hashlib
import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from autodo.core.auth import session_is_valid


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@dataclass
class WebSession:
    user: str
    created_at: datetime
    last_seen_at: datetime


class Sessions:
    def __init__(self, clock: Callable[[], datetime]) -> None:
        self.clock = clock
        self._lock = threading.Lock()
        self._sessions: dict[str, WebSession] = {}

    def start(self, user: str) -> str:
        token = secrets.token_urlsafe(32)
        now = self.clock()
        with self._lock:
            self._sessions[token_hash(token)] = WebSession(user, now, now)
        return token

    def get(self, token: str) -> WebSession | None:
        """The live session for ``token``, touched; an expired one is ended (USR-005.c)."""
        key = token_hash(token)
        now = self.clock()
        with self._lock:
            session = self._sessions.get(key)
            if session is None:
                return None
            if not session_is_valid(session.created_at, session.last_seen_at, now):
                del self._sessions[key]
                return None
            session.last_seen_at = now
            return session

    def end(self, token: str) -> None:
        with self._lock:
            self._sessions.pop(token_hash(token), None)

    def end_all(self) -> None:
        """End every session, after this computer's data was replaced (SHR-011.a)."""
        with self._lock:
            self._sessions.clear()

    def end_user(self, user: str, keep: str | None = None) -> int:
        """End every session of ``user`` except the one for token ``keep`` (USR-002.a)."""
        kept = None if keep is None else token_hash(keep)
        with self._lock:
            doomed = [k for k, s in self._sessions.items() if s.user == user and k != kept]
            for key in doomed:
                del self._sessions[key]
        return len(doomed)
