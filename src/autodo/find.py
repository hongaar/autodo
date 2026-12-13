"""Find or ask on an instance (assistant/search SRH-013 to SRH-017, assistant/chat CHT-017 to
CHT-020; change ``redesign-find-or-ask``).

A thin layer over the search service and chat (design D1): matches in four groups across the areas
in view, a match opened in place, what autodo knows about a subject, and a question asked as a
conversation of one question in the area in view or the default area (design D2, D4).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from email.utils import parseaddr
from typing import TYPE_CHECKING, Literal

from autodo.chat import REPLY, USER, WAITING, told
from autodo.core.assistant.links import ABOUT, CONFIRMED
from autodo.core.reconciliation import PAYS
from autodo.ports.search import EntryKind

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance
    from autodo.search import Hit

FIND = "find"
"""The mode of a conversation asked from Find (CHT-017, CHT-019)."""
SHOWN = 3
IN_ONE_PLACE = 20
ASKED_BEFORE = 10
TRIES = 3
POOL = 50
SHORT = 280

Group = Literal["subjects", "mail", "papers", "money"]
Place = Literal["mail", "papers", "money"]
GROUPS: dict[EntryKind, Group] = {
    EntryKind.SUBJECT: "subjects",
    EntryKind.MAIL: "mail",
    EntryKind.DOCUMENT: "papers",
    EntryKind.TRANSACTION: "money",
}
KIND_OF_PLACE: dict[Place, EntryKind] = {
    "mail": EntryKind.MAIL,
    "papers": EntryKind.DOCUMENT,
    "money": EntryKind.TRANSACTION,
}
PLACE_OF_ITEM: dict[str, Place] = {"mail": "mail", "document": "papers", "transaction": "money"}


@dataclass(frozen=True, slots=True)
class Amount:
    minor: int
    currency: str


@dataclass(frozen=True, slots=True)
class Match:
    id: int
    scope_id: int
    kind: Literal["subject", "mail", "papers", "money"]
    title: str
    line: str
    day: date | None
    amount: Amount | None


@dataclass(frozen=True, slots=True)
class Found:
    matches: list[Match] = field(default_factory=list[Match])
    more: int = 0


@dataclass(frozen=True, slots=True)
class Groups:
    subjects: Found
    mail: Found
    papers: Found
    money: Found
    can_ask: bool


@dataclass(frozen=True, slots=True)
class Source:
    place: Place
    id: int
    title: str


@dataclass(frozen=True, slots=True)
class Opened:
    id: int
    scope_id: int
    place: Place
    title: str
    short: str | None
    facts: list[tuple[str, str]]


@dataclass(frozen=True, slots=True)
class Knows:
    id: int
    label: str | None
    text: str
    sensitive: bool


@dataclass(frozen=True, slots=True)
class About:
    id: int
    scope_id: int
    name: str
    kind: str
    knows: list[Knows]
    counts: dict[Place, int]


@dataclass(frozen=True, slots=True)
class Answer:
    id: int
    scope_id: int
    question: str
    state: Literal["answered", "waiting"]
    text: str
    known: bool
    sources: list[Source]


@dataclass(frozen=True, slots=True)
class Asked:
    id: int
    question: str
    at: datetime


class Missing(LookupError):
    """There is no such thing to show here."""


def can_ask(text: str) -> bool:
    """Two or more words offer to ask (design D5)."""
    return len(text.split()) >= 2


def sender_name(sender: str) -> str:
    """The sender's name; without one, the site of the address (``eneco.example``), never the raw
    header."""
    name, address = parseaddr(sender)
    if name:
        return name
    _, at, site = address.rpartition("@")
    return site if at and site else address or sender


def amount_text(minor: int, currency: str) -> str:
    """``-14210`` ``EUR`` → ``\u2212 € 142,10`` (as the screens write amounts)."""
    sign = "\u2212 " if minor < 0 else ""
    whole, cents = divmod(abs(minor), 100)
    grouped = f"{whole:,}".replace(",", ".")
    symbol = "€ " if currency == "EUR" else f"{currency} "
    return f"{sign}{symbol}{grouped},{cents:02d}"


class FindService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    def _session(self):
        return self.instance.store.session()

    # ── finding (SRH-013, SRH-014) ──────────────────────────────────────────
    def find(
        self, user: str, text: str, area: int | None = None, place: Place | None = None
    ) -> Groups:
        """Matches in four groups, three each, or one place's matches, at most 20."""
        empty = Found()
        if not text.strip():
            return Groups(empty, empty, empty, empty, False)
        search = self.instance.search
        if place is not None:
            kind = KIND_OF_PLACE[place]
            found = search.search(
                text, kind=kind.value, scope_id=area, user=user, limit=IN_ONE_PLACE
            )
            matches = [self._match(h) for h in found.hits if h.kind is kind]
            group = Found(matches, max(0, found.kinds.get(kind.value, 0) - len(matches)))
            groups = {g: empty for g in GROUPS.values()}
            groups[GROUPS[kind]] = group
            return Groups(**groups, can_ask=can_ask(text))
        found = search.search(text, scope_id=area, user=user, limit=POOL)
        picked: dict[Group, list[Match]] = {g: [] for g in GROUPS.values()}
        for hit in found.hits:
            group = GROUPS.get(hit.kind)
            if group is not None and len(picked[group]) < SHOWN:
                picked[group].append(self._match(hit))
        groups = {
            group: Found(picked[group], max(0, found.kinds.get(kind.value, 0) - len(picked[group])))
            for kind, group in GROUPS.items()
        }
        return Groups(**groups, can_ask=can_ask(text))

    def _match(self, hit: Hit) -> Match:
        with self._session() as session:
            if hit.kind is EntryKind.SUBJECT:
                subject = session.get_subject(hit.item_id)
                line = "" if subject is None else subject.kind
                return Match(hit.item_id, hit.scope_id, "subject", hit.title, line, None, None)
            if hit.kind is EntryKind.MAIL:
                line = sender_name(hit.sender or "")
                return Match(hit.item_id, hit.scope_id, "mail", hit.title, line, hit.on_date, None)
            if hit.kind is EntryKind.DOCUMENT:
                doc = session.get_document(hit.item_id)
                amount = None
                line = ""
                if doc is not None:
                    line = self._folder(session, doc.folder_id)
                    if doc.amount_minor is not None and doc.currency:
                        amount = Amount(doc.amount_minor, doc.currency)
                return Match(
                    hit.item_id, hit.scope_id, "papers", hit.title, line, hit.on_date, amount
                )
            found = session.bank_transaction(hit.item_id)
            if found is None:
                return Match(hit.item_id, hit.scope_id, "money", hit.title, "", hit.on_date, None)
            tx = found[0]
            return Match(
                tx.item_id,
                tx.scope_id,
                "money",
                hit.title,
                tx.description,
                tx.booked,
                Amount(tx.amount_minor, tx.currency),
            )

    @staticmethod
    def _folder(session: SqliteSession, folder_id: int | None) -> str:
        """A paper's folder as ``Bills, Energy``; ``Unsorted`` at the area's root (ARC-006)."""
        names: list[str] = []
        while folder_id is not None:
            folder = session.get_folder(folder_id)
            if folder is None:
                break
            name = folder.name
            if name is None and folder.subject_id is not None:
                subject = session.get_subject(folder.subject_id)
                name = None if subject is None else subject.name
            names.insert(0, name or "?")
            folder_id = folder.parent_id
        return ", ".join(names) or "Unsorted"

    # ── a match opened in place (SRH-016) ───────────────────────────────────
    def opened(self, item_id: int) -> Opened:
        item = self.instance.scopes.item(item_id)
        place = PLACE_OF_ITEM.get(item.kind)
        if place is None or item.deleted_at is not None:
            raise Missing(item_id)
        with self._session() as session:
            if place == "mail":
                mail = session.get_mail(item_id)
                if mail is None:
                    raise Missing(item_id)
                text, _ = self.instance.mail.searchable(mail)
                short = " ".join(text.split())[:SHORT] or None
                facts = [("From", sender_name(mail.sender))]
                sent = mail.sent_at or mail.internal_date or mail.imported_at
                facts.append(("Date", sent.date().isoformat()))
                return Opened(item_id, item.scope_id, place, item.title, short, facts)
            if place == "papers":
                doc = session.get_document(item_id)
                if doc is None:
                    raise Missing(item_id)
                facts: list[tuple[str, str]] = []
                if doc.amount_minor is not None and doc.currency:
                    facts.append(("Amount", amount_text(doc.amount_minor, doc.currency)))
                if doc.date is not None:
                    facts.append(("Date", doc.date.isoformat()))
                facts.append(("Folder", self._folder(session, doc.folder_id)))
                return Opened(item_id, item.scope_id, place, doc.title, None, facts)
            found = session.bank_transaction(item_id)
            if found is None:
                raise Missing(item_id)
            tx = found[0]
            facts = [
                ("Amount", amount_text(tx.amount_minor, tx.currency)),
                ("Date", tx.booked.isoformat()),
            ]
            if tx.description:
                facts.append(("Says", tx.description))
            paid = [
                link.to_item
                for link in session.links_of(item_id)
                if link.type == PAYS and link.from_item == item_id and link.state == CONFIRMED
            ]
            paper = session.get_item(paid[0]) if paid else None
            facts.append(("Matched to", paper.title) if paper is not None else ("Paper", ""))
            return Opened(item_id, item.scope_id, place, item.title, None, facts)

    # ── what I know about a person or thing (SRH-015) ───────────────────────
    def subject(self, subject_id: int) -> About:
        subject = self.instance.subjects.subject(subject_id)
        keys = self.instance.assistant.keys
        counts: dict[Place, int] = {"mail": 0, "papers": 0, "money": 0}
        with self._session() as session:
            facts = session.subject_facts([subject_id], include_sensitive=True)
            for link in session.links_of(subject_id):
                if link.type != ABOUT or link.state != CONFIRMED or link.to_item != subject_id:
                    continue
                other = session.get_item(link.from_item)
                place = None if other is None else PLACE_OF_ITEM.get(other.kind)
                if place is not None and other is not None and other.deleted_at is None:
                    counts[place] += 1
        knows: list[Knows] = []
        for f in facts:
            key = keys.get(f.fact_key) if f.fact_key else None
            if key is not None and f.value is not None:
                knows.append(Knows(f.item_id, key.shown, f.value, f.sensitive))
            else:
                knows.append(Knows(f.item_id, None, f.text, f.sensitive))
        return About(subject.item_id, subject.scope_id, subject.name, subject.kind, knows, counts)

    def tries(self) -> list[str]:
        """A few names to try: the people and things with the most links (screens.md 7)."""
        with self._session() as session:
            subjects = [s for s in session.subjects() if s.merged_into is None]
            ranked = sorted(
                subjects, key=lambda s: (-len(session.links_of(s.item_id)), s.name.casefold())
            )
        return [s.name for s in ranked[:TRIES]]

    # ── asking (CHT-017 to CHT-019) ─────────────────────────────────────────
    def default_area(self) -> int:
        """Where a question asked with all areas in view lives (design D2): the first area."""
        areas = self.instance.scopes.areas()
        if not areas:
            raise Missing("no area")
        return min(a.id for a in areas)

    def ask(self, user: str, question: str, area: int | None) -> Answer:
        """A conversation of one question, answered by ``chat.respond`` (CHT-017, design D4)."""
        chat = self.instance.chat
        scope_id = self.default_area() if area is None else area
        conversation = chat.start(user, scope_id, question, mode=FIND)
        chat.send(user, None, conversation, question)
        for _event in chat.respond(user, conversation):
            pass
        return self.answer(user, conversation)

    def answer(self, user: str, conversation_id: int) -> Answer:
        """A question asked from Find and its reply, for showing again (CHT-019)."""
        chat = self.instance.chat
        found = chat.conversation(conversation_id)
        if found.user != user or found.mode != FIND:
            raise Missing(conversation_id)
        with self._session() as session:
            messages = session.messages(conversation_id)
        question = next((m for m in messages if m.role == USER), None)
        reply = next((m for m in reversed(messages) if m.role == REPLY), None)
        if reply is None:
            waiting = question is not None and question.state == WAITING
            text = (question.waiting_reason or "") if waiting and question else ""
            return Answer(
                found.item_id,
                found.scope_id,
                question.text if question else found.title,
                "waiting",
                text,
                True,
                [],
            )
        ids, known = told(found, reply.id)
        return Answer(
            found.item_id,
            found.scope_id,
            question.text if question else found.title,
            "answered",
            reply.text,
            known,
            self._sources(ids),
        )

    def _sources(self, ids: list[int]) -> list[Source]:
        """The named items that live in a place, as links to it (CHT-018)."""
        found: list[Source] = []
        with self._session() as session:
            for item_id in ids:
                item = session.get_item(item_id)
                if item is None or item.deleted_at is not None:
                    continue
                place = PLACE_OF_ITEM.get(item.kind)
                if place is not None:
                    found.append(Source(place, item_id, item.title))
        return found

    def asked(self, user: str) -> list[Asked]:
        """The user's own questions from Find, newest first, at most 10 (CHT-019, SRH-010)."""
        with self._session() as session:
            mine = [c for c in session.conversations(user) if c.mode == FIND and c.user == user]
        mine.sort(key=lambda c: (c.created_at, c.item_id), reverse=True)
        return [Asked(c.item_id, c.title, c.created_at) for c in mine[:ASKED_BEFORE]]
