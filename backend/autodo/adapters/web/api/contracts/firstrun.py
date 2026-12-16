"""First run (screens.md 10, CFG-020 to CFG-030): setting up this computer, logging in, the
questions one per screen, and the first report."""

from __future__ import annotations

from typing import Any, Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model

Language = Literal["en", "nl"]
Question = Literal["you", "mail", "ai", "backup", "papers", "trust", "updates"]
"""The questions in their order; ``ai`` is asked only while no model is reachable (CFG-025)."""
Next = Literal["hello", "you", "mail", "ai", "backup", "papers", "trust", "updates", "report"]
Trust = Literal["ask_first", "when_sure", "whenever_can"]
CopyTo = Literal["nowhere", "drive", "this_computer"]
Weather = Literal["clear", "mostly_clear", "cloudy", "rain", "fog"]


# ── setting up this computer (CFG-020), before anyone is logged in ─────────────
SetupStep = Literal["token", "start", "machine", "user", "sheet", "cloud", "folder", "unlock"]


class Driver(Model):
    id: str
    label: str


class SignInPrompt(Model):
    """What to open and type while the provider waits for the user (STO-006)."""

    url: str
    code: str | None


class Sheet(Model):
    """The recovery sheet, shown once and never stored (VLT-006)."""

    groups: list[str]
    computer: str
    vault_id: str
    created: str


class Setup(Model):
    step: SetupStep
    existing: bool
    computer: str
    language: Language
    user: str
    drivers: list[Driver]
    pending: SignInPrompt | None
    pending_driver: str | None
    vaults: list[str]
    by_path: bool
    """The chosen service finds data outside ``autodo/`` only by its folder's path (STO-024)."""
    sheet: Sheet | None


class Token(Model):
    token: str


class Start(Model):
    existing: bool


class Machine(Model):
    computer: str
    language: Language


class NewUser(Model):
    user: str
    password: str
    password2: str


class LastGroup(Model):
    last_group: str


class DriverChoice(Model):
    driver: str


class VaultChoice(Model):
    vault: str


class VaultFolder(Model):
    """The folder of existing data, from the top of the service (STO-024)."""

    folder: str


class Unlock(Model):
    user: str
    password: str = ""
    recovery_key: str = ""
    new_password: str = ""
    new_password2: str = ""
    take_over: bool = False


class Where(Model):
    """Where the browser goes next, an address of the app."""

    to: str


# ── logging in (CFG-021) ─────────────────────────────────────────────────────
class Login(Model):
    user: str
    password: str
    next: str = ""


class PasskeyPossible(Model):
    """Whether the login screen opens on a passkey (CFG-021)."""

    possible: bool
    """The page's host name is one a passkey can be for: not an IP address."""
    any: bool
    """Some user has a passkey for this host name."""
    elsewhere: bool
    """Some passkey is for another host name only, as after a move to a new address (CFG-021.d)."""


class LoginOptions(Model):
    """WebAuthn request options in their JSON form, with PRF per passkey (USR-004.d)."""

    options: dict[str, Any]


class PasskeyLogin(Model):
    credential: dict[str, Any]
    prf: str
    next: str = ""


class Recovery(Model):
    recovery_key: str
    user: str
    password: str
    password2: str


# ── First run (CFG-022 to CFG-030) ───────────────────────────────────────────
class Mailbox(Model):
    address: str
    connected: bool
    certificate: str | None = None
    """The fingerprint of a certificate the server showed, not trusted yet (CON-009)."""


class MailCertificate(Model):
    fingerprint: str


class ModelAnswer(Model):
    name: str
    connected: bool


class Backup(Model):
    driver: str
    label: str
    account: str | None


class State(Model):
    for_you: bool
    """Whether First run is for the user asking: the one who set up a fresh instance."""
    done: bool
    questions: list[Question]
    answered: list[Question]
    skipped: list[Question]
    next: Next
    name: str | None
    language: Language
    mailbox: Mailbox | None
    model: ModelAnswer | None
    model_reachable: bool
    backup: Backup | None
    backup_pending: SignInPrompt | None
    drivers: list[Driver]
    papers: CopyTo
    papers_folder: str | None
    """The host path of the folder mounted at ``/papers``, or ``None`` when none is (ARC-014)."""
    trust: Trust
    updates: bool | None
    updates_host: str


class You(Model):
    name: str


