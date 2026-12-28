"""The Back office (screens.md 8, change ``back-office``): nine plain sections, each with one line
of state. Numbers, states and codes only; the frontend's catalogue holds the sentences. Text that
autodo itself wrote (a reason, a fact) comes as it is."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import Field

from autodo.adapters.web.api.contracts import AreaQuery, Done, Endpoint, Model, Money, Stock
from autodo.adapters.web.api.contracts._common import Place, Update

Trust = Literal["ask_first", "when_sure", "whenever_can"]
"""How much I do on my own (AUT-009)."""
Level = Literal["ask", "do", "never"]
State = Literal["fine", "needs_you"]


# ── the home (CFG-007) ───────────────────────────────────────────────────────────
class LogbookState(Model):
    since_yesterday: int
    """Lines of yesterday and today."""
    last: datetime | None
    """When the last line of all was, in the user's time zone."""


class KnowState(Model):
    facts: int
    rules: int
    learned_this_week: int


class ConnectionsState(Model):
    mailboxes: int
    services: int
    """Connected AI services."""
    needs_you: int
    backup_at: datetime | None
    """When the last copy to cloud storage was made, ``None`` without one."""


class PrivacyState(Model):
    spent: Money
    hide_names: bool
    recording: bool
    """The recorder is on (CFG-046)."""


class InstallationState(Model):
    name: str
    version: str
    newer: str | None
    needs_you: int
    """Health checks that warn or fail."""


class AreasState(Model):
    names: list[str]
    """Every area's name, in name order."""
    default: str | None
    """The default area's name (SCP-011), or none while there is no area yet."""


class Home(Model):
    """The state lines worked out by the instance. What I may do takes its line from
    ``office.may`` and Settings from ``settings.list``, the answers those sections already give."""

    know: KnowState
    connections: ConnectionsState
    privacy: PrivacyState
    installation: InstallationState
    areas: AreasState
    logbook: LogbookState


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
    kind: Literal["paper", "you", "learned", "came_like_this", "did"]
    """``did``: a learned example, from what a user did with an item (TUN-006, CFG-035)."""
    ref: str | None
    """The paper's id for ``paper``; the action ids it was learned from for ``learned``."""
    title: str | None
    """The paper's title for ``paper``."""
    at: datetime


class Example(Model):
    """What a learned example names (TUN-006): the item's sender and subject, and its value."""

    workload: str
    sender: str
    subject: str
    value: str
    """``None`` for an extraction example where nothing stood (TUN-019)."""


class KnownItem(Model):
    id: str
    """A fact's or rule's id, or ``example:<id>`` for a learned example."""
    kind: Literal["fact", "rule", "example"]
    area: int | None
    text: str
    source: Source
    forgotten: bool
    example: Example | None = None


class SubjectRef(Model):
    id: str
    name: str


class WarrantyLine(Model):
    """The warranty a person's or thing's row shows (WRT-004)."""

    until: date
    ended: bool
    """The day has passed: it says the warranty ended."""


class Subject(Model):
    id: str
    area: int | None
    name: str
    kind: str
    facts: list[str]
    """Its facts, apart from the warranty's dates, which ``warranty`` holds."""
    warranty: WarrantyLine | None = None
    maybe_same: SubjectRef | None = None
    """The subject this one is flagged as a possible duplicate of (SBJ-005, CFG-036)."""


class ChangeKnown(Model):
    """Change of a fact or rule: its text and its area, saved together (CFG-035)."""

    text: str
    area: int


class SameAs(Model):
    into: str


class MoveTo(Model):
    area: int


class Undoable(Model):
    action: str
    """The action to put back with Undo."""


class NotSame(Model):
    other: str
    """The subject it was flagged against, for Undo."""


PaperKind = Literal["passport", "id_card", "driving_licence"]


class IdPaper(Model):
    """One ID paper of a person or thing (CFG-040)."""

    paper: PaperKind
    expiry: date | None
    last: str | None
    """The number's last two characters, all a screen shows until Show number."""


class IdPapers(Model):
    papers: list[IdPaper]
    """Passport, ID card and driving licence, in that order; empty when it has none."""


class PaperNumber(Model):
    number: str


class ChangePaper(Model):
    """Change or Add on an ID paper (CFG-041)."""

    expiry: date
    number: str | None = None


class Warranty(Model):
    """The Warranty part of a person's or thing's Change sheet (CFG-042)."""

    bought_on: date | None
    until: date | None
    by_law: bool
    paper: str | None
    """The invoice or receipt the dates came from, to open in Papers."""
    shop: str | None
    amount: str | None
    """Its amount, written out: ``€ 649,00``."""


class Warranties(Model):
    warranty: Warranty | None
    """None when it has no warranty: the sheet offers Add one."""


