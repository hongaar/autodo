"""The one-time setup token of an unclaimed instance (spec CTR-008, design 7).

``/state/setup.json`` holds a per-instance HMAC key, the HMAC of the current token, and the
times of wrong attempts, so the lockout survives a restart. The token itself is never stored.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
from collections.abc import Callable
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import cast

from autodo.core.auth import FAILURE_WINDOW, LOCKOUT, locked_until

FILE_NAME = "setup.json"
TOKEN_BYTES = 20  # 160 bits
_CROCKFORD = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", "ABCDEFGHJKMNPQRSTVWXYZ0123456789")


class Verdict(Enum):
    ACCEPTED = "accepted"
    WRONG = "wrong"
    LOCKED = "locked"
    NONE_PENDING = "none pending"


def new_token() -> str:
    """160 random bits as 8 groups of 4 Crockford base32 characters."""
    raw = base64.b32encode(secrets.token_bytes(TOKEN_BYTES)).decode().translate(_CROCKFORD)
    return "-".join(raw[i : i + 4] for i in range(0, len(raw), 4))


def normalise(token: str) -> str:
    """Accept the token with or without dashes, spaces or lower case, and Crockford look-alikes."""
    cleaned = "".join(c for c in token.upper() if c.isalnum())
    return cleaned.replace("O", "0").replace("I", "1").replace("L", "1")


class SetupToken:
    def __init__(self, state_dir: Path, clock: Callable[[], datetime]) -> None:
        self.path = state_dir / FILE_NAME
        self.clock = clock

    def _load(self) -> dict[str, object] | None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return cast(dict[str, object], data) if isinstance(data, dict) else None

    def _save(self, data: dict[str, object]) -> None:
        tmp = self.path.with_name(f".{FILE_NAME}.{secrets.token_hex(4)}.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, json.dumps(data).encode())
        finally:
            os.close(fd)
        tmp.replace(self.path)

    @staticmethod
    def _digest(key: str, token: str) -> str:
        return hmac.new(bytes.fromhex(key), normalise(token).encode(), hashlib.sha256).hexdigest()

    def issue(self) -> str:
        """A fresh token; any earlier one stops working. Wrong attempts are kept (CTR-008.e)."""
        old = self._load() or {}
        key = secrets.token_hex(32)
        token = new_token()
        self._save(
            {"key": key, "digest": self._digest(key, token), "failures": old.get("failures", [])}
        )
        return token

    def pending(self) -> bool:
        return self.path.exists()

    def clear(self) -> None:
        self.path.unlink(missing_ok=True)

    def _failures(self, data: dict[str, object]) -> list[datetime]:
        now = self.clock()
        raw = data.get("failures", [])
        times = (
            [datetime.fromisoformat(str(t)) for t in cast(list[object], raw)]
            if isinstance(raw, list)
            else []
        )
        return [t for t in times if now - t < FAILURE_WINDOW + LOCKOUT]

    def verify(self, token: str) -> Verdict:
        """Check a submitted token, counting wrong ones (CTR-008.d)."""
        data = self._load()
        if data is None:
            return Verdict.NONE_PENDING
        now = self.clock()
        failures = self._failures(data)
        if locked_until(failures, now) is not None:
            return Verdict.LOCKED
        key, digest = str(data.get("key", "")), str(data.get("digest", ""))
        try:
            expected = self._digest(key, token)
        except ValueError:
            expected = ""
        if expected and hmac.compare_digest(expected, digest):
            return Verdict.ACCEPTED
        failures.append(now)
        data["failures"] = [t.isoformat() for t in failures]
        self._save(data)
        return Verdict.WRONG
