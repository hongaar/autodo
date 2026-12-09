"""Items to search for (assistant/search). Synthetic data only (constitution P2)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from autodo.core.mail.parse import headers
from autodo.core.objects import ObjectStore
from autodo.mail import ADAPTER_VERSION
from autodo.ports.archive import DocumentFields
from autodo.ports.mail import NewMail
from autodo.ports.scopes import Outcome, Scope
from autodo.search import Results
from tests.fixtures.assistant import scope
from tests.fixtures.llm import Rig, make_rig
from tests.fixtures.synthetic.assistant import EXAMPLE, REMOVED
from tests.fixtures.synthetic.mail import message
from tests.fixtures.synthetic.pdf import pdf

PDF = "application/pdf"


@dataclass
class Searching:
    rig: Rig
    _mailbox: int | None = None
    _mails: int = 0

    @property
    def instance(self):  # type: ignore[no-untyped-def]
        return self.rig.instance

    def scope(self, name: str = "Household", parent: int | None = None) -> Scope:
        return scope(self.rig, name, parent)

    def document(
        self,
        scope_id: int,
        title: str,
        *lines: str,
        doc_type: str = "other",
        on: str | None = None,
        counterparty: str | None = None,
        amount_minor: int | None = None,
        currency: str | None = None,
    ) -> int:
        """A filed PDF whose file text is ``lines``."""
        data = pdf(*lines) if lines else pdf(title)
        sha = self.instance.archive._objects().put(data)  # pyright: ignore[reportPrivateUsage]
        at = self.instance.attribution("user:alex")
        with self.instance.store.session() as session:
            item_id = session.add_item(scope_id, "document", title, "user", at.actor, at)
            session.add_document(
                item_id,
                DocumentFields(
                    doc_type,
                    title,
                    None if on is None else date.fromisoformat(on),
                    counterparty,
                    amount_minor,
                    currency,
                ),
                item_id,
                f"{item_id}.pdf",
                f"{title}.pdf",
                PDF,
                sha,
                len(data),
                None,
                None,
                None,
                at,
            )
        return item_id

    def todo(self, scope_id: int, title: str, notes: str = "", due: str = "") -> int:
        return self.instance.todos.add("alex", scope_id, title, due, notes)

    def fact(self, scope_id: int, text: str, sensitive: bool = False) -> int:
        return self.instance.scopes.add_fact("alex", scope_id, text, sensitive)

    def rule(self, scope_id: int, text: str) -> int:
        return self.instance.scopes.add_rule("alex", scope_id, text)

    def subject(self, scope_id: int, name: str, kind: str = "house") -> int:
        found = self.instance.subjects.create("user:alex", scope_id, name, kind)
        assert found is not None
        return found

    def subject_fact(
        self, subject_id: int, text: str, key: str = "", value: str = "", sensitive: bool = False
    ) -> int:
        return self.instance.subjects.add_fact("alex", subject_id, text, key, value, sensitive)

    def about(self, item_id: int, subject_id: int) -> None:
        at = self.instance.attribution("user:alex")
        with self.instance.store.session() as session:
            session.add_link(item_id, subject_id, "about", 1000, "confirmed", at)

    def mail(
        self,
        scope_id: int,
        subject: str,
        text: str | None = "Hello Alex,\n\nThis is a synthetic message.\n",
        *,
        sender: str = "Sam Example <sam@example.com>",
        html: str | None = None,
        attachments: tuple[tuple[str, str, bytes], ...] = (),
    ) -> int:
        """A synthetic mail stored as a sweep would store it."""
        if self._mailbox is None:
            self._mailbox = self.instance.mail.add_connection(
                "alex", "home-mail", "127.0.0.1", "1143", "starttls", "alex@example.com",
                "mail-test-pass-0123", str(scope_id), True,
            ).id  # fmt: skip
        self._mails += 1
        raw = message(
            subject,
            sender=sender,
            message_id=f"<m{self._mails}@example.com>",
            text=text,
            html=html,
            attachments=attachments,
        )
        head = headers(raw)
        sha = ObjectStore(self.instance.backend, self.instance.keys).put(raw)
        by = self.instance.attribution("job:mail-sweep")
        with self.instance.store.session() as session:
            batch = session.add_batch(f"mail:{self._mailbox}", ADAPTER_VERSION, by)
            return session.add_mail(
                NewMail(
                    self._mailbox, scope_id, f"message-id:{head.message_id}", sha,
                    head.message_id, ADAPTER_VERSION, batch, head.date, head.sender,
                    head.recipients, head.cc, head.subject, head.date, len(raw), False,
                ),
                head.subject,
                "mail:home-mail",
                by,
            )  # fmt: skip

    def episode(
        self, scope_id: int, what: str, why: str, outcome: Outcome, item_id: int | None = None
    ) -> int:
        by = self.instance.attribution("user:alex")
        with self.instance.store.session() as session:
            return session.add_episode(scope_id, item_id, what, why, outcome, by)

    def conversation(self, user: str, scope_id: int, title: str, *replies: str) -> int:
        """A conversation of ``user`` whose assistant replied ``replies``."""
        chat = self.instance.chat
        found = chat.start(user, scope_id, title)
        by = self.instance.attribution("assistant")
        with self.instance.store.session() as session:
            for reply in replies:
                session.add_message(found, "assistant", reply, "done", by)
        return found

    def search(self, text: str = "", **facets: object) -> Results:
        return self.instance.search.search(text, **facets)  # type: ignore[arg-type]

    def titles(self, text: str = "", **facets: object) -> list[str]:
        return [h.title for h in self.search(text, **facets).hits]


@contextmanager
def searching(tmp: Path, setup: Callable[[Rig], None] | None = None) -> Iterator[Searching]:
    rig = make_rig(tmp / "state", modules=(EXAMPLE,))
    if setup is not None:
        setup(rig)
    try:
        yield Searching(rig)
    finally:
        REMOVED.clear()
        rig.instance.close()