class ChangeWarranty(Model):
    """Change or Add on a warranty (CFG-043); no end date is two years by law."""

    bought_on: date
    until: date | None = None


class SummaryItem(Model):
    """A fact or rule a summary was made from (CFG-044)."""

    kind: Literal["fact", "rule"]
    text: str


class Summary(Model):
    """An area's current summary of its facts and rules (MEM-015, CFG-044)."""

    area: int | None
    text: str
    facts: int
    rules: int
    items: list[SummaryItem]


class Know(Model):
    subjects: list[Subject]
    rules: list[KnownItem]
    facts: list[KnownItem]
    summaries: list[Summary]
    """Only the areas with a current summary, used when everything doesn't fit (SCP-018)."""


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
    action: Literal["sign_in", "check_certificate"] | None
    """``check_certificate`` while its server's certificate is not trusted yet, or changed
    (CFG-034)."""
    last_read: datetime | None


class Bank(Model):
    """An account read from statement files only (CON-023)."""

    id: str
    last4: str
    """The last four characters of the account number; the rest is never shown."""
    area: int | None
    last_statement: date | None


class BankLine(Model):
    """An account of a bank connection (SEB-007)."""

    id: int
    name: str
    last4: str
    currency: str
    area: int | None
    """``None`` while the account is left out."""
    business: bool
    """The bank says it is a business account."""


class OtherCurrency(Model):
    """An account whose fetch held a payment in another currency (LED-035)."""

    account: str
    currency: str


class BankConnectionRow(Model):
    """A bank connection in Connections (CON-023, CON-024)."""

    id: int
    bank: str
    how: Literal["sign_in", "key"]
    """Signed in at the bank, or a key (Revolut Business, Trading 212)."""
    accounts: list[BankLine]
    last_fetch: datetime | None
    until: datetime | None
    """When the permission at the bank ends; ``None`` for a key."""
    state: Literal["fine", "needs_you", "ended"]
    reason: Literal["off", "currency", "refused", "unreachable", "failed", "ends", "ended"] | None
    off: Money | None
    """How far a fetch was off the bank's balance, for ``off``."""
    other: OtherCurrency | None = None
    """What a fetch held in another currency, for ``currency``."""


class BankChoice(Model):
    name: str
    country: str
    how: Literal["sign_in", "key"]


class BankChoices(Model):
    """Every bank to choose from, and whether the one-time setup is done (CON-025, SEB-001)."""

    banks: list[BankChoice]
    ready: bool


class BankSetup(Model):
    """The one-time setup: the public key to download and the return address to register."""

    public_key: str
    back: str
    app_id: str | None


class BankAppId(Model):
    app_id: str


class BankStart(Model):
    name: str
    country: str = ""
    connection: int | None = None
    """Renewing this connection."""


class BankAddress(Model):
    address: str
    """The address the browser landed on after signing in at the bank."""


class BankKey(Model):
    bank: str
    """The bank or broker the key is for, by its name in the list."""
    key: str
    secret: str = ""
    """The key's secret, where there is one (Trading 212)."""
    connection: int | None = None
    """Changing this connection's key."""


class BankAreas(Model):
    areas: dict[str, int | None]
    """Each account's area by its id; ``None`` leaves it out."""


class ModelPrice(Model):
    """A model's price per million tokens, and where it came from (CON-019)."""

    input: Money
    output: Money
    source: Literal["typed", "service", "list", "free"]
    checked: date | None
    """The day the shipped price list was checked, for ``list``."""


class AiChoice(Model):
    """A chosen model (LLM-020, LLM-021)."""

    service: str
    model: str
    name: str
    service_name: str
    here: bool
    """Runs on this computer; nothing it reads leaves it."""
    price: ModelPrice | None
    used_this_month: int
    """Requests to its service this calendar month."""


class AiState(Model):
    model: AiChoice | None
    search: AiChoice | None
    """The model for searching by meaning; ``None`` while it is off."""
    hide_names: bool
    """Hide names and numbers first (RED-011); IDs are always hidden."""
    spent: Money
    """This calendar month's AI cost (LLM-008), in the currency the services bill in."""
    limit: Money | None
    """The monthly limit, ``None`` for none; changed with ``ai.monthly_limit`` (CFG-038)."""


ServiceHow = Literal["key", "sign_in", "this_computer"]


class AiService(Model):
    id: str
    name: str
    how: ServiceHow
    """Connected with a key, by signing in (OpenRouter) or found on this computer."""
    models: int
    state: State
    action: Literal["choose_model", "change_key"] | None
    """``choose_model`` when a chosen model left its list (CON-021.c)."""
    checked_at: datetime | None


class CloudService(Model):
    """A connected cloud storage service (STO-019). The account is shown; its sign-in never is."""

    id: str
    label: str
    account: str
    papers_folder: str
    """The path of its papers folder from the top of the service (STO-017, STO-022)."""
    backup_folder: str
    """The path of its vault folder from the top of the service (STO-023)."""
    inbox: bool
    """Whether it keeps an Inbox folder with the papers (STO-016)."""


