"""Provider presets for adding an AI model (UIX-009): shipped data, not user input.

A preset fills in the kind and the base address, so a user picks a service instead of typing an
address.
The connection rules (CON) still apply to what a preset fills in.
"""

from dataclasses import dataclass

from autodo.adapters.web.i18n import L
from autodo.core.hostservices import BRIDGE, LM_STUDIO, OLLAMA, HostService


@dataclass(frozen=True, slots=True)
class Preset:
    key: str
    title_text: L
    description_text: L
    kind: str = "openai_compatible"
    base_url: str = ""
    model_class: str = ""  # fixed for presets that run on this computer
    needs_key: bool = False
    model_hint_text: L | None = None
    service: HostService | None = None
    """A service on this computer: its host is found when the preset is chosen (CON-013)."""

    @property
    def title(self) -> str:
        return str(self.title_text)

    @property
    def description(self) -> str:
        return str(self.description_text)

    @property
    def model_hint(self) -> str:
        return str(self.model_hint_text) if self.model_hint_text is not None else ""

    def url_for(self, host: str) -> str:
        """The base address with ``host`` for a service on this computer."""
        port = self.service.port if self.service is not None else 80
        return f"http://{host}:{port}/v1"


OTHER = "other"

PRESETS: tuple[Preset, ...] = (
    Preset(
        "ollama",
        L("presets.ollama.title"),
        L("presets.ollama.description"),
        base_url="http://host.containers.internal:11434/v1",
        model_class="local",
        model_hint_text=L("presets.ollama.model_hint"),
        service=OLLAMA,
    ),
    Preset(
        "lmstudio",
        L("presets.lmstudio.title"),
        L("presets.lmstudio.description"),
        base_url="http://host.containers.internal:1234/v1",
        model_class="local",
        model_hint_text=L("presets.lmstudio.model_hint"),
        service=LM_STUDIO,
    ),
    Preset(
        "anthropic",
        L("presets.anthropic.title"),
        L("presets.anthropic.description"),
        kind="anthropic",
        base_url="https://api.anthropic.com",
        needs_key=True,
        model_hint_text=L("presets.anthropic.model_hint"),
    ),
    Preset(
        "openai",
        L("presets.openai.title"),
        L("presets.openai.description"),
        base_url="https://api.openai.com/v1",
        needs_key=True,
        model_hint_text=L("presets.openai.model_hint"),
    ),
    Preset(
        OTHER,
        L("presets.other.title"),
        L("presets.other.description"),
    ),
)

BY_KEY = {p.key: p for p in PRESETS}


# ── mail (CON-011) ───────────────────────────────────────────────────────────
@dataclass(frozen=True, slots=True)
class MailPreset:
    """Fills in the add-mailbox form only: nothing records which preset was used."""

    key: str
    title_text: L
    description_text: L
    host: str
    port: int
    security: str
    help_text: L
    label_mode: str = "keywords"
    label_prefix: str = ""
    completed_folder: str = "\\Archive"
    folder_prefix: str = ""
    """Mailbox action settings (CON-012); tidying itself stays off (CON-011.d)."""
    service: HostService | None = None
    """A service on this computer: its host is found when the preset is chosen (CON-013)."""
    missing_text: L | None = None
    """Help when the service doesn't answer on this computer (CON-011.e)."""

    @property
    def title(self) -> str:
        return str(self.title_text)

    @property
    def description(self) -> str:
        return str(self.description_text)

    @property
    def help(self) -> str:
        return str(self.help_text)

    @property
    def missing(self) -> str:
        return str(self.missing_text) if self.missing_text is not None else ""


MAIL_PRESETS: tuple[MailPreset, ...] = (
    MailPreset(
        "proton-bridge",
        L("presets.mail.proton.title"),
        L("presets.mail.proton.description"),
        "",
        BRIDGE.port,
        "starttls",
        L("presets.mail.proton.help"),
        "label mailboxes",
        "Labels/",
        "\\Archive",
        "Folders/",
        service=BRIDGE,
        missing_text=L("presets.mail.proton.missing"),
    ),
    MailPreset(
        "gmail",
        L("presets.mail.gmail.title"),
        L("presets.mail.gmail.description"),
        "imap.gmail.com",
        993,
        "tls",
        L("presets.mail.gmail.help"),
        "label mailboxes",
        "",
        "\\All",
        "",
    ),
    MailPreset(
        "other",
        L("presets.mail.other.title"),
        L("presets.mail.other.description"),
        "",
        993,
        "tls",
        L("presets.mail.other.help"),
    ),
)
MAIL_PRESET: dict[str, MailPreset] = {p.key: p for p in MAIL_PRESETS}
