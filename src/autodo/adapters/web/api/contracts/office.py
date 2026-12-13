"""The Back office (screens.md 8, change ``back-office``): seven plain sections, each with one line
of state. Numbers, states and codes only; the frontend's catalogue holds the sentences. Text that
autodo itself wrote (a reason, a fact) comes as it is."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from autodo.adapters.web.api.contracts import AreaQuery, Done, Endpoint, Model, Money
from autodo.adapters.web.api.contracts._common import Place

Trust = Literal["ask_first", "when_sure", "whenever_can"]
"""How much I do on my own (AUT-009)."""
Level = Literal["ask", "do", "never"]
How = Literal["on_my_own", "after_asking"]
State = Literal["fine", "needs_you"]


# ── the home (CFG-007) ───────────────────────────────────────────────────────────
class DidState(Model):
    since_yesterday: int
    """Actions autodo applied since the start of yesterday."""
    put_back: int
    """Of those, how many were put back."""


class KnowState(Model):
    facts: int
    rules: int
    learned_this_week: int


class ConnectionsState(Model):
    mailboxes: int
    models: int
    needs_you: int
    backup_at: datetime | None
    """When the last copy to cloud storage was made, ``None`` without one."""


class PrivacyState(Model):
    spent: Money
    hide_names: bool


class ComputerState(Model):
    name: str
    version: str
    newer: str | None
    needs_you: int
    """Health checks that warn or fail."""


class Home(Model):
    """The state lines worked out by the instance. What I may do takes its line from
    ``office.may`` and Settings from ``settings.list``, the answers those sections already give."""

    did: DidState
    know: KnowState
    connections: ConnectionsState
    privacy: PrivacyState
    computer: ComputerState


# ── What I did (CFG-008) ─────────────────────────────────────────────────────────
class DidQuery(Model):
    area: int | None = None
    place: Place | None = None
    how: How | None = None
    before: datetime | None = None
    """The next page: actions older than this."""


class DidLine(Model):
    id: str
    area: int | None
    place: Place | None
    at: datetime
    code: str
    """The tool's name code; the frontend writes the sentence, as on the receipt (ADR 0018)."""
    titles: list[str]
    """The title of the item it was about, when there is one."""
    how: How
    why: str
    undo: Literal["can", "done", "never"]


class DidDay(Model):
    day: date
    lines: list[DidLine]


class Did(Model):
    days: list[DidDay]
    more: datetime | None
    """Pass as ``before`` for older lines; ``None`` at the end."""


# ── What I may do (CFG-009, AUT-012) ─────────────────────────────────────────────
class Override(Model):
    """An area with its own level for a kind (AUT-013, design D2)."""

    area: int
    level: Literal["off", "ask", "do"]


class Kind(Model):
    id: str
    """The kind's tool name, used to change it; ``money.pay`` for the row that never happens."""
    code: str
    """The name code the frontend's words are found by."""
    place: Place
    level: Level
    by_hand: bool
    stepped_down: bool
    """Lowered to ``ask`` after put backs (AUT-007); counts as by hand until reset."""
    offered: bool
    """autodo offers to do this on its own (AUT-006)."""
    lock: Literal["always_ask", "never"] | None
    reason: Literal["cannot_undo", "no_money"] | None
    """For a locked kind: why it always asks or is never done."""
    overrides: list[Override]


class May(Model):
    trust: Trust
    kinds: list[Kind]


class TrustChoice(Model):
    trust: Trust


class LevelChoice(Model):
    level: Literal["ask", "do"] | None
    """``None`` follows the setting on top again."""


class OfferAnswer(Model):
    accept: bool


# ── What I know (CFG-010) ────────────────────────────────────────────────────────
class Source(Model):
    kind: Literal["paper", "you", "learned", "came_like_this"]
    ref: str | None
    """The paper's id for ``paper``; the action ids it was learned from for ``learned``."""
    title: str | None
    """The paper's title for ``paper``."""
    at: datetime


class KnownItem(Model):
    id: str
    area: int | None
    text: str
    source: Source
    forgotten: bool


class Subject(Model):
    id: str
    area: int | None
    name: str
    kind: str
    facts: list[str]