class Papers(Model):
    """Where papers are kept (ARC-014, STO-021)."""

    place: str
    """``nowhere``, ``this_computer`` or a connected service's id."""
    folder: str | None
    """Where the copy is, as the user sees it; ``None`` while papers stay only in autodo."""
    inbox: str | None
    """Where the inbox folder is (INB-003), ``None`` without one."""
    here: bool
    """Whether a folder on this computer is there for the papers (LCH-022)."""
    choices: list[str]
    """The connected services that can keep the papers."""


class SharingVersion(Model):
    """One version of the data while there are two (SHR-008, SHR-013), or one set aside."""

    stem: str
    machine: str
    user: str
    at: datetime
    """When its newest copy was made."""
    papers: int
    mails: int
    payments: int


class Sharing(Model):
    """Who makes the changes (SHR-012, SHR-013); absent while no other computer uses the data."""

    state: Literal[
        "here", "asked", "reader", "asking", "lapsed", "holder_gone", "claiming", "two_versions"
    ]
    """``here``: this computer makes the changes; ``asked``: and another asks for them; ``reader``,
    ``asking`` (this reader asked), ``lapsed`` (the request ran out), ``holder_gone`` (not seen
    for the time to live), ``claiming`` (taking over), ``two_versions`` (SHR-008)."""
    who: str | None
    """The user who makes the changes elsewhere, or who asks for them."""
    machine: str | None
    since: datetime | None
    seen: datetime | None
    versions: list[SharingVersion]
    set_aside: list[SharingVersion]


class Storage(Model):
    where: Literal["this_computer", "cloud"]
    cloud: str | None
    """The name of the service the backup goes to (``Google Drive``), ``None`` without a backup."""
    backup_at: datetime | None
    state: State
    action: Literal["connect", "choose", "make_backup", "try_again"] | None
    """Without a backup (STO-018): ``connect`` when no service is connected, ``choose`` when one
    is; ``try_again`` after a failed copy (CFG-011.h)."""
    services: list[CloudService]
    """The Cloud storage group (STO-004.b, STO-019)."""
    backup: str | None
    """The id of the service the backup goes to."""
    papers: Papers
    sharing: Sharing | None


class Tailscale(Model):
    """The Tailscale group in Connections: open from anywhere (WEB-006), the public calendar feed
    (CAL-013) and the key (CAL-010), which is never shown."""

    set_at: datetime | None
    """When the key was stored; none without a key."""
    host: str | None
    """Where the public feed is on the internet, its own ``ts.net`` name (CAL-009)."""
    state: State
    """The public feed's state."""
    paused: bool
    """Off the internet for everyone from Connections, links and key kept (CAL-013)."""
    feed: bool
    """Some user's public feed is on, so its row shows."""
    tailnet: bool
    """"Open on your tailnet" is on (WEB-006)."""
    tailnet_url: str | None
    """The app's address on the tailnet while it is served there."""
    tailnet_state: State


class TailnetSwitch(Model):
    """Open on the household's tailnet, or not (WEB-006)."""

    on: bool


class FeedPause(Model):
    """Pause the public calendar feed for everyone, or turn it on again (CAL-013)."""

    paused: bool


class TailscaleKey(Model):
    """A new Tailscale key for the public calendar feed (CAL-010), or ``None`` to remove it."""

    key: str | None


class Connections(Model):
    mailboxes: list[Mailbox]
    bank_connections: list[BankConnectionRow]
    banks: list[Bank]
    """Accounts read only from statement files."""
    ai: AiState
    services: list[AiService]
    storage: Storage
    tailscale: Tailscale
    """The calendar feed's Tailscale key; ``None`` until someone pastes one (CAL-010)."""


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
    """The preset the form started from: it fills in the mailbox action settings (CON-011.d) and
    its web mail (CON-022)."""


class Preset(Model):
    id: str
    """The preset's key; the frontend holds its name and help (``proton-bridge``, ``ollama``)."""
    kind: str
    host: str
    """The address the preset fills in, found on this computer for a local service (CON-013)."""
    port: int | None
    security: str | None


class Presets(Model):
    mailboxes: list[Preset]


class Added(Model):
    id: str
    state: State


class Checked(Model):
    state: State


class Switch(Model):
    on: bool


class MailCertificate(Model):
    """The certificate its server shows, when it needs trusting or was trusted (CON-009)."""

    state: Literal["trusted", "not_trusted", "changed"]
    fingerprint: str
    """SHA-256 in lowercase hex: the one to trust, or the trusted one."""


