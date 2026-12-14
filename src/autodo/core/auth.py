"""Names, passwords, lockout and session rules as pure functions (spec platform/users-and-audit)."""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Sequence
from datetime import datetime, timedelta

MIN_PASSWORD_LENGTH = 12
MAX_FAILURES = 5
FAILURE_WINDOW = timedelta(minutes=15)
LOCKOUT = timedelta(minutes=15)
SESSION_IDLE = timedelta(hours=12)
SESSION_ABSOLUTE = timedelta(days=7)
MAX_INSTANCE_NAME = 64
_USER_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")
_DNS_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")


class Rejected(ValueError):
    """A value that may not be used. The message is user-facing."""


def check_user_name(name: str) -> str:
    """Lowercase letters, digits and hyphens, starting with a letter or digit, 32 at most."""
    if not _USER_NAME.match(name):
        raise Rejected(
            f"invalid user name {name!r}: use 1-32 lowercase letters, digits or hyphens, "
            "starting with a letter or digit"
        )
    return name


def check_new_password(first: str, second: str) -> str:
    if first != second:
        raise Rejected("the two passwords do not match")
    if len(first) < MIN_PASSWORD_LENGTH:
        raise Rejected(f"the password must be at least {MIN_PASSWORD_LENGTH} characters long")
    return first


def check_instance_name(name: str) -> str:
    """1 to 64 printable characters (USR-008)."""
    cleaned = name.strip()
    if not cleaned:
        raise Rejected("the instance name may not be empty")
    if len(cleaned) > MAX_INSTANCE_NAME:
        raise Rejected(f"the instance name may be at most {MAX_INSTANCE_NAME} characters")
    if not cleaned.isprintable():
        raise Rejected("the instance name may contain printable characters only")
    return cleaned


def check_hostname(value: str) -> str:
    """A DNS name or an IP address, for the server certificate (CFG-013, CTR-004)."""
    cleaned = value.strip().lower()
    try:
        return str(ipaddress.ip_address(cleaned))
    except ValueError:
        pass
    labels = cleaned.rstrip(".").split(".")
    if not cleaned or len(cleaned) > 253 or not all(_DNS_LABEL.match(label) for label in labels):
        raise Rejected(f"{value!r} is neither a valid DNS name nor an IP address")
    return cleaned.rstrip(".")


def locked_until(failures: Sequence[datetime], now: datetime) -> datetime | None:
    """When five failures fell within 15 minutes, the end of the 15-minute lock; else ``None``."""
    recent = sorted(t for t in failures if now - t < FAILURE_WINDOW + LOCKOUT)
    for i in range(len(recent) - MAX_FAILURES + 1):
        window = recent[i : i + MAX_FAILURES]
        if window[-1] - window[0] < FAILURE_WINDOW:
            until = window[-1] + LOCKOUT
            if until > now:
                return until
    return None


def recent_failures(failures: Sequence[datetime], now: datetime) -> list[datetime]:
    """The failures that can still matter for a lock; older ones may be forgotten."""
    return [t for t in failures if now - t < FAILURE_WINDOW + LOCKOUT]


def session_is_valid(created_at: datetime, last_seen_at: datetime, now: datetime) -> bool:
    """12 hours idle or 7 days after login, whichever comes first (USR-005.c)."""
    return now - last_seen_at < SESSION_IDLE and now - created_at < SESSION_ABSOLUTE


def passkey_host(host: str, hostnames: Sequence[str]) -> str | None:
    """The relying party id for a page opened at ``host``, or ``None`` when it allows no passkey.

    A passkey needs a DNS name the certificate serves: ``localhost`` or a ``computer.hostnames``.
    An IP address never does (USR-010.c).
    """
    cleaned = host.strip().lower().rstrip(".")
    try:
        ipaddress.ip_address(cleaned.strip("[]"))
    except ValueError:
        pass
    else:
        return None
    if cleaned == "localhost" or cleaned in {h.lower() for h in hostnames}:
        return cleaned
    return None
