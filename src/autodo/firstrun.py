"""First run: the questions after setting up a fresh instance, and the first report (CFG-022 to
CFG-030).

First run is for the user who set up a fresh instance. Its progress (which questions were
answered or skipped, whether the report was reached) is one row in the settings table. The
answers themselves live where the rest of autodo reads them: the instance language, the mail and
model connections, cloud storage, the release check, and the settings ``you.name.<user>``,
``trust.level`` and ``papers.copy_to``. Leaving halfway therefore loses nothing.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from autodo.core.assistant.tools import Trust
from autodo.core.mail.triage import ACTION, DOCUMENT, FYI, NOISE
from autodo.mail import SWEEP_JOB
from autodo.paper_copy import NOWHERE, THIS_COMPUTER
from autodo.release_check import JOB as RELEASE_JOB

if TYPE_CHECKING:
    from autodo.instance import Instance

PROGRESS = "firstrun.progress"
REPORT = "firstrun.report"
NAME = "you.name"
QUESTIONS = ("you", "mail", "ai", "backup", "papers", "trust", "updates")
PAPERS_HOST_PATH = "AUTODO_PAPERS_HOST_PATH"
"""The host path of the folder the launcher mounted at ``/papers`` (LCH-022), if any."""
ANSWERED, SKIPPED = "answered", "skipped"


class FirstRunRefused(Exception):
    """An answer that cannot be taken; the message is a stable code."""


@dataclass
class Progress:
    user: str
    answers: dict[str, str] = field(default_factory=dict[str, str])
    """Question → ``answered`` or ``skipped``."""
    reported: bool = False

    def to_json(self) -> str:
        return json.dumps({"user": self.user, "answers": self.answers, "reported": self.reported})

    @classmethod
    def from_json(cls, text: str) -> Progress:
        data = json.loads(text)
        return cls(str(data["user"]), dict(data.get("answers", {})), bool(data.get("reported")))


@dataclass(frozen=True)
class Counts:
    """The first report: what the first mail check read, filed and put away (CFG-029)."""

    started: bool
    finished: bool
    read: int = 0
    filed: int = 0
    put_away: int = 0
    need_you: int = 0


def papers_folder() -> str | None:
    """The host path of the folder mounted at ``/papers``, or ``None``."""
    return os.environ.get(PAPERS_HOST_PATH) or None


class FirstRun:
    """First run over one instance; stateless apart from the settings it reads and writes."""

    def __init__(self, instance: Instance, start_job: Callable[[Callable[[], object]], None]):
        self.instance = instance
        self.start_job = start_job

    # ── stored values ────────────────────────────────────────────────────
    def _get(self, key: str) -> str | None:
        with self.instance.store.session() as session:
            return session.get_setting(key)

    def _set(self, by: str, key: str, value: str, summary: str | None = None) -> None:
        actor = f"user:{by}"
        with self.instance.store.session() as session:
            at = self.instance.attribution(actor)
            session.set_setting(key, value, at)
            if summary is not None:
                session.add_event(at, "setting", summary)

    def progress(self) -> Progress | None:
        raw = self._get(PROGRESS)
        return None if raw is None else Progress.from_json(raw)

    def _save(self, progress: Progress) -> None:
        self._set(progress.user, PROGRESS, progress.to_json())

    def begin(self, user: str) -> None:
        """Called once a fresh instance is set up, which made its one area (CFG-020, SCP-011):
        First run is for ``user`` (CFG-022)."""
        self._save(Progress(user))

    def for_user(self, user: str) -> bool:
        """Whether ``user`` should be in First run now (CFG-022)."""
        found = self.progress()
        return found is not None and found.user == user and not found.reported

    def done(self) -> bool:
        found = self.progress()
        return found is None or found.reported

    def _mark(self, user: str, question: str, how: str) -> None:
        found = self.progress()
        if found is None or found.user != user:
            raise FirstRunRefused("not_for_you")
        found.answers[question] = how
        self._save(found)

    def skip(self, user: str, question: str) -> None:
        if question not in ("mail", "ai", "backup", "papers"):
            raise FirstRunRefused("cannot_skip")
        if question == "backup":
            self.instance.cloud.cancel()
            self.instance.cloud.skip(user)
        self._mark(user, question, SKIPPED)

    # ── the questions and where they stand ──────────────────────────────
    def model_reachable(self) -> bool:
        """A model is chosen, its service is usable here and has not failed its last check."""
        chosen = self.instance.llm.chosen()
        return chosen is not None and chosen.service.last_test_ok is not False

    def questions(self) -> list[str]:
        found = self.progress()
        asked = found.answers if found is not None else {}
        return [q for q in QUESTIONS if q != "ai" or "ai" in asked or not self.model_reachable()]

    def next(self) -> str:
        found = self.progress()
        if found is None or found.reported:
            return "report"
        if not found.answers:
            return "hello"
        for question in self.questions():
            if question not in found.answers:
                return question
        return "report"

    def answered(self) -> list[str]:
        found = self.progress()
        return [] if found is None else [q for q, h in found.answers.items() if h == ANSWERED]

    def skipped(self) -> list[str]:
        found = self.progress()
        return [] if found is None else [q for q, h in found.answers.items() if h == SKIPPED]

    def name(self, user: str) -> str | None:
        """The name ``user`` gave, ``None`` before they gave one."""
        with self.instance.store.session() as session:
            return session.get_user_setting(user, NAME)

    def trust(self) -> str:
        return self.instance.assistant.trust().value

    def copy_to(self) -> str:
        """The first-run answer: ``drive`` for papers kept on a service."""
        found = self.instance.paper_copy.place()
        return found if found in (NOWHERE, THIS_COMPUTER) else "drive"

    # ── answers ──────────────────────────────────────────────────────────
    def answer_you(self, user: str, name: str, language: str) -> None:
        """``you.name`` for this user and ``you.language`` for the instance (CFG-023)."""
        cleaned = name.strip()
        if not cleaned:
            raise FirstRunRefused("missing")
        if cleaned != self.name(user):
            self.instance.setting_store.set(user, NAME, cleaned)
        self.instance.set_language(user, language)
        self._mark(user, "you", ANSWERED)

    def mail_connected(self, user: str) -> None:
        self._mark(user, "mail", ANSWERED)

    def model_connected(self, user: str) -> None:
        self._mark(user, "ai", ANSWERED)

    def backup_connected(self, user: str) -> None:
        self._mark(user, "backup", ANSWERED)

    def answer_papers(self, user: str, place: str, confirmed: bool) -> None:
        """``papers.copy_to``; a place needs the confirmation that the copy is not encrypted
        (CFG-030, ARC-016). The drive is the backup's service, the folder a mounted one."""
        if place not in (NOWHERE, THIS_COMPUTER, "drive"):
            raise FirstRunRefused("unknown")
        if place != "nowhere" and not confirmed:
            raise FirstRunRefused("confirm")
        if place == "drive" and not self.instance.cloud.connected():
            raise FirstRunRefused("no_drive")
        if place == "this_computer" and papers_folder() is None:
            raise FirstRunRefused("no_folder")
        backup = self.instance.cloud.settings()
        if place == "drive" and backup is not None:
            place = backup.driver
        self.instance.paper_copy.set_place(user, place, confirm=confirmed)
        self._mark(user, "papers", ANSWERED)

    def answer_trust(self, user: str, level: str) -> None:
        """The assistant's trust level (AUT-009), recorded as the user's answer (CFG-027)."""
        if level not in {t.value for t in Trust}:
            raise FirstRunRefused("unknown")
        self.instance.assistant.set_trust(user, level)
        summary = f"{user} answered how much autodo does on its own: {level}"
        self.instance.record(f"user:{user}", "setting", summary)
        self._mark(user, "trust", ANSWERED)

    def answer_updates(self, user: str, on: bool) -> None:
        """The release check (REL-017): nothing is sent before this answer (CFG-028)."""
        check = self.instance.release_check
        if not check.answered() or check.enabled() != on:
            check.set_enabled(user, on, during_setup=True)
            if on:
                actor = f"user:{user}"
                self.start_job(lambda: self.instance.run_job(RELEASE_JOB, started_by=actor))
        self._mark(user, "updates", ANSWERED)

    # ── the first report (CFG-029) ──────────────────────────────────────
    def start_report(self, user: str) -> None:
        """Start the first mail check once, and mark First run as reached."""
        found = self.progress()
        if found is None or found.user != user:
            raise FirstRunRefused("not_for_you")
        if self._get(REPORT) is None and self.has_mailbox():
            self._set(user, REPORT, "started")
            self.start_job(self._first_check(user))
        found.reported = True
        self._save(found)

    def _first_check(self, user: str) -> Callable[[], object]:
        def run() -> object:
            try:
                return self.instance.run_job(SWEEP_JOB, started_by=f"user:{user}")
            finally:
                self._set(user, REPORT, "finished")

        return run

    def has_mailbox(self) -> bool:
        mail = self.instance.mail
        return any(mail.here(c) for c in mail.connections())

    def counts(self) -> Counts:
        state = self._get(REPORT)
        if state is None:
            return Counts(started=False, finished=False)
        mail = self.instance.mail

        def total(category: str | None = None) -> int:
            return mail.mails(None, None, 0, category)[1]

        return Counts(
            started=True,
            finished=state == "finished",
            read=total(),
            filed=total(DOCUMENT),
            put_away=total(NOISE) + total(FYI),
            need_you=total(ACTION),
        )