class Tidying(Model):
    """Tidy this mailbox and its settings (CON-012)."""

    on: bool
    label_mode: Literal["keywords", "label mailboxes", "off"]
    label_prefix: str
    completed_folder: str
    """A folder name, or ``\\Archive`` or ``\\All`` for the one the server marks."""
    folder_prefix: str
    noise_folder: str


class Older(Model):
    """Mail older than the mailbox (MIN-005, MIN-006)."""

    since: datetime
    """Where the mail it reads starts: when the mailbox was added, or the start of a backfill."""
    bringing_in: int | None
    """The days of a confirmed backfill still being brought in."""


class Editable(Model):
    """A mailbox's details sheet (CFG-034, CFG-011.e). The stored password is never part of it."""

    id: str
    name: str
    host: str
    port: int
    username: str
    certificate: MailCertificate | None
    tidy: Tidying
    older: Older


class ConnectionChange(Model):
    """A mailbox changed from its sheet. An empty password keeps the stored one."""

    name: str
    host: str
    port: int | None = None
    username: str = ""
    password: str = ""


class CertificateTrust(Model):
    fingerprint: str
    """The fingerprint the sheet showed; refused when the server now shows another."""


class TidyChange(Model):
    on: bool
    label_mode: Literal["keywords", "label mailboxes", "off"]
    label_prefix: str = ""
    completed_folder: str
    folder_prefix: str = ""
    noise_folder: str = "Noise"


class OlderAsk(Model):
    days: int
    """1 to 365."""


class OlderCount(Model):
    days: int
    count: int
    size: int
    """Bytes, all mailboxes together."""


class OlderConfirm(Model):
    days: int
    tidy: bool = False
    """Also tidy these (MTR-005)."""


# ── AI services and models (CFG-011.i to .k, CON-021 to CON-020) ─────────────────
class ModelChoice(Model):
    id: str
    name: str
    price: ModelPrice | None
    """``None`` while the price is unknown; calls are then recorded without a cost."""
    in_use: bool


class ServiceModels(Model):
    """One service's models for a purpose, as a side sheet lists them."""

    service: str
    name: str
    how: ServiceHow
    here: bool
    work: list[ModelChoice]
    """Models that may do all the work."""
    search: list[ModelChoice]
    """Embedding models, only for searching by meaning (CON-015)."""
    suggested: str | None = None
    """The id of the model First run picks as a good start (CFG-025.d), if the service lists one."""


class AiModels(Model):
    services: list[ServiceModels]


class Pick(Model):
    service: str
    model: str


class SearchPick(Model):
    service: str | None = None
    """``None`` turns searching by meaning off."""
    model: str = ""


class NewService(Model):
    service: Literal["anthropic", "openai", "lm_studio", "ollama"]
    """The service to connect; OpenRouter connects by signing in instead (CON-017)."""
    api_key: str = ""


class ServiceKey(Model):
    api_key: str


class PriceChange(Model):
    """Typed prices per million tokens; both empty go back to the next source (CON-019.c)."""

    model: str
    input: str = ""
    output: str = ""


class ModelMark(Model):
    """A model of the service to mark as an embedding model (CON-015)."""

    model: str


class SignInStart(Model):
    url: str
    """OpenRouter's sign-in page, to open in a new tab."""


class SignInCode(Model):
    code: str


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
    """Whether the backup goes to a connected service."""
    drivers: list[CloudDriver]
    services: list[CloudService]
    backup: str | None
    pending: CloudPrompt | None
    connecting: bool
    """The provider approved and the service is being connected in the background (STO-020)."""
    failed: bool
    """The last sign-in was refused or ran out; start again."""


class CloudChoice(Model):
    driver: str


class PapersChoice(Model):
    """Where papers are kept (ARC-016): ``confirm`` after being told the copy is not encrypted;
    ``remove`` takes away the files autodo wrote when choosing ``nowhere``."""

    place: str
    confirm: bool = False
    remove: bool = False


class FolderName(Model):
    """A service's papers or backup folder: a path from the top of the service (STO-022,
    STO-023)."""

    name: str


class TakeOver(Model):
    """Taking over from a computer not seen for the time to live, after being told (SHR-006)."""

    confirm: bool = False


class VersionPick(Model):
    stem: str


class OtherData(Model):
    """Another autodo's data in a cloud account (SHR-014), by its login names."""

    id: str
    users: list[str]


class OtherDataList(Model):
    vaults: list[OtherData]
    by_path: bool
    """The service finds data elsewhere only by its folder's path (STO-024)."""
    unsaved: bool
    """Changes made here are in no cloud copy yet (SHR-011.b)."""
    synced_at: datetime | None
    """The last copy that holds them; ``None`` when there never was one."""


class Replacement(Model):
    """Replace this computer's data with ``vault`` (SHR-011, SHR-014)."""

    vault: str
    user: str
    password: str
    acknowledge: bool = False
    folder: str = ""
    """The folder the data is in, when it was found by its path (STO-024)."""