class MailPreset(Model):
    key: str
    host: str
    port: int


class MailChoice(Model):
    preset: Literal["gmail", "proton-bridge", "other"]
    address: str
    password: str
    host: str = ""
    port: int | None = None


class MailPresets(Model):
    presets: list[MailPreset]


class Runtime(Model):
    """A model runtime found on this computer (CON-013), or none."""

    url: str | None
    label: str | None
    """The service to connect it as, with ``office.add_service``."""
    service: Literal["lm_studio", "ollama"] | None = None


class ModelChoice(Model):
    """A model of an AI service connected from Connections' endpoints (CFG-025)."""

    service: str
    model: str = ""


class BackupChoice(Model):
    driver: str


class PapersChoice(Model):
    copy_to: CopyTo
    confirm: bool = False
    """The user saw that the copy is not encrypted (ARC-016)."""


class TrustChoice(Model):
    trust: Trust


class UpdatesChoice(Model):
    check: bool


class Report(Model):
    started: bool
    finished: bool
    mailbox: bool
    read: int
    filed: int
    put_away: int
    need_you: int
    weather: Weather


ENDPOINTS = [
    Endpoint("firstrun.setup", "GET", "/firstrun/setup", Setup),
    Endpoint("firstrun.setup_token", "POST", "/firstrun/setup/token", Done, body=Token),
    Endpoint("firstrun.setup_start", "POST", "/firstrun/setup/start", Done, body=Start),
    Endpoint("firstrun.setup_back", "POST", "/firstrun/setup/back", Done),
    Endpoint("firstrun.setup_machine", "PUT", "/firstrun/setup/machine", Done, body=Machine),
    Endpoint("firstrun.setup_user", "PUT", "/firstrun/setup/user", Done, body=NewUser),
    Endpoint("firstrun.setup_confirm", "POST", "/firstrun/setup/confirm", Where, body=LastGroup),
    Endpoint("firstrun.setup_cloud", "POST", "/firstrun/setup/cloud", Done, body=DriverChoice),
    Endpoint("firstrun.setup_vault", "PUT", "/firstrun/setup/vault", Done, body=VaultChoice),
    Endpoint(
        "firstrun.setup_vault_folder", "PUT", "/firstrun/setup/vault_folder", Done, body=VaultFolder
    ),
    Endpoint("firstrun.setup_unlock", "POST", "/firstrun/setup/unlock", Where, body=Unlock),
    Endpoint("firstrun.login", "POST", "/firstrun/login", Where, body=Login),
    Endpoint("firstrun.passkey_possible", "GET", "/firstrun/passkey/possible", PasskeyPossible),
    Endpoint("firstrun.passkey_options", "POST", "/firstrun/passkey/options", LoginOptions),
    Endpoint("firstrun.passkey", "POST", "/firstrun/passkey", Where, body=PasskeyLogin),
    Endpoint("firstrun.recover", "POST", "/firstrun/recovery", Done, body=Recovery),
    Endpoint("firstrun.state", "GET", "/firstrun", State),
    Endpoint("firstrun.you", "PUT", "/firstrun/you", Done, body=You),
    Endpoint("firstrun.presets", "GET", "/firstrun/mail", MailPresets),
    Endpoint(
        "firstrun.mail_certificate",
        "POST",
        "/firstrun/mail/certificate",
        Done,
        body=MailCertificate,
    ),
    Endpoint("firstrun.mail", "POST", "/firstrun/mail", Done, body=MailChoice),
    Endpoint("firstrun.runtime", "GET", "/firstrun/model", Runtime),
    Endpoint("firstrun.model", "POST", "/firstrun/model", Done, body=ModelChoice),
    Endpoint("firstrun.backup", "POST", "/firstrun/backup", Done, body=BackupChoice),
    Endpoint("firstrun.papers", "PUT", "/firstrun/papers", Done, body=PapersChoice),
    Endpoint("firstrun.trust", "PUT", "/firstrun/trust", Done, body=TrustChoice),
    Endpoint("firstrun.updates", "PUT", "/firstrun/updates", Done, body=UpdatesChoice),
    Endpoint("firstrun.skip", "POST", "/firstrun/{question}/skip", Done),
    Endpoint("firstrun.start_report", "POST", "/firstrun/report", Done),
    Endpoint("firstrun.report", "GET", "/firstrun/report", Report),
]
