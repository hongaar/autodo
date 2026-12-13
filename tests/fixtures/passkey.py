"""A software passkey authenticator for tests (USR-010, USR-004.d): ES256, attestation ``none``,
user verification, and a PRF that is an HMAC of the salt under a per-credential secret.

It answers WebAuthn options in their JSON form, the way the app hands them to the browser, and
returns what the app sends back: the credential in its JSON form and the PRF output.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import struct
from dataclasses import dataclass, field
from typing import Any

import cbor2
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

UP, UV, AT = 0x01, 0x04, 0x40


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64url(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


@dataclass
class Credential:
    id: bytes
    key: ec.EllipticCurvePrivateKey
    rp_id: str
    user_handle: bytes
    secret: bytes
    count: int = 0


@dataclass
class Authenticator:
    prf: bool = True
    """Without PRF the authenticator gives no PRF output (USR-010.b)."""
    credentials: list[Credential] = field(default_factory=list[Credential])

    def _prf(self, cred: Credential, salt: str) -> str:
        if not self.prf:
            return ""
        return b64url(hmac.new(cred.secret, unb64url(salt), hashlib.sha256).digest())

    def create(self, options: dict[str, Any], origin: str) -> tuple[dict[str, Any], str]:
        """Answer ``navigator.credentials.create``: the credential and the PRF output."""
        rp_id = options["rp"]["id"]
        cred = Credential(
            id=secrets.token_bytes(16),
            key=ec.generate_private_key(ec.SECP256R1()),
            rp_id=rp_id,
            user_handle=unb64url(options["user"]["id"]),
            secret=secrets.token_bytes(32),
        )
        self.credentials.append(cred)
        numbers = cred.key.public_key().public_numbers()
        cose = {
            1: 2,
            3: -7,
            -1: 1,
            -2: numbers.x.to_bytes(32, "big"),
            -3: numbers.y.to_bytes(32, "big"),
        }
        attested = bytes(16) + struct.pack(">H", len(cred.id)) + cred.id + cbor2.dumps(cose)
        auth_data = (
            hashlib.sha256(rp_id.encode()).digest()
            + bytes([UP | UV | AT])
            + struct.pack(">I", 0)
            + attested
        )
        client = self._client("webauthn.create", options["challenge"], origin)
        attestation = cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": auth_data})
        credential = {
            "id": b64url(cred.id),
            "rawId": b64url(cred.id),
            "type": "public-key",
            "response": {
                "clientDataJSON": b64url(client),
                "attestationObject": b64url(attestation),
                "transports": ["internal"],
            },
            "clientExtensionResults": {},
            "authenticatorAttachment": "platform",
        }
        salt = options.get("extensions", {}).get("prf", {}).get("eval", {}).get("first", "")
        return credential, self._prf(cred, salt)

    def get(
        self, options: dict[str, Any], origin: str, which: int = 0
    ) -> tuple[dict[str, Any], str]:
        """Answer ``navigator.credentials.get`` with the ``which``-th passkey for the relying
        party: the assertion and the PRF output for its salt."""
        rp_id = options["rpId"]
        cred = [c for c in self.credentials if c.rp_id == rp_id][which]
        cred.count += 1
        auth_data = (
            hashlib.sha256(rp_id.encode()).digest()
            + bytes([UP | UV])
            + struct.pack(">I", cred.count)
        )
        client = self._client("webauthn.get", options["challenge"], origin)
        signature = cred.key.sign(
            auth_data + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256())
        )
        credential = {
            "id": b64url(cred.id),
            "rawId": b64url(cred.id),
            "type": "public-key",
            "response": {
                "clientDataJSON": b64url(client),
                "authenticatorData": b64url(auth_data),
                "signature": b64url(signature),
                "userHandle": b64url(cred.user_handle),
            },
            "clientExtensionResults": {},
            "authenticatorAttachment": "platform",
        }
        by_cred = options.get("extensions", {}).get("prf", {}).get("evalByCredential", {})
        salt = by_cred.get(b64url(cred.id), {}).get("first", "")
        return credential, self._prf(cred, salt) if salt else ""

    @staticmethod
    def _client(kind: str, challenge: str, origin: str) -> bytes:
        return json.dumps(
            {"type": kind, "challenge": challenge, "origin": origin, "crossOrigin": False}
        ).encode()