class BackupChoice(Model):
    """Where the backup goes: a connected service's id, or ``None`` for no backup (STO-018.d)."""

    driver: str | None


# ── Privacy (CFG-012) ────────────────────────────────────────────────────────────
class Sent(Model):
    id: str
    at: datetime
    workload: str
    """The task, as a code (``mail.summarise``); the frontend says it in words."""
    fields: list[str]
    masked: int
    """How many names and numbers were masked first. No text is kept (LLM-009)."""


Problem = Literal[
    "cut_off",
    "empty",
    "not_json",
    "not_object",
    "wrong_shape",
    "no_confidence",
    "unreachable",
]
"""Why an answer was not usable (LLM-015)."""


class RecordedRow(Model):
    """One recorded call in the list, without its text (CFG-046)."""

    id: str
    at: datetime
    workload: str
    sure: int | None
    """How sure the model was, in percent; ``None`` without a usable answer."""
    problem: Problem | None


class RecorderView(Model):
    by: str
    """What autodo calls who turned it on."""
    until: datetime
    calls: list[RecordedRow]
    """Newest first; a chat of someone else is not among them (CFG-047.d)."""


class HiddenValue(Model):
    placeholder: str
    value: str
    by: Literal["rule", "known", "finder"]
    """What hid it: a fixed rule, a value autodo already knew, or the name finder (RED-012)."""


class RecordedCallView(RecordedRow):
    """One recorded call with its text (LLM-024). It comes from memory and is never stored."""

    service: str
    model: str
    online: bool
    duration_ms: int
    tokens_in: int
    tokens_out: int
    cost_micro: int
    """In millionths of the currency of AI costs."""
    currency: str
    instructions: str
    input: str
    answer: str
    thinking: str
    hidden: list[HiddenValue]
    left_out: bool
    """The text alone was over the recorder's limit, so it was not kept."""


class HidingView(Model):
    """A recorded call as an online service would have been sent it; nothing was (RED-012)."""

    instructions: str
    input: str
    hidden: list[HiddenValue]


class TaskNumbersView(Model):
    workload: str
    answers: int
    unusable: int
    unsure: int
    median_ms: int
    cost_micro: int


class Privacy(Model):
    spent: Money
    limit: Money | None
    hide_names: bool
    online: bool
    """The chosen model is not on this computer, so text leaves it."""
    model: str | None
    """The chosen model's name (CFG-012.b)."""
    sent: list[Sent]
    recorder: RecorderView | None
    """The recorder while it is on (CFG-046)."""
    tasks: list[TaskNumbersView]
    """How the chosen model did over the last 30 days, the most asked task first (CFG-048)."""


# ── This installation (CFG-013) ──────────────────────────────────────────────────────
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
    update: Update | None


class Said(Model):
    """One finding of a check. The frontend writes its sentence from ``health.said.<code>``."""

    code: str
    facts: dict[str, str | int]
    """The names, paths, counts and sizes (in bytes) the sentence needs."""
    at: datetime | None
    """The time the finding names, for the frontend to write in the page's language."""


class Health(Model):
    check: str
    state: State
    says: list[Said]
    fixes: list[str]
    """What to do, as codes; the frontend says each in words (``health.fix.<code>``)."""


class Login(Model):
    name: str
    you: bool
    called: str
    """What autodo calls them (``you.name``); its first letter stands in for a missing picture."""
    picture: bool
    passkeys: int


class Installation(Model):
    name: str
    address: str
    lan: bool
    hostnames: list[str]
    tailnet: str | None
    """The address on the household's tailnet while autodo is open there (WEB-006)."""
    certificate: Certificate
    version: Version
    logins: list[Login]


class InstallationHealth(Model):
    """This installation's checks, run afresh (HLT-012): asked apart, so the rest shows at once."""

    health: list[Health]
    """Checks that need you first."""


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


# ── Areas (CFG-033, SCP-002, SCP-003, SCP-010, SCP-011, SCP-013) ───────────────────────
class CharterView(Model):
    text: str
    by: str
    """What autodo calls whoever wrote it, or the actor when that was not a user."""
    at: datetime


TodoMode = Literal["clear", "every", "never"]


class AreaView(Model):
    id: int
    name: str
    stock: Stock
    default: bool
    charter: str
    """What the area is about now, empty when nothing was written."""
    items: int
    """How many things it holds; one that holds any cannot be removed (SCP-002)."""
    todos: TodoMode
    """``Todos from mail`` in it (MTR-016)."""
    earlier: list[CharterView]
    """Earlier versions of the charter, newest first (SCP-003.b)."""


class Areas(Model):
    areas: list[AreaView]
    """In name order."""
    next_stock: Stock
    """The paper a new area gets (SCP-010)."""


