"""WebAuthn ceremonies for passkeys (USR-010, ADR 0021), through Duo Labs' ``webauthn`` library.

This module builds the options a browser needs and checks what it sends back. It keeps no state:
challenges and slots live with the caller. The PRF extension, which the library does not model, is
added to the options here; its output never passes through this module.
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from typing import Any, cast

from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

RP_NAME = "autodo"
TIMEOUT_MS = 120_000


class Refused(Exception):
    """The browser's answer did not check out. The message names the reason, never a secret."""


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64url(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


@dataclass(frozen=True, slots=True)
class Registered:
    credential_id: bytes
    public_key: bytes
    sign_count: int


def creation_options(
    *,
    rp_id: str,
    user_handle: bytes,
    user_name: str,
    display_name: str,
    challenge: bytes,
    prf_salt: bytes,
    exclude: list[bytes],
) -> dict[str, Any]:
    """Options for ``navigator.credentials.create``: a discoverable credential with user
    verification, and the PRF extension evaluated with ``prf_salt``."""
    options = generate_registration_options(
        rp_id=rp_id,
        rp_name=RP_NAME,
        user_id=user_handle,
        user_name=user_name,
        user_display_name=display_name,
        challenge=challenge,
        timeout=TIMEOUT_MS,
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.REQUIRED,
            require_resident_key=True,
            user_verification=UserVerificationRequirement.REQUIRED,
        ),
        exclude_credentials=[PublicKeyCredentialDescriptor(id=c) for c in exclude],
    )
    found = cast(dict[str, Any], json.loads(options_to_json(options)))
    found["extensions"] = {"prf": {"eval": {"first": b64url(prf_salt)}}}
    return found


def request_options(*, rp_id: str, challenge: bytes, salts: dict[bytes, bytes]) -> dict[str, Any]:
    """Options for ``navigator.credentials.get`` with no allow list (the passkey carries the user),
    user verification required, and each credential's PRF salt."""
    options = generate_authentication_options(
        rp_id=rp_id,
        challenge=challenge,
        timeout=TIMEOUT_MS,
        user_verification=UserVerificationRequirement.REQUIRED,
    )
    found = cast(dict[str, Any], json.loads(options_to_json(options)))
    found["extensions"] = {
        "prf": {"evalByCredential": {b64url(c): {"first": b64url(s)} for c, s in salts.items()}}
    }
    return found


def credential_id(credential: dict[str, Any]) -> bytes:
    """The credential id the browser's answer names, before it is checked."""
    try:
        return unb64url(str(credential["rawId"]))
    except (KeyError, ValueError) as exc:
        raise Refused("malformed") from exc


def check_registration(
    credential: dict[str, Any], *, challenge: bytes, rp_id: str, origin: str
) -> Registered:
    try:
        found = verify_registration_response(
            credential=credential,
            expected_challenge=challenge,
            expected_rp_id=rp_id,
            expected_origin=origin,
            require_user_verification=True,
        )
    except (WebAuthnException, ValueError, KeyError, TypeError) as exc:
        raise Refused(type(exc).__name__) from None
    return Registered(found.credential_id, found.credential_public_key, found.sign_count)


def check_assertion(
    credential: dict[str, Any],
    *,
    challenge: bytes,
    rp_id: str,
    origin: str,
    public_key: bytes,
    sign_count: int,
) -> int:
    """Check a login's signature, challenge, origin and user verification; the new sign count."""
    try:
        found = verify_authentication_response(
            credential=credential,
            expected_challenge=challenge,
            expected_rp_id=rp_id,
            expected_origin=origin,
            credential_public_key=public_key,
            credential_current_sign_count=sign_count,
            require_user_verification=True,
        )
    except (WebAuthnException, ValueError, KeyError, TypeError) as exc:
        raise Refused(type(exc).__name__) from None
    return found.new_sign_count
