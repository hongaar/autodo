"""Passkeys (USR-010, USR-004, VLT-001, VLT-002): adding, listing, removing, and logging in.

A passkey is a discoverable WebAuthn credential for the host name the page was opened on. It only
counts when it gives a PRF output, because that output is what unwraps its slot in the vault header,
so a passkey unlocks the vault after a restart like a password does. Challenges are kept in memory
for five minutes and used once.
"""

from __future__ import annotations

import base64
import json
import logging
import secrets
import threading
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from autodo.adapters import webauthn
from autodo.core import android_app, auth
from autodo.core.vault import KEY_BYTES, PasskeySlot, passkey_salt, user_handle

if TYPE_CHECKING:
    from autodo.instance import Instance

log = logging.getLogger(__name__)

CHALLENGE_LIFE = timedelta(minutes=5)
LABEL_MAX = 64
ADD = "add"
LOGIN = "login"


class PasskeyRefused(Exception):
    """Adding a passkey was refused; the message is the API code (``no_prf``, ``no_host_name``…)."""


class PasskeyLoginFailed(Exception):
    """A passkey login failed. Every reason gets the same answer (USR-004.e)."""


@dataclass(frozen=True, slots=True)
class Challenge:
    purpose: str
    rp_id: str
    user: str | None
    until: datetime
    prf_salt: bytes = b""


@dataclass(frozen=True, slots=True)
class Passkey:
    id: str
    label: str
    host: str
    added: str
    last_used: str | None
    in_use: bool
    """Its host name is one autodo is opened at: ``localhost`` or one of ``computer.hostnames``."""


def _prf(text: str) -> bytes:
    try:
        found = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except ValueError:
        return b""
    return found


def _challenge_of(credential: dict[str, Any]) -> str:
    """The challenge a browser's answer signed, before anything is checked."""
    try:
        response = credential["response"]
        client = json.loads(webauthn.unb64url(str(response["clientDataJSON"])))
        return str(client["challenge"])
    except (KeyError, TypeError, ValueError) as exc:
        raise PasskeyLoginFailed from exc


def page_origin(credential: dict[str, Any], rp_id: str, fallback: str) -> str:
    """The origin the browser signed for, when it belongs to ``rp_id``; else ``fallback``.

    The browser only lets a page on ``rp_id`` use a passkey for it, and names that page in the
    client data. The request's own Host header can differ: a proxy in front of autodo, such as the
    frontend's dev server, presents its own. So the signed origin counts when its host name is
    ``rp_id``, over HTTPS, or over HTTP on ``localhost`` (a secure context in every browser), on
    any port. The autodo app signs for itself instead of for the page, so its own origin counts too;
    any other app's does not (WEB-008)."""
    try:
        response = credential["response"]
        client = json.loads(webauthn.unb64url(str(response["clientDataJSON"])))
        signed = str(client["origin"])
        found = urlsplit(signed)
        host = found.hostname
    except (KeyError, TypeError, ValueError):
        return fallback
    if signed in android_app.ORIGINS:
        return signed
    secure = found.scheme == "https" or (found.scheme == "http" and rp_id == "localhost")
    return f"{found.scheme}://{found.netloc}" if host == rp_id and secure else fallback


