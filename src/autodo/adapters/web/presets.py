"""Presets for adding an AI service or a mailbox (CON-011, CON-013): shipped data, not user input.

A preset fills in the kind and the base address, so a user picks a service instead of typing an
address.
The connection rules (CON) still apply to what a preset fills in.
"""

from dataclasses import dataclass

from autodo.core.hostservices import BRIDGE, LM_STUDIO, OLLAMA, HostService
from autodo.core.mail.rules import TidyFields


@dataclass(frozen=True, slots=True)
class Preset:
    key: str
    title: str
    kind: str = "openai_compatible"
    base_url: str = ""
    service: HostService | None = None
    """A service on this computer: its host is found when it is added (CON-013)."""

    def url_for(self, host: str) -> str:
        """The base address with ``host`` for a service on this computer."""
        port = self.service.port if self.service is not None else 80
        return f"http://{host}:{port}/v1"


OTHER = "other"

PRESETS: tuple[Preset, ...] = (
    Preset("anthropic", "Anthropic", kind="anthropic", base_url="https://api.anthropic.com"),
    Preset("openai", "OpenAI", base_url="https://api.openai.com/v1"),
    Preset(
        "lm_studio",
        "LM Studio",
        base_url="http://host.containers.internal:1234/v1",
        service=LM_STUDIO,
    ),
    Preset(
        "ollama",
        "Ollama",
        base_url="http://host.containers.internal:11434/v1",
        service=OLLAMA,
    ),
)
"""The AI services added with a key or found on this computer (CON-018, CON-013)."""

BY_KEY = {p.key: p for p in PRESETS}


# ── mail (CON-011) ───────────────────────────────────────────────────────────
@dataclass(frozen=True, slots=True)
class MailPreset:
    """Fills in the add-mailbox form only: nothing records which preset was used."""

    key: str
    title: str
    host: str
    port: int
    security: str
    label_mode: str = "keywords"
    label_prefix: str = ""
    completed_folder: str = "\\Archive"
    folder_prefix: str = ""
    """Mailbox action settings (CON-012); tidying itself stays off (CON-011.d)."""
    service: HostService | None = None
    """A service on this computer: its host is found when the preset is chosen (CON-013)."""
    webmail: str = ""
    """Where its mail can be opened on the web (CON-016)."""

    def tidy(self) -> TidyFields:
        return TidyFields(
            self.label_mode, self.label_prefix, self.completed_folder, self.folder_prefix
        )


MAIL_PRESETS: tuple[MailPreset, ...] = (
    MailPreset(
        "proton-bridge",
        "Proton Bridge",
        "",
        BRIDGE.port,
        "starttls",
        "label mailboxes",
        "Labels/",
        "\\Archive",
        "Folders/",
        service=BRIDGE,
        webmail="proton",
    ),
    MailPreset(
        "gmail",
        "Gmail",
        "imap.gmail.com",
        993,
        "tls",
        "label mailboxes",
        "",
        "\\All",
        "",
        webmail="gmail",
    ),
    MailPreset(
        "other",
        "Other IMAP server",
        "",
        993,
        "tls",
    ),
)
MAIL_PRESET: dict[str, MailPreset] = {p.key: p for p in MAIL_PRESETS}