class Know(Model):
    subjects: list[Subject]
    rules: list[KnownItem]
    facts: list[KnownItem]


class Remember(Model):
    text: str
    area: int | None = None
    """Needed when there is more than one area."""


# ── Connections (CFG-011) ────────────────────────────────────────────────────────
class Mailbox(Model):
    id: str
    name: str
    """The address or the name the user gave it."""
    area: int | None
    state: State
    action: Literal["sign_in"] | None
    last_read: datetime | None


class Bank(Model):
    id: str
    last4: str
    """The last four characters of the account number; the rest is never shown."""
    area: int | None
    last_statement: date | None


class AiModel(Model):
    id: str
    name: str
    here: bool
    """Runs on this computer; nothing it reads leaves it."""
    enabled: bool
    state: State
    used_this_month: int


class Storage(Model):
    where: Literal["this_computer", "cloud"]
    cloud: str | None
    """The cloud service's name (``Google Drive``), ``None`` when kept here only."""
    backup_at: datetime | None
    state: State
    action: Literal["connect", "make_backup", "try_again"] | None
    """``connect`` while kept here only (STO-018), ``try_again`` after a failed copy (CFG-011.h)."""


class Connections(Model):
    mailboxes: list[Mailbox]
    banks: list[Bank]
    models: list[AiModel]
    storage: Storage


class NewMailbox(Model):
    name: str
    host: str
    port: int
    security: Literal["tls", "starttls"]
    username: str
    password: str
    area: int | None = None
    """The area new mail goes to; the default area when left out."""
    preset: Literal["proton-bridge", "gmail", "other"] = "other"
    """The preset the form started from: it fills in the mailbox action settings (CON-011.d)."""
    webmail: Literal["proton", "gmail", ""] | None = None
    """Where its mail can be opened on the web (CON-016); the preset's when left out."""


class NewModel(Model):
    name: str
    kind: str
    """The provider kind of the preset (UIX-009)."""
    base_url: str
    model: str
    model_class: Literal["local", "cloud_small", "cloud_large"]
    api_key: str = ""


class Preset(Model):
    id: str
    """The preset's key; the frontend holds its name and help (``proton-bridge``, ``ollama``)."""
    kind: str
    host: str
    """The address the preset fills in, found on this computer for a local service (CON-013)."""
    port: int | None
    security: str | None
    model_class: str | None


class Presets(Model):
    mailboxes: list[Preset]
    models: list[Preset]


class Added(Model):
    id: str
    state: State


class Checked(Model):
    state: State


class Switch(Model):
    on: bool


class Editable(Model):
    """A mailbox or AI model as its Change sheet starts (CFG-011.e, CFG-011.f). The stored password
    or key is never part of it."""

    id: str
    kind: Literal["mailbox", "model"]
    name: str
    host: str
    """The mail server, or the model's address."""
    port: int | None
    username: str | None
    model: str | None
    here: bool
    """A model on this computer, which has no key."""


class ConnectionChange(Model):
    """A mailbox or AI model changed from its sheet. An empty password or key keeps the stored
    one."""

    name: str
    host: str
    port: int | None = None
    username: str = ""
    password: str = ""
    model: str = ""
    api_key: str = ""


class CloudDriver(Model):
    id: str
    label: str


class CloudPrompt(Model):
    url: str
    code: str | None


class CloudSignIn(Model):
    """Keeping a copy in the cloud from Connections (STO-018.c): the drivers, and the sign-in under
    way."""

    connected: bool
    drivers: list[CloudDriver]
    pending: CloudPrompt | None
    failed: bool
    """The last sign-in was refused or ran out; start again."""


class CloudChoice(Model):
    driver: str


# ── Privacy (CFG-012) ────────────────────────────────────────────────────────────
class Sent(Model):
    id: str
    at: datetime
    workload: str
    """The task, as a code (``mail.summarise``); the frontend says it in words."""
    fields: list[str]
    masked: int
    """How many names and numbers were masked first. No text is kept (LLM-009)."""


class Privacy(Model):
    spent: Money
    limit: Money | None
    hide_names: bool
    sent: list[Sent]


# ── This computer (CFG-013) ──────────────────────────────────────────────────────
class Certificate(Model):
    until: datetime | None
    fingerprint: str | None


