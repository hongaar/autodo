"""The recorder: the last model calls with their text, in memory only (LLM-023 to LLM-025).

Off until a user turns it on, and off again a day later. Nothing here is written anywhere: a
restart empties it, and stopping deletes every call. It is not a port, because it has no outside.
"""

from __future__ import annotations

import threading
from collections import deque
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from autodo.core.llm.redaction import Hidden, KnownValue

LASTS = timedelta(hours=24)
MAX_CALLS = 50
MAX_BYTES = 10_000_000


@dataclass(frozen=True, slots=True, repr=False)
class RecordedCall:
    """One call as it went (LLM-024). It has no ``repr``, so its text cannot end up in a log."""

    id: str
    at: datetime
    workload: str
    service: str
    model: str
    local: bool
    outcome: str
    error: str
    """Why the answer was not usable (LLM-015), or ``""``."""
    confidence_pm: int | None
    latency_ms: int
    tokens_in: int
    tokens_out: int
    cost_micro: int
    instructions: str
    input_json: str
    answer: str
    thinking: str
    hidden: tuple[Hidden, ...] = ()
    known: tuple[KnownValue, ...] = ()
    """The values the call would hide for an online model, to try the hiding on it (RED-012)."""
    owner: str | None = None
    """The user whose chat it was made for; nobody else may know of it (CFG-047)."""
    left_out: bool = False
    """The text alone was over the limit, so only the measurements are here."""

    @property
    def size(self) -> int:
        texts = [self.instructions, self.input_json, self.answer, self.thinking]
        texts += [h.value for h in self.hidden]
        texts += [k.text for k in self.known]
        return sum(len(t.encode("utf-8", "replace")) for t in texts)

    def without_text(self) -> RecordedCall:
        return replace(
            self,
            instructions="",
            input_json="",
            answer="",
            thinking="",
            hidden=(),
            known=(),
            left_out=True,
        )


@dataclass(frozen=True, slots=True)
class Recording:
    """Who turned the recorder on, and when it stops."""

    by: str
    until: datetime


class Recorder:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._recording: Recording | None = None
        self._calls: deque[tuple[RecordedCall, int]] = deque()
        self._bytes = 0

    def _clear(self) -> None:
        self._recording = None
        self._calls.clear()
        self._bytes = 0

    def recording(self) -> Recording | None:
        with self._lock:
            return self._recording

    def start(self, by: str, now: datetime) -> bool:
        """Turn it on for a day; ``False`` when it was on already, which changes nothing."""
        with self._lock:
            if self._recording is not None:
                return False
            self._recording = Recording(by, now + LASTS)
            return True

    def stop(self) -> bool:
        """Turn it off and delete every call; ``False`` when it was off already."""
        with self._lock:
            was_on = self._recording is not None
            self._clear()
            return was_on

    def expire(self, now: datetime) -> bool:
        """Stop when the day is over; ``True`` when this call stopped it (LLM-023.b)."""
        with self._lock:
            if self._recording is None or now < self._recording.until:
                return False
            self._clear()
            return True

    def add(self, call: RecordedCall) -> None:
        size = call.size
        if size > MAX_BYTES:
            call, size = call.without_text(), 0
        with self._lock:
            if self._recording is None or call.at >= self._recording.until:
                return
            self._calls.append((call, size))
            self._bytes += size
            while len(self._calls) > MAX_CALLS or self._bytes > MAX_BYTES:
                _, dropped = self._calls.popleft()
                self._bytes -= dropped

    def calls(self, user: str) -> list[RecordedCall]:
        """What ``user`` may see, newest first: every call but the chats of others (CFG-047.d)."""
        with self._lock:
            found = [call for call, _ in self._calls]
        return [c for c in reversed(found) if c.owner in (None, user)]
