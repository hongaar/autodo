"""An instance with a fake model and the test IMAP server, for triage and mailbox actions.

The fake model places and triages each mail by its subject, as a test scripts it: synthetic
subjects only, example.com only (constitution P2).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from autodo.adapters.mail.imap import ImapSource
from autodo.core.jobs import JobStatus
from autodo.core.mail.rules import TidyFields
from autodo.instance import Instance
from autodo.ports.assistant import Action
from autodo.ports.llm import ModelRequest
from autodo.ports.mail import MailConnectionRecord, MailRecord
from tests.fixtures.imap_server import ImapTestServer, Message, running
from tests.fixtures.llm import Rig, make_rig
from tests.fixtures.mail import PASS, USER, Tls, tls
from tests.fixtures.synthetic.mail import message

MARK_READ, LABEL, MOVE, CREATE = "mail.mark_read", "mail.label", "mail.move", "mail.create_mailbox"
TOOLS = (MARK_READ, LABEL, MOVE, CREATE)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "m"


@dataclass
class Triaged:
    rig: Rig
    server: ImapTestServer
    cert: Tls
    household: int
    bv: int
    decisions: dict[str, tuple[str, float, str]] = field(
        default_factory=dict[str, tuple[str, float, str]]
    )
    """Subject → (category, confidence, reason); others are ``fyi`` at 0.9."""
    gists: dict[str, str] = field(default_factory=dict[str, str])
    """Subject → the gist ``mail.triage`` answers (MTR-020); others get none."""
    records: set[str] = field(default_factory=set[str])
    """Subjects whose text ``mail.triage`` answers is itself a bill or receipt (MTR-041)."""
    places: dict[str, int] = field(default_factory=dict[str, int])
    """Subject → scope id that ``scope.assign`` answers; others stay in the default scope."""
    sure: dict[str, float] = field(default_factory=dict[str, float])
    """Subject → the confidence ``scope.assign`` answers with; others ``0.9``."""
    triage_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    todos: dict[str, tuple[list[tuple[str, str]], float]] = field(
        default_factory=dict[str, tuple[list[tuple[str, str]], float]]
    )
    """Subject → ([(title, due)], confidence) that ``mail.extract_actions`` answers."""
    details: dict[str, dict[str, Any]] = field(default_factory=dict[str, dict[str, Any]])
    """Subject → the card details ``mail.extract_actions`` answers with its first todo."""
    events: dict[str, list[dict[str, Any]]] = field(default_factory=dict[str, list[dict[str, Any]]])
    """Subject → the events ``mail.extract_actions`` answers (MTR-031); others get none."""
    fields: dict[str, dict[str, Any]] = field(default_factory=dict[str, dict[str, Any]])
    """File name → the fields ``document.extract_fields`` answers; others are ``other``."""
    taxonomy: list[str] = field(default_factory=list[str])
    """The folders ``archive.taxonomy`` proposes; none by default, so nothing is created."""
    taxonomy_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    extract_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    extract_reason: str = "the mail asks for it"
    """The reason ``mail.extract_actions`` gives."""
    file_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    file_instructions: list[str] = field(default_factory=list[str])
    """The instructions each ``document.extract_fields`` call was sent."""
    how: list[str] = field(default_factory=lambda: ["Open the mail.", "Do what it asks."])
    """The steps ``todo.how`` answers (TDO-012)."""
    how_actions: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    """What ``todo.how`` answers that its steps offer (TDO-013)."""
    how_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    asks: dict[str, tuple[bool, float, str]] = field(
        default_factory=dict[str, tuple[bool, float, str]]
    )
    """Subject → (asks, confidence, ask) that ``mail.awaits_reply`` answers; others ask nothing."""
    wait_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    learns: tuple[str, str] | None = None
    """The (op, text) ``memory.update`` proposes from every episode it gets; none by default."""
    memory_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    mark: int = 0

    @property
    def instance(self) -> Instance:
        return self.rig.instance

    def answer(self, request: ModelRequest) -> dict[str, Any]:
        data = json.loads(request.input_json)
        if request.workload == "scope.assign":
            found = re.search(r"^Subject: (.*)$", data["item"], re.M)
            subject = found[1] if found else ""
            return {
                "scope_id": self.places.get(subject, data["default_scope"]),
                "confidence": self.sure.get(subject, 0.9),
            }
        if request.workload == "mail.extract_actions":
            self.extract_requests.append(data)
            subject = data["mail"]["subject"]
            todos, confidence = self.todos.get(subject, ([], 0.9))
            listed: list[dict[str, Any]] = [
                {"title": title, "due": due, "details": {"steps": [f"{title}."]}}
                for title, due in todos
            ]
            if listed and subject in self.details:
                listed[0]["details"] = {"steps": [f"{todos[0][0]}."], **self.details[subject]}
            answer = {"todos": listed, "reason": self.extract_reason, "confidence": confidence}
            if subject in self.events:
                answer["events"] = self.events[subject]
            return answer
        if request.workload == "mail.awaits_reply":
            self.wait_requests.append(data)
            asks, confidence, ask = self.asks.get(data["mail"]["subject"], (False, 0.9, ""))
            return {"asks": asks, "ask": ask, "reason": "synthetic", "confidence": confidence}
        if request.workload == "todo.how":
            self.how_requests.append(data)
            return {"steps": self.how, "actions": self.how_actions, "confidence": 0.9}
        if request.workload == "archive.taxonomy":
            self.taxonomy_requests.append(data)
            return {"folders": list(self.taxonomy), "confidence": 0.9}
        if request.workload == "document.extract_fields":
            self.file_requests.append(data)
            self.file_instructions.append(request.instructions)
            name = data["file"]["name"]
            fields = self.fields.get(name, {"type": "other", "title": name})
            return {"confidence": 0.9, **fields}
        if request.workload == "memory.update":
            self.memory_requests.append(data)
            ids = [e["id"] for e in data["episodes"]]
            if self.learns is None:
                return {"proposals": [], "confidence": 0.9}
            op, text = self.learns
            learned = {"op": op, "text": text, "reason": "Seen", "episode_ids": ids}
            return {"proposals": [learned], "confidence": 0.9}
        if request.workload == "ledger.categorise":
            return {"placed": [], "confidence": 0.9}
        self.triage_requests.append(data)
        subject = data["mail"]["subject"]
        category, confidence, reason = self.decisions.get(subject, ("fyi", 0.9, "worth knowing"))
        answer: dict[str, Any] = {"category": category, "reason": reason, "confidence": confidence}
        if subject in self.gists:
            answer["gist"] = self.gists[subject]
        if subject in self.records:
            answer["record"] = True
        return answer

    def add(
        self,
        *,
        tidy: bool = True,
        tidy_fields: TidyFields | None = None,
        sent: bool = False,
        name: str = "imap-test",
        webmail: str = "",
    ) -> MailConnectionRecord:
        """Add a connection, turn tidying on if asked, and record each mailbox's start."""
        mail = self.instance.mail
        added = mail.add_connection(
            "alex",
            name,
            "127.0.0.1",
            str(self.server.port),
            "starttls",
            USER,
            PASS,
            str(self.household),
            sent,
            tidy_fields,
            webmail,
        )
        if tidy:
            f = added
            mail.set_tidy(
                "alex",
                added.id,
                True,
                f.label_mode,
                f.label_prefix,
                f.completed_folder,
                f.folder_prefix,
                f.noise_folder,
            )
        assert self.sweep()[0] is JobStatus.SUCCEEDED
        self.mark = len(self.server.commands)
        return mail.connection(added.id)

    def level(self, tool: str, level: str, scope: int | None = None) -> None:
        self.instance.assistant.set_level("alex", scope or self.household, tool, level)

    def levels(self, level: str, scope: int | None = None) -> None:
        for tool in (MARK_READ, LABEL, MOVE):
            self.level(tool, level, scope)

    def deliver(self, subject: str, folder: str = "INBOX", **kwargs: Any) -> Message:
        kwargs.setdefault("message_id", f"<{_slug(subject)}@example.com>")
        flags = kwargs.pop("flags", ())
        internal_date = kwargs.pop("internal_date", None)
        return self.server.deliver(
            message(subject, **kwargs), folder, flags=flags, internal_date=internal_date
        )

    def writes(self) -> list[str]:
        """Writing commands since the connection was set up (turning tidying on checks it)."""
        since = self.server.commands[self.mark :]
        reads = {c.name for c in self.server.commands} - {c.name for c in self.server.writes()}
        return [c.name for c in since if c.name not in reads]

    def sweep(self) -> tuple[JobStatus, str]:
        outcome = self.instance.run_job("mail-sweep")
        return outcome.status, outcome.message

    def mail(self, subject: str) -> MailRecord:
        page, found = 0, list[MailRecord]()
        while True:
            rows, _ = self.instance.mail.mails(None, None, page)
            found += [m for m in rows if m.subject == subject]
            if not rows:
                break
            page += 1
        (one,) = found
        return one

    def actions(self, subject: str) -> list[Action]:
        return list(self.instance.mail.view(self.mail(subject).item_id).actions)

    def by_tool(self, subject: str, tool: str) -> list[Action]:
        return [a for a in self.actions(subject) if a.tool == tool]

    def flags(self, folder: str, subject: str) -> set[str]:
        found = self.server.message(folder, subject)
        assert found is not None, f"{subject} is not in {folder}"
        return set(found.flags)


@contextmanager
def triaged(
    tmp_path: Path, server: ImapTestServer | None = None, cert: Tls | None = None
) -> Iterator[Triaged]:
    """An instance with scopes ``Household`` and ``Example BV``; by default the server has an
    ``Archive`` marked ``\\Archive`` and a ``Noise`` folder."""
    cert = cert or tls()
    if server is None:
        server = ImapTestServer(context=cert.context)
        server.add_folder("Archive", "\\Archive")
        server.add_folder("Noise")
    with running(server):
        rig = make_rig(tmp_path / "state", mail_source=ImapSource(cafile=cert.cafile(tmp_path)))
        scopes = rig.instance.scopes
        household = scopes.default_area().id
        bv = scopes.add_scope("alex", "Example BV").id
        scopes.set_charter("alex", household, "Family of four")
        scopes.set_charter("alex", bv, "Dutch BV, quarterly BTW")
        made = Triaged(rig, server, cert, household, bv)
        rig.model("local-a", made.answer)
        rig.add("local-a", "local")
        try:
            yield made
        finally:
            rig.instance.close()