class Version(Model):
    running: str
    check: bool
    """Whether the release check is on (REL-019)."""
    checked_at: datetime | None
    newer: str | None
    failed: bool


class Health(Model):
    check: str
    state: State
    summary: str
    hint: str


class Login(Model):
    name: str
    you: bool


class Computer(Model):
    name: str
    address: str
    lan: bool
    hostnames: list[str]
    certificate: Certificate
    version: Version
    health: list[Health]
    """Checks that need you first."""
    logins: list[Login]


class Change(Model):
    at: datetime
    actor: str
    kind: str
    summary: str


class Changes(Model):
    changes: list[Change]


class Name(Model):
    name: str


class Network(Model):
    lan: bool
    hostnames: list[str]


class NewLogin(Model):
    name: str
    password: str
    password2: str


class Password(Model):
    password: str
    password2: str


ENDPOINTS = [
    Endpoint("office.home", "GET", "/office", Home),
    Endpoint("office.did", "GET", "/office/did", Did, query=DidQuery),
    Endpoint("office.put_back", "POST", "/office/did/{line}/put-back", Done),
    Endpoint("office.undo_put_back", "POST", "/office/did/{line}/undo", Done),
    Endpoint("office.may", "GET", "/office/may", May),
    Endpoint("office.trust", "PUT", "/office/may/trust", Done, body=TrustChoice),
    Endpoint("office.level", "PUT", "/office/may/kinds/{kind}", Done, body=LevelChoice),
    Endpoint("office.place", "PUT", "/office/may/places/{place}", Done, body=LevelChoice),
    Endpoint("office.reset", "POST", "/office/may/reset", Done),
    Endpoint("office.offer", "POST", "/office/may/kinds/{kind}/offer", Done, body=OfferAnswer),
    Endpoint("office.know", "GET", "/office/know", Know, query=AreaQuery),
    Endpoint("office.remember", "POST", "/office/know", KnownItem, body=Remember),
    Endpoint("office.forget", "POST", "/office/know/{item}/forget", Done),
    Endpoint("office.unforget", "POST", "/office/know/{item}/undo", Done),
    Endpoint("office.connections", "GET", "/office/connections", Connections, query=AreaQuery),
    Endpoint("office.presets", "GET", "/office/connections/presets", Presets),
    Endpoint("office.add_mailbox", "POST", "/office/connections/mailboxes", Added, body=NewMailbox),
    Endpoint("office.add_model", "POST", "/office/connections/models", Added, body=NewModel),
    Endpoint("office.storage", "GET", "/office/connections/storage", CloudSignIn),
    Endpoint(
        "office.connect_storage", "POST", "/office/connections/storage", Done, body=CloudChoice
    ),
    Endpoint("office.connection", "GET", "/office/connections/{connection}", Editable),
    Endpoint(
        "office.change", "PUT", "/office/connections/{connection}", Checked, body=ConnectionChange
    ),
    Endpoint("office.check", "POST", "/office/connections/{connection}/check", Checked),
    Endpoint("office.enable", "PUT", "/office/connections/{connection}/enabled", Done, body=Switch),
    Endpoint("office.remove", "DELETE", "/office/connections/{connection}", Done),
    Endpoint("office.backup", "POST", "/office/connections/backup", Done),
    Endpoint("office.privacy", "GET", "/office/privacy", Privacy),
    Endpoint("office.hide_names", "PUT", "/office/privacy/hide-names", Done, body=Switch),
    Endpoint("office.computer", "GET", "/office/computer", Computer),
    Endpoint("office.check_release", "POST", "/office/computer/check", Version),
    Endpoint("office.release_check", "PUT", "/office/computer/check", Done, body=Switch),
    Endpoint("office.rename", "PUT", "/office/computer/name", Done, body=Name),
    Endpoint("office.network", "PUT", "/office/computer/network", Done, body=Network),
    Endpoint("office.changes", "GET", "/office/computer/changes", Changes),
    Endpoint("office.add_login", "POST", "/office/computer/logins", Done, body=NewLogin),
    Endpoint("office.password", "PUT", "/office/computer/logins/{name}", Done, body=Password),
    Endpoint("office.remove_login", "DELETE", "/office/computer/logins/{name}", Done),
]
