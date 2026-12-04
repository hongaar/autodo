"""Provider presets for adding an AI model (UIX-009): shipped data, not user input.

A preset fills in the kind and the base address, so a user picks a service instead of typing an
address.
The connection rules (CON) still apply to what a preset fills in.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Preset:
    key: str
    title: str
    description: str
    kind: str = "openai_compatible"
    base_url: str = ""
    model_class: str = ""  # fixed for presets that run on this computer
    needs_key: bool = False
    model_hint: str = ""


OTHER = "other"

PRESETS: tuple[Preset, ...] = (
    Preset(
        "ollama",
        "Ollama on this computer",
        "Free and private: the AI runs on this computer. Install Ollama first.",
        base_url="http://host.containers.internal:11434/v1",
        model_class="local",
        model_hint="As Ollama lists it, for example llama3.2.",
    ),
    Preset(
        "lmstudio",
        "LM Studio on this computer",
        "Free and private: the AI runs on this computer. Start LM Studio's server first.",
        base_url="http://host.containers.internal:1234/v1",
        model_class="local",
        model_hint="As LM Studio lists it.",
    ),
    Preset(
        "anthropic",
        "Anthropic (Claude)",
        "Online AI. Needs an account and a key from Anthropic; you pay per use.",
        kind="anthropic",
        base_url="https://api.anthropic.com",
        needs_key=True,
        model_hint="As Anthropic's website lists it.",
    ),
    Preset(
        "openai",
        "OpenAI",
        "Online AI. Needs an account and a key from OpenAI; you pay per use.",
        base_url="https://api.openai.com/v1",
        needs_key=True,
        model_hint="As OpenAI's website lists it.",
    ),
    Preset(
        OTHER,
        "Another compatible service",
        "Any service or app that speaks the OpenAI or Anthropic protocol. You enter its address.",
    ),
)

BY_KEY = {p.key: p for p in PRESETS}


# ── mail (CON-011) ───────────────────────────────────────────────────────────
@dataclass(frozen=True, slots=True)
class MailPreset:
    """Fills in the add-mailbox form only: nothing records which preset was used."""

    key: str
    title: str
    description: str
    host: str
    port: int
    security: str
    help: str
    label_mode: str = "keywords"
    label_prefix: str = ""
    completed_folder: str = "\\Archive"
    folder_prefix: str = ""
    """Mailbox action settings (CON-012); tidying itself stays off (CON-011.d)."""


RUNBOOK = "https://github.com/hongaar/autodo/blob/main/docs/runbooks/mail.md"

MAIL_PRESETS: tuple[MailPreset, ...] = (
    MailPreset(
        "proton-bridge",
        "Proton Bridge",
        "Proton Mail through the Bridge app on this computer.",
        "127.0.0.1",
        1143,
        "starttls",
        "Use the password Bridge shows for this account, not your Proton password. Bridge only "
        "listens on this computer: see the mail runbook for reaching it from the container.",
        "label mailboxes",
        "Labels/",
        "\\Archive",
        "Folders/",
    ),
    MailPreset(
        "gmail",
        "Gmail",
        "A Google account, with an app password.",
        "imap.gmail.com",
        993,
        "tls",
        "Use an app password, not your Google password. App passwords need 2-Step Verification "
        "on the Google account.",
        "label mailboxes",
        "",
        "\\All",
        "",
    ),
    MailPreset(
        "other",
        "Other IMAP server",
        "Any mail server that offers IMAP with TLS.",
        "",
        993,
        "tls",
        "Your mail provider's help pages list the server's address and port.",
    ),
)
MAIL_PRESET: dict[str, MailPreset] = {p.key: p for p in MAIL_PRESETS}