class NewArea(Model):
    name: str
    charter: str


class AreaChange(Model):
    name: str
    charter: str


class PaperChoice(Model):
    stock: Stock


class TodosChoice(Model):
    mode: TodoMode


# ── Your profile (CFG-032, USR-010, USR-011) ──────────────────────────────────────────
class PasskeyView(Model):
    id: str
    label: str
    host: str
    added: datetime
    last_used: datetime | None
    in_use: bool
    """Its host name is one autodo is opened at; if not, it shows with Remove (USR-010.g)."""


class PhoneView(Model):
    """A phone that may ask for news (USR-014)."""

    id: str
    name: str
    added: datetime
    last_asked: datetime | None
    """``None`` when it hasn't asked since autodo last started."""


class NewPhone(Model):
    name: str = Field(max_length=200)


class AddedPhone(Model):
    id: str
    key: str
    """What the phone asks for news with; shown this once (USR-014.a)."""


class Profile(Model):
    user: str
    called: str
    picture: bool
    passkeys: list[PasskeyView]
    passkey_here: bool
    """A passkey can be added on the address this page was opened at (USR-010.c)."""
    phones: list[PhoneView]


class PhoneCode(Model):
    """What Add a phone shows (USR-012): the code's text, or why there is none."""

    address: str | None
    fingerprint: str | None
    code: str | None
    """``autodo://connect?u=…`` for the autodo app; ``None`` when no phone can reach it."""


class PasskeyOptions(Model):
    """WebAuthn options in their JSON form, with the PRF extension (design ``passkey-login``)."""

    options: dict[str, Any]


class NewPasskey(Model):
    credential: dict[str, Any]
    """The browser's answer in its JSON form."""
    prf: str
    """The PRF output, base64url; the passkey is refused without one (USR-010.b)."""
    label: str


# ── Logbook (USR-015 to USR-018, CFG-049) ────────────────────────────────────────
LogbookKind = Literal["settings", "connections", "logins", "backups", "items"]


class LogbookQuery(Model):
    kind: LogbookKind | None = None
    before: date | None = None
    """The older days: those before this one."""


class LogbookLine(Model):
    """One line: the frontend writes the sentence from ``code``, ``count`` and ``facts``."""

    id: str
    at: datetime
    """In the user's time zone; the last time for what is counted per day (USR-016)."""
    actor: str
    """``user:<name>``, ``assistant``, ``job:<name>``, ``setup``, ``recovery`` or ``system``."""
    kind: LogbookKind
    code: str
    """What happened: an audit code such as ``todo.added``, ``backup.made`` or
    ``backup.failed``."""
    facts: dict[str, str]
    """Who, what and which, as the sentence names them."""
    count: int


class LogbookDay(Model):
    day: date
    lines: list[LogbookLine]


class LogbookDays(Model):
    days: list[LogbookDay]
    older: date | None
    """Pass as ``before`` for the older days; ``None`` at the first day (USR-017)."""


