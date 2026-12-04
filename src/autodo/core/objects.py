"""The encrypted raw object store (spec ING-009, VLT-003, design D6).

Content is addressed by its sha256. It is stored as ``objects/<hh>/<hmac>``, where the name is
the HMAC of that sha256 under the vault's ``names`` key, so a name reveals neither the content
nor its hash. Each object is AES-256-GCM under the ``objects`` key with a fresh nonce, and the
name is the associated data, so a ciphertext moved to another name fails to decrypt.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from autodo.core.vault import Keys
from autodo.ports.storage import ObjectMissing, StorageBackend

PREFIX = "objects/"
NONCE_BYTES = 12
FORMAT = b"AJO1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class ObjectIntegrityError(Exception):
    """A stored object is missing, altered or swapped (ING-009.d, VLT-003.c)."""

    def __init__(self, sha256: str, reason: str) -> None:
        self.sha256 = sha256
        super().__init__(f"object {sha256} failed its integrity check: {reason}")


def object_name(keys: Keys, sha256: str) -> str:
    digest = hmac.new(keys.names, sha256.encode(), hashlib.sha256).hexdigest()
    return f"{PREFIX}{digest[:2]}/{digest}"


def encrypt(keys: Keys, name: str, content: bytes) -> bytes:
    nonce = secrets.token_bytes(NONCE_BYTES)
    return FORMAT + nonce + AESGCM(keys.objects).encrypt(nonce, content, name.encode())


def decrypt(keys: Keys, name: str, blob: bytes) -> bytes:
    """Decrypt an object stored under ``name``; raise :class:`InvalidTag` on any tampering."""
    if not blob.startswith(FORMAT) or len(blob) < len(FORMAT) + NONCE_BYTES:
        raise InvalidTag
    nonce = blob[len(FORMAT) : len(FORMAT) + NONCE_BYTES]
    return AESGCM(keys.objects).decrypt(nonce, blob[len(FORMAT) + NONCE_BYTES :], name.encode())


class ObjectStore:
    def __init__(self, backend: StorageBackend, keys: Keys) -> None:
        self.backend = backend
        self.keys = keys

    def put(self, content: bytes) -> str:
        """Store ``content`` once and return its sha256 (ING-009.a, ING-009.b)."""
        sha256 = hashlib.sha256(content).hexdigest()
        name = object_name(self.keys, sha256)
        if self.backend.stat(name) is None:
            self.backend.put(name, encrypt(self.keys, name, content))
        return sha256

    def get(self, sha256: str) -> bytes:
        """The content stored for ``sha256``, re-checked on every read (ING-009.d)."""
        if not _SHA256.match(sha256):
            raise ValueError(f"not a sha256: {sha256!r}")
        name = object_name(self.keys, sha256)
        try:
            blob = self.backend.get(name)
        except ObjectMissing:
            raise ObjectIntegrityError(sha256, "it is missing") from None
        try:
            content = decrypt(self.keys, name, blob)
        except InvalidTag:
            raise ObjectIntegrityError(sha256, "it does not decrypt") from None
        if hashlib.sha256(content).hexdigest() != sha256:
            raise ObjectIntegrityError(sha256, "its content does not match")
        return content

    def contents(self) -> dict[str, str]:
        """Every stored object's name mapped to the sha256 of its content (BAK-002)."""
        result: dict[str, str] = {}
        for name in self.backend.list(PREFIX):
            try:
                content = decrypt(self.keys, name, self.backend.get(name))
            except InvalidTag:
                raise ObjectIntegrityError(name, "it does not decrypt") from None
            result[name] = hashlib.sha256(content).hexdigest()
        return result
