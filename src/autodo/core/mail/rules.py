"""The sweep's rules, free of any protocol or store (MIN-002, MIN-004, MIN-005, MIN-011, MIN-012).

Which mailboxes a connection sweeps, what a message's stable id is, and how a connection's
settings are checked. Behaviour comes only from what a server advertises, never from provider
names (mail-source design 1).
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass

from autodo.ports.mail import Mailbox, Security

INBOX = "INBOX"
SENT_ATTRIBUTE = "\\Sent"
SWEEP_SETTING = "mail.sweep_minutes"
SWEEP_DEFAULT, SWEEP_MIN, SWEEP_MAX = 15, 5, 1440
BACKFILL_MIN, BACKFILL_MAX = 1, 365
BEHIND_HOURS = 2
_HOST = re.compile(
    r"^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$"
)


WEBMAILS = ("", "proton", "gmail")
"""The web mail a mailbox can name: none, Proton Mail or Gmail (CON-016)."""


class Rejected(Exception):
    """A setting a user entered can't be used. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class ConnectionFields:
    name: str
    host: str
    port: int
    security: Security
    user: str
    scope_id: int
    sweep_sent: bool
    webmail: str = ""
    """Where its mail can be opened on the web (CON-016): one of :data:`WEBMAILS`."""


@dataclass(frozen=True, slots=True)
class TidyFields:
    """Mailbox action settings (CON-012); presets fill them in (CON-011)."""

    label_mode: str = "keywords"
    label_prefix: str = ""
    completed_folder: str = "\\Archive"
    folder_prefix: str = ""
    noise_folder: str = "Noise"


LABEL_MODES = ("keywords", "label mailboxes", "off")
SPECIAL_USE = ("\\Archive", "\\All")


def check_tidy(
    label_mode: str, label_prefix: str, completed_folder: str, folder_prefix: str, noise: str
) -> TidyFields:
    if label_mode not in LABEL_MODES:
        raise Rejected("choose how labels are kept: keywords, label mailboxes or off")
    completed = completed_folder.strip()
    if not completed:
        raise Rejected("enter the completed folder, for example \\Archive or Archive")
    noise = noise.strip()
    if not noise:
        raise Rejected("enter a name for the noise folder, for example Noise")
    for value in (label_prefix, completed, folder_prefix, noise):
        if any(ch in value for ch in '*%"\r\n') or (
            value.startswith("\\") and value not in SPECIAL_USE
        ):
            raise Rejected(f"{value} can't be used as a mailbox name")
    return TidyFields(label_mode, label_prefix.strip(), completed, folder_prefix.strip(), noise)


def completed_mailbox(mailboxes: list[Mailbox], completed: str) -> str | None:
    """The completed folder by attribute (``\\Archive``, ``\\All``) or by name (CON-012)."""
    for box in mailboxes:
        if box.has("\\Noselect"):
            continue
        if completed in SPECIAL_USE and box.has(completed):
            return box.name
        if box.name == completed:
            return box.name
    return None


def sent_mailbox(mailboxes: list[Mailbox]) -> str | None:
    """The mailbox marked ``\\Sent``, else the one named ``Sent`` (MIN-011)."""
    for box in mailboxes:
        if box.has(SENT_ATTRIBUTE) and not box.has("\\Noselect"):
            return box.name
    for box in mailboxes:
        if box.name == "Sent" and not box.has("\\Noselect"):
            return box.name
    return None


def swept(mailboxes: list[Mailbox], sweep_sent: bool) -> list[str]:
    """``INBOX`` and, when enabled, the sent mailbox; never any other (MIN-011)."""
    names = [INBOX]
    sent = sent_mailbox(mailboxes) if sweep_sent else None
    if sent is not None and sent.upper() != INBOX:
        names.append(sent)
    return names


def stable_id(email_id: str | None, message_id: str | None, sha256: str | None) -> str | None:
    """``EMAILID`` when the server offers one, else Message-ID, else sha256 (MIN-012)."""
    if email_id:
        return f"emailid:{email_id}"
    if message_id:
        return f"message-id:{message_id}"
    if sha256:
        return f"sha256:{sha256}"
    return None


def check_host(host: str) -> str:
    host = host.strip()
    if not host:
        raise Rejected("enter the mail server's address, for example 127.0.0.1 or imap.example.com")
    if "/" in host or (":" in host and not _is_ip(host)) or " " in host:
        raise Rejected("enter only the server's name or address, without imaps:// or a path")
    if not (_is_ip(host) or _HOST.match(host)):
        raise Rejected(f"{host} is not a valid server name")
    return host.lower()


def _is_ip(text: str) -> bool:
    try:
        ipaddress.ip_address(text)
    except ValueError:
        return False
    return True


def check_port(text: str) -> int:
    try:
        port = int(text.strip())
    except ValueError:
        raise Rejected("enter a port number from 1 to 65535, for example 993") from None
    if not 1 <= port <= 65535:
        raise Rejected("enter a port number from 1 to 65535, for example 993")
    return port


def check_connection(
    name: str,
    host: str,
    port: str,
    security: str,
    user: str,
    scope_id: str,
    sweep_sent: bool,
    webmail: str = "",
) -> ConnectionFields:
    name = " ".join(name.split())
    if not name:
        raise Rejected("enter a name for this mailbox")
    if len(name) > 80:
        raise Rejected("keep the name under 80 characters")
    checked_host = check_host(host)
    checked_port = check_port(port)
    try:
        sec = Security(security)
    except ValueError:
        raise Rejected("choose STARTTLS or TLS") from None
    user = user.strip()
    if not user:
        raise Rejected("enter the user name the server expects, often your mail address")
    try:
        scope = int(scope_id)
    except ValueError:
        raise Rejected("choose the area new mail goes to") from None
    if webmail not in WEBMAILS:
        raise Rejected("choose Proton Mail, Gmail or no web mail")
    return ConnectionFields(name, checked_host, checked_port, sec, user, scope, sweep_sent, webmail)


def check_interval(text: str) -> int:
    try:
        minutes = int(text.strip())
    except ValueError:
        raise Rejected(f"enter a number of minutes from {SWEEP_MIN} to {SWEEP_MAX}") from None
    if not SWEEP_MIN <= minutes <= SWEEP_MAX:
        raise Rejected(f"enter a number of minutes from {SWEEP_MIN} to {SWEEP_MAX}")
    return minutes


def check_days(text: str) -> int:
    try:
        days = int(text.strip())
    except ValueError:
        raise Rejected(f"enter a number of days from {BACKFILL_MIN} to {BACKFILL_MAX}") from None
    if not BACKFILL_MIN <= days <= BACKFILL_MAX:
        raise Rejected(f"enter a number of days from {BACKFILL_MIN} to {BACKFILL_MAX}")
    return days


def size_text(size: int) -> str:
    if size < 1024 * 1024:
        return f"{max(1, round(size / 1024))} KB" if size else "0 KB"
    mb = size / (1024 * 1024)
    text = f"{mb:.0f}" if mb >= 10 else f"{mb:.1f}".removesuffix(".0")
    return f"{text} MB"