ENDPOINTS = [
    Endpoint("office.home", "GET", "/office", Home),
    Endpoint("office.logbook", "GET", "/office/logbook", LogbookDays, query=LogbookQuery),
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
    Endpoint("office.change_known", "POST", "/office/know/{item}", KnownItem, body=ChangeKnown),
    Endpoint(
        "office.same_as", "POST", "/office/know/subjects/{subject}/same", Undoable, body=SameAs
    ),
    Endpoint(
        "office.move_subject", "POST", "/office/know/subjects/{subject}/move", Undoable, body=MoveTo
    ),
    Endpoint("office.undo_subject_change", "POST", "/office/know/actions/{action}/undo", Done),
    Endpoint("office.not_same", "POST", "/office/know/subjects/{subject}/not-same", NotSame),
    Endpoint("office.id_papers", "GET", "/office/know/subjects/{subject}/papers", IdPapers),
    Endpoint(
        "office.paper_number",
        "GET",
        "/office/know/subjects/{subject}/papers/{paper}/number",
        PaperNumber,
    ),
    Endpoint(
        "office.change_paper",
        "POST",
        "/office/know/subjects/{subject}/papers/{paper}",
        Undoable,
        body=ChangePaper,
    ),
    Endpoint("office.warranty", "GET", "/office/know/subjects/{subject}/warranty", Warranties),
    Endpoint(
        "office.change_warranty",
        "POST",
        "/office/know/subjects/{subject}/warranty",
        Undoable,
        body=ChangeWarranty,
    ),
    Endpoint(
        "office.same_again",
        "POST",
        "/office/know/subjects/{subject}/not-same/undo",
        Done,
        body=SameAs,
    ),
    Endpoint("office.connections", "GET", "/office/connections", Connections, query=AreaQuery),
    Endpoint("office.presets", "GET", "/office/connections/presets", Presets),
    Endpoint("office.add_mailbox", "POST", "/office/connections/mailboxes", Added, body=NewMailbox),
    Endpoint("office.ai_models", "GET", "/office/connections/ai/models", AiModels),
    Endpoint("office.choose_model", "PUT", "/office/connections/ai/model", Done, body=Pick),
    Endpoint("office.choose_search", "PUT", "/office/connections/ai/search", Done, body=SearchPick),
    Endpoint("office.hide_names", "PUT", "/office/connections/ai/hide-names", Done, body=Switch),
    Endpoint("office.add_service", "POST", "/office/connections/ai", Added, body=NewService),
    Endpoint("office.bank_choices", "GET", "/office/connections/bank/banks", BankChoices),
    Endpoint("office.bank_setup", "POST", "/office/connections/bank/setup", BankSetup),
    Endpoint(
        "office.bank_app_id", "PUT", "/office/connections/bank/setup", BankSetup, body=BankAppId
    ),
    Endpoint(
        "office.bank_start", "POST", "/office/connections/bank/start", SignInStart, body=BankStart
    ),
    Endpoint(
        "office.bank_address",
        "POST",
        "/office/connections/bank/address",
        BankConnectionRow,
        body=BankAddress,
    ),
    Endpoint(
        "office.bank_key",
        "POST",
        "/office/connections/bank/key",
        BankConnectionRow,
        body=BankKey,
    ),
    Endpoint(
        "office.bank_areas",
        "PUT",
        "/office/connections/bank/{connection}/areas",
        BankConnectionRow,
        body=BankAreas,
    ),
    Endpoint(
        "office.bank_fetch",
        "POST",
        "/office/connections/bank/{connection}/fetch",
        BankConnectionRow,
    ),
    Endpoint("office.bank_remove", "DELETE", "/office/connections/bank/{connection}", Done),
    Endpoint("office.sign_in", "POST", "/office/connections/ai/openrouter", SignInStart),
    Endpoint(
        "office.sign_in_code",
        "POST",
        "/office/connections/ai/openrouter/code",
        Added,
        body=SignInCode,
    ),
    Endpoint("office.service", "GET", "/office/connections/ai/{service}", ServiceModels),
    Endpoint(
        "office.service_key",
        "PUT",
        "/office/connections/ai/{service}/key",
        Checked,
        body=ServiceKey,
    ),
    Endpoint("office.check_service", "POST", "/office/connections/ai/{service}/check", Checked),
    Endpoint(
        "office.price", "PUT", "/office/connections/ai/{service}/price", Done, body=PriceChange
    ),
    Endpoint(
        "office.mark_embedding",
        "PUT",
        "/office/connections/ai/{service}/embedding",
        Done,
        body=ModelMark,
    ),
    Endpoint("office.remove_service", "DELETE", "/office/connections/ai/{service}", Done),
    Endpoint("office.storage", "GET", "/office/connections/storage", CloudSignIn),
    Endpoint(
        "office.connect_storage", "POST", "/office/connections/storage", Done, body=CloudChoice
    ),
    Endpoint(
        "office.backup_target",
        "PUT",
        "/office/connections/storage/backup",
        Done,
        body=BackupChoice,
    ),
    Endpoint(
        "office.papers_place",
        "PUT",
        "/office/connections/storage/papers",
        Done,
        body=PapersChoice,
    ),
    Endpoint(
        "office.papers_folder",
        "PUT",
        "/office/connections/storage/{driver}/folder",
        Done,
        body=FolderName,
    ),
    Endpoint(
        "office.backup_folder",
        "PUT",
        "/office/connections/storage/{driver}/backup_folder",
        Done,
        body=FolderName,
    ),
    Endpoint("office.disconnect_storage", "DELETE", "/office/connections/storage/{driver}", Done),
    Endpoint("office.ask_lease", "POST", "/office/sharing/ask", Done),
    Endpoint("office.withdraw_ask", "DELETE", "/office/sharing/ask", Done),
    Endpoint("office.hand_over", "POST", "/office/sharing/hand_over", Done),
    Endpoint("office.take_over", "POST", "/office/sharing/take_over", Done, body=TakeOver),
    Endpoint("office.choose_version", "POST", "/office/sharing/choose", Done, body=VersionPick),
    Endpoint(
        "office.delete_set_aside",
        "POST",
        "/office/sharing/set_aside/delete",
        Done,
        body=VersionPick,
    ),
    Endpoint("office.other_data", "GET", "/office/sharing/other/{driver}", OtherDataList),
    Endpoint(
        "office.look_for_data",
        "POST",
        "/office/sharing/other/{driver}/look",
        OtherData,
        body=FolderName,
    ),
    Endpoint(
        "office.replace_data", "POST", "/office/sharing/other/{driver}", Done, body=Replacement
    ),
    Endpoint("office.connection", "GET", "/office/connections/{connection}", Editable),
    Endpoint(
        "office.change", "PUT", "/office/connections/{connection}", Checked, body=ConnectionChange
    ),
    Endpoint("office.check", "POST", "/office/connections/{connection}/check", Checked),
    Endpoint(
        "office.trust_certificate",
        "POST",
        "/office/connections/{connection}/certificate",
        Checked,
        body=CertificateTrust,
    ),
    Endpoint("office.tidy", "PUT", "/office/connections/{connection}/tidy", Done, body=TidyChange),
    Endpoint(
        "office.count_older",
        "POST",
        "/office/connections/{connection}/older/count",
        OlderCount,
        body=OlderAsk,
    ),
    Endpoint(
        "office.bring_in_older",
        "POST",
        "/office/connections/{connection}/older",
        Done,
        body=OlderConfirm,
    ),
    Endpoint("office.remove", "DELETE", "/office/connections/{connection}", Done),
    Endpoint("office.backup", "POST", "/office/connections/backup", Done),
    Endpoint(
        "office.tailscale_key", "PUT", "/office/connections/tailscale", Done, body=TailscaleKey
    ),
    Endpoint(
        "office.tailscale_paused",
        "PUT",
        "/office/connections/tailscale/paused",
        Done,
        body=FeedPause,
    ),
    Endpoint(
        "office.tailscale_tailnet",
        "PUT",
        "/office/connections/tailscale/tailnet",
        Done,
        body=TailnetSwitch,
    ),
    Endpoint("office.privacy", "GET", "/office/privacy", Privacy),
    Endpoint("office.record", "POST", "/office/privacy/recorder", Done),
    Endpoint("office.stop_recording", "DELETE", "/office/privacy/recorder", Done),
    Endpoint("office.recorded", "GET", "/office/privacy/calls/{call}", RecordedCallView),
    Endpoint("office.try_hiding", "GET", "/office/privacy/calls/{call}/hiding", HidingView),
    Endpoint("office.installation", "GET", "/office/installation", Installation),
    Endpoint("office.health", "GET", "/office/installation/health", InstallationHealth),
    Endpoint("office.check_release", "POST", "/office/installation/check", Version),
    Endpoint("office.release_check", "PUT", "/office/installation/check", Done, body=Switch),
    Endpoint("office.update", "PUT", "/office/installation/update", Done, body=Switch),
    Endpoint("office.rename", "PUT", "/office/installation/name", Done, body=Name),
    Endpoint("office.network", "PUT", "/office/installation/network", Done, body=Network),
    Endpoint("office.add_login", "POST", "/office/installation/logins", Done, body=NewLogin),
    Endpoint("office.password", "PUT", "/office/installation/logins/{name}", Done, body=Password),
    Endpoint("office.remove_login", "DELETE", "/office/installation/logins/{name}", Done),
    Endpoint("office.picture_of", "GET", "/office/installation/logins/{name}/picture", None),
    Endpoint("office.areas", "GET", "/office/areas", Areas),
    Endpoint("office.add_area", "POST", "/office/areas", AreaView, body=NewArea),
    Endpoint("office.change_area", "PUT", "/office/areas/{area}", Done, body=AreaChange),
    Endpoint("office.area_paper", "PUT", "/office/areas/{area}/paper", Done, body=PaperChoice),
    Endpoint("office.area_todos", "PUT", "/office/areas/{area}/todos", Done, body=TodosChoice),
    Endpoint("office.default_area", "PUT", "/office/areas/{area}/default", Done),
    Endpoint("office.remove_area", "DELETE", "/office/areas/{area}", Done),
    Endpoint("office.profile", "GET", "/office/profile", Profile),
    Endpoint("office.call_me", "PUT", "/office/profile/name", Done, body=Name),
    Endpoint("office.own_password", "PUT", "/office/profile/password", Done, body=Password),
    Endpoint("office.set_picture", "PUT", "/office/profile/picture", Done),
    Endpoint("office.remove_picture", "DELETE", "/office/profile/picture", Done),
    Endpoint("office.passkey_options", "POST", "/office/profile/passkeys/options", PasskeyOptions),
    Endpoint(
        "office.add_passkey",
        "POST",
        "/office/profile/passkeys",
        PasskeyView,
        body=NewPasskey,
    ),
    Endpoint("office.remove_passkey", "DELETE", "/office/profile/passkeys/{passkey}", Done),
    Endpoint("office.add_a_phone", "GET", "/office/profile/phone", PhoneCode),
    Endpoint("office.add_phone", "POST", "/office/profile/phones", AddedPhone, body=NewPhone),
    Endpoint("office.remove_phone", "DELETE", "/office/profile/phones/{phone}", Done),
    Endpoint("office.phone_code", "GET", "/office/profile/phone.svg", None),
]