class PasskeyService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self._lock = threading.Lock()
        self._challenges: dict[str, Challenge] = {}

    # ── where a passkey can be used ─────────────────────────────────────────
    def rp_id(self, host: str) -> str | None:
        """The relying party id for a page at ``host``, or ``None`` (USR-010.c)."""
        return auth.passkey_host(host, self._names())

    def _names(self) -> tuple[str, ...]:
        """The host names autodo is opened at: ``computer.hostnames``, and its tailnet name while
        it is open on the tailnet (USR-010.h)."""
        settings = self.instance.settings
        tailnet = self.instance.calendar.published().tailnet_host if settings.tailnet else None
        return (*settings.hostnames, *((tailnet,) if tailnet else ()))

    def any_for(self, rp_id: str) -> bool:
        return any(p.host == rp_id for p in self.instance.vault.header().passkeys)

    def any_elsewhere(self, rp_id: str | None) -> bool:
        """Some passkey is for a host name other than ``rp_id`` (CFG-021.d)."""
        return any(p.host != rp_id for p in self.instance.vault.header().passkeys)

    def _issue(self, challenge: Challenge) -> bytes:
        raw = secrets.token_bytes(KEY_BYTES)
        now = self.instance.clock()
        with self._lock:
            self._challenges = {k: c for k, c in self._challenges.items() if c.until > now}
            self._challenges[webauthn.b64url(raw)] = challenge
        return raw

    def _take(self, key: str, purpose: str) -> tuple[bytes, Challenge] | None:
        with self._lock:
            found = self._challenges.pop(key, None)
        if found is None or found.purpose != purpose or found.until <= self.instance.clock():
            return None
        return webauthn.unb64url(key), found

    # ── adding (USR-010.a to USR-010.c) ─────────────────────────────────────
    def creation_options(self, user: str, host: str) -> dict[str, Any]:
        rp_id = self.rp_id(host)
        if rp_id is None:
            raise PasskeyRefused("no_host_name")
        header = self.instance.vault.header()
        salt = passkey_salt(header.vault_id)
        until = self.instance.clock() + CHALLENGE_LIFE
        challenge = self._issue(Challenge(ADD, rp_id, user, until, salt))
        return webauthn.creation_options(
            rp_id=rp_id,
            user_handle=user_handle(header.vault_id, user),
            user_name=user,
            display_name=self.instance.profile.name(user),
            challenge=challenge,
            prf_salt=salt,
            exclude=[p.credential_id for p in header.passkeys_of(user) if p.host == rp_id],
        )

    def add(
        self, user: str, origin: str, credential: dict[str, Any], prf: str, label: str
    ) -> Passkey:
        taken = self._take(_challenge_of_add(credential), ADD)
        if taken is None or taken[1].user != user:
            raise PasskeyRefused("expired")
        raw, challenge = taken
        output = _prf(prf)
        if len(output) != KEY_BYTES:
            raise PasskeyRefused("no_prf")
        try:
            made = webauthn.check_registration(
                credential,
                challenge=raw,
                rp_id=challenge.rp_id,
                origin=page_origin(credential, challenge.rp_id, origin),
            )
        except webauthn.Refused as exc:
            log.warning("a new passkey for %s was refused: %s", challenge.rp_id, exc)
            raise PasskeyRefused("refused") from None
        now = self.instance.clock().isoformat()
        slot = PasskeySlot(
            id=f"passkey-{secrets.token_hex(8)}",
            user=user,
            credential_id=made.credential_id,
            public_key=made.public_key,
            sign_count=made.sign_count,
            host=challenge.rp_id,
            label=(label.strip() or "Passkey")[:LABEL_MAX],
            added=now,
            last_used=None,
            prf_salt=challenge.prf_salt,
            nonce=b"",
            wrapped=b"",
        )
        stored = self.instance.vault.add_passkey(self.instance.keys, slot, output)
        self.instance.record(
            f"user:{user}", "passkey-added", "passkey.added", {"label": stored.label}, user
        )
        return self._view(stored, self._names())

    # ── listing and removing (USR-010.d, USR-010.g) ─────────────────────────
    def _view(self, slot: PasskeySlot, hostnames: Sequence[str]) -> Passkey:
        in_use = auth.passkey_host(slot.host, hostnames) is not None
        return Passkey(slot.id, slot.label, slot.host, slot.added, slot.last_used, in_use)

    def of(self, user: str) -> list[Passkey]:
        hostnames = self._names()
        return [self._view(p, hostnames) for p in self.instance.vault.header().passkeys_of(user)]

    def count(self, user: str) -> int:
        return len(self.instance.vault.header().passkeys_of(user))

    def remove(self, user: str, slot_id: str) -> None:
        found = next((p for p in self.of(user) if p.id == slot_id), None)
        if found is None or not self.instance.vault.remove_passkey(user, slot_id):
            raise PasskeyRefused("not_found")
        self.instance.record(
            f"user:{user}", "passkey-removed", "passkey.removed", {"label": found.label}, user
        )

    # ── logging in (USR-004.d, USR-004.e, VLT-002.d) ────────────────────────
    def request_options(self, host: str) -> dict[str, Any]:
        rp_id = self.rp_id(host)
        if rp_id is None:
            raise PasskeyRefused("no_host_name")
        salt = passkey_salt(self.instance.vault.header().vault_id)
        until = self.instance.clock() + CHALLENGE_LIFE
        challenge = self._issue(Challenge(LOGIN, rp_id, None, until))
        return webauthn.request_options(rp_id=rp_id, challenge=challenge, prf_salt=salt)

    def check_login(
        self, origin: str, credential: dict[str, Any], prf: str
    ) -> tuple[PasskeySlot, int, bytes]:
        """The slot that logged in, its new sign count and its PRF output; or
        :class:`PasskeyLoginFailed`. The caller unlocks and starts the session."""
        taken = self._take(_challenge_of(credential), LOGIN)
        if taken is None:
            raise PasskeyLoginFailed
        raw, challenge = taken
        try:
            slot = self.instance.vault.header().passkey(webauthn.credential_id(credential))
        except webauthn.Refused:
            raise PasskeyLoginFailed from None
        if slot is None or slot.host != challenge.rp_id:
            raise PasskeyLoginFailed
        try:
            count = webauthn.check_assertion(
                credential,
                challenge=raw,
                rp_id=challenge.rp_id,
                origin=page_origin(credential, challenge.rp_id, origin),
                public_key=slot.public_key,
                sign_count=slot.sign_count,
            )
        except webauthn.Refused as exc:
            log.warning("a passkey login on %s was refused: %s", challenge.rp_id, exc)
            raise PasskeyFailedFor(slot.user) from None
        return slot, count, _prf(prf)


class PasskeyFailedFor(PasskeyLoginFailed):
    """A failed login with a known passkey: it counts for its user's lockout (USR-004)."""

    def __init__(self, user: str) -> None:
        super().__init__(user)
        self.user = user


def _challenge_of_add(credential: dict[str, Any]) -> str:
    try:
        return _challenge_of(credential)
    except PasskeyLoginFailed:
        raise PasskeyRefused("refused") from None
