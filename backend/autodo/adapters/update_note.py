"""The update note, ``update.json`` in ``/state`` outside the vault (CTR-011): the server and
``autodo update-wanted`` both write it, so each change holds a lock."""

from __future__ import annotations

import fcntl
import json
import os
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from typing import cast

from autodo.adapters.state import StatePaths, write_atomic
from autodo.core.updates import Note


class UpdateNote:
    def __init__(self, paths: StatePaths) -> None:
        self.path = paths.update_file
        self.lock = paths.locks / "update-note.lock"

    def load(self) -> Note:
        """The note; an absent or unreadable one means nothing is wanted."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return Note()
            body = cast(dict[str, object], data)
            asked = body.get("asked_at")
            return Note(
                wanted=_text(body.get("wanted")),
                asked_at=datetime.fromisoformat(asked) if isinstance(asked, str) else None,
                went_back=_text(body.get("went_back")),
            )
        except (OSError, ValueError):
            return Note()

    def _change(self, change: Callable[[Note], Note]) -> Note:
        self.lock.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(self.lock, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            note = change(self.load())
            body = {
                "wanted": note.wanted,
                "asked_at": None if note.asked_at is None else note.asked_at.isoformat(),
                "went_back": note.went_back,
            }
            write_atomic(self.path, (json.dumps(body) + "\n").encode())
            return note
        finally:
            os.close(fd)

    def want(self, version: str) -> None:
        self._change(lambda n: replace(n, wanted=version, went_back=None))

    def drop(self) -> None:
        if self.load().wanted is not None:
            self._change(lambda n: replace(n, wanted=None))

    def asked(self, at: datetime) -> Note:
        return self._change(lambda n: replace(n, asked_at=at))

    def went_back(self, version: str) -> None:
        self._change(lambda n: replace(n, wanted=None, went_back=version))


def _text(value: object) -> str | None:
    return value if isinstance(value, str) and value else None
