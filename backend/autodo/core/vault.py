"""The app vault (spec platform/vault, ADR 0006, design D2).

One random data key encrypts everything at rest through purpose keys derived with HKDF. The
vault header holds the data key wrapped once per user (under their password) and once under the
recovery key, each with AES-256-GCM under an argon2id-derived key, and once per passkey under a key
derived with HKDF from that passkey's PRF output (USR-010). The header never holds a plaintext key,
password, password hash or PRF output. Header reads and writes go through the storage port.
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import hmac
import json
import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import cast

from argon2.low_level import Type, hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from autodo.core import redaction
from autodo.ports.storage import ObjectMissing, StorageBackend

HEADER_NAME = "vault/header.json"
HEADER_VERSION = 1
KEY_BYTES = 32
SALT_BYTES = 16
NONCE_BYTES = 12
RECOVERY_SLOT = "recovery"
RECOVERY_GROUP = 4
PURPOSES = ("db", "objects", "names", "cloud")
_CROCKFORD_ENCODE = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", "ABCDEFGHJKMNPQRSTVWXYZ0123456789"
)
_CROCKFORD_DECODE = str.maketrans(
    "ABCDEFGHJKMNPQRSTVWXYZ0123456789", "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
)


class VaultError(Exception):
    """A vault operation failed. The message is user-facing and holds no secret."""


class WrongSecret(VaultError):
    def __init__(self) -> None:
        super().__init__("the password or recovery key is not right")


class NoVault(VaultError):
    def __init__(self) -> None:
        super().__init__("this storage backend holds no vault")


@dataclass(frozen=True, slots=True)
class KdfParams:
    time_cost: int = 3
    memory_kib: int = 65536
    parallelism: int = 4

    def derive(self, secret: bytes, salt: bytes) -> bytes:
        return hash_secret_raw(
            secret,
            salt,
            time_cost=self.time_cost,
            memory_cost=self.memory_kib,
            parallelism=self.parallelism,
            hash_len=KEY_BYTES,
            type=Type.ID,
        )


DEFAULT_KDF = KdfParams()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


@dataclass(frozen=True, slots=True)
class Slot:
    id: str
    user: str | None
    """The user name for a user slot; ``None`` for the recovery slot."""
    salt: bytes
    kdf: KdfParams
    nonce: bytes
    wrapped: bytes

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "user": self.user,
            "salt": _b64(self.salt),
            "kdf": {
                "type": "argon2id",
                "time_cost": self.kdf.time_cost,
                "memory_kib": self.kdf.memory_kib,
                "parallelism": self.kdf.parallelism,
            },
            "nonce": _b64(self.nonce),
            "wrapped": _b64(self.wrapped),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> Slot:
        kdf = cast(dict[str, object], data["kdf"])
        user = data.get("user")
        return cls(
            id=str(data["id"]),
            user=None if user is None else str(user),
            salt=_unb64(str(data["salt"])),
            kdf=KdfParams(
                int(cast(int, kdf["time_cost"])),
                int(cast(int, kdf["memory_kib"])),
                int(cast(int, kdf["parallelism"])),
            ),
            nonce=_unb64(str(data["nonce"])),
            wrapped=_unb64(str(data["wrapped"])),
        )


@dataclass(frozen=True, slots=True)
class PasskeySlot:
    """A passkey of a user (USR-010): its public part, and the data key wrapped by its PRF."""

    id: str
    user: str
    credential_id: bytes
    public_key: bytes
    """The credential's COSE public key; not secret."""
    sign_count: int
    host: str
    """The relying party id: the host name the passkey was made for."""
    label: str
    added: str
    last_used: str | None
    prf_salt: bytes
    nonce: bytes
    wrapped: bytes

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "user": self.user,
            "credential_id": _b64(self.credential_id),
            "public_key": _b64(self.public_key),
            "sign_count": self.sign_count,
            "host": self.host,
            "label": self.label,
            "added": self.added,
            "last_used": self.last_used,
            "prf_salt": _b64(self.prf_salt),
            "nonce": _b64(self.nonce),
            "wrapped": _b64(self.wrapped),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> PasskeySlot:
        last = data.get("last_used")
        return cls(
            id=str(data["id"]),
            user=str(data["user"]),
            credential_id=_unb64(str(data["credential_id"])),
            public_key=_unb64(str(data["public_key"])),
            sign_count=int(cast(int, data["sign_count"])),
            host=str(data["host"]),
            label=str(data["label"]),
            added=str(data["added"]),
            last_used=None if last is None else str(last),
            prf_salt=_unb64(str(data["prf_salt"])),
            nonce=_unb64(str(data["nonce"])),
            wrapped=_unb64(str(data["wrapped"])),
        )


@dataclass(frozen=True, slots=True)
class Header:
    vault_id: str
    slots: tuple[Slot, ...]
    version: int = HEADER_VERSION
    passkeys: tuple[PasskeySlot, ...] = ()

    def to_bytes(self) -> bytes:
        body = {
            "version": self.version,
            "vault_id": self.vault_id,
            "slots": [s.to_dict() for s in self.slots],
            "passkeys": [p.to_dict() for p in self.passkeys],
        }
        return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()

    @classmethod
    def from_bytes(cls, data: bytes) -> Header:
        try:
            body = cast(dict[str, object], json.loads(data))
            slots = tuple(
                Slot.from_dict(cast(dict[str, object], s))
                for s in cast(list[object], body["slots"])
            )
            passkeys = tuple(
                PasskeySlot.from_dict(cast(dict[str, object], p))
                for p in cast(list[object], body.get("passkeys", []))
            )
            return cls(str(body["vault_id"]), slots, int(cast(int, body["version"])), passkeys)
        except (ValueError, KeyError, TypeError) as exc:
            raise VaultError(f"the vault header is damaged: {type(exc).__name__}") from None

    def unlocks_like(self, other: Header) -> bool:
        """Whether both hold the same vault, key slots and passkeys. The notes of a passkey's use
        (CFG-032), which also move its slot, don't count: every login writes them, and the cloud
        copy gets them a little later (HLT-008.c)."""

        def core(header: Header) -> Header:
            unused = (replace(p, sign_count=0, last_used=None) for p in header.passkeys)
            return replace(
                header,
                slots=tuple(sorted(header.slots, key=lambda s: s.id)),
                passkeys=tuple(sorted(unused, key=lambda p: p.id)),
            )

        return core(self) == core(other)

    def passkey(self, credential_id: bytes) -> PasskeySlot | None:
        return next((p for p in self.passkeys if p.credential_id == credential_id), None)

    def passkeys_of(self, user: str) -> tuple[PasskeySlot, ...]:
        return tuple(p for p in self.passkeys if p.user == user)

    def with_passkey(self, slot: PasskeySlot) -> Header:
        return replace(self, passkeys=(*(p for p in self.passkeys if p.id != slot.id), slot))

    def without_passkey(self, slot_id: str) -> Header:
        return replace(self, passkeys=tuple(p for p in self.passkeys if p.id != slot_id))

    def user_slot(self, name: str) -> Slot | None:
        return next((s for s in self.slots if s.user == name), None)

    @property
    def recovery_slot(self) -> Slot | None:
        return next((s for s in self.slots if s.id == RECOVERY_SLOT), None)

    @property
    def users(self) -> tuple[str, ...]:
        return tuple(s.user for s in self.slots if s.user is not None)

    def without(self, slot_id: str) -> Header:
        return replace(self, slots=tuple(s for s in self.slots if s.id != slot_id))

    def with_slot(self, slot: Slot) -> Header:
        return replace(self, slots=(*self.without(slot.id).slots, slot))


def _aad(vault_id: str, slot_id: str) -> bytes:
    return f"autodo-vault/{vault_id}/{slot_id}".encode()


def wrap(vault_id: str, slot_id: str, user: str | None, secret: bytes, data_key: bytes,
         kdf: KdfParams) -> Slot:  # fmt: skip
    """Wrap ``data_key`` under a key derived from ``secret``, bound to vault and slot (VLT-001)."""
    salt = secrets.token_bytes(SALT_BYTES)
    nonce = secrets.token_bytes(NONCE_BYTES)
    kek = kdf.derive(secret, salt)
    wrapped = AESGCM(kek).encrypt(nonce, data_key, _aad(vault_id, slot_id))
    return Slot(slot_id, user, salt, kdf, nonce, wrapped)


def unwrap(vault_id: str, slot: Slot, secret: bytes) -> bytes:
    """The data key from ``slot``, or :class:`WrongSecret` (VLT-001.b, VLT-001.c)."""
    kek = slot.kdf.derive(secret, slot.salt)
    try:
        return AESGCM(kek).decrypt(slot.nonce, slot.wrapped, _aad(vault_id, slot.id))
    except InvalidTag:
        raise WrongSecret from None


def passkey_salt(vault_id: str) -> bytes:
    """The PRF salt every passkey of this vault is asked with. A login lets the browser pick the
    passkey, and PRF takes one salt then (``evalByCredential`` needs an allow list); each passkey's
    own secret still makes its output its own."""
    return hashlib.sha256(b"autodo passkey prf salt " + vault_id.encode()).digest()


def passkey_kek(vault_id: str, slot_id: str, prf_output: bytes) -> bytes:
    """The key that wraps a passkey slot, from that passkey's PRF output (VLT-001)."""
    if len(prf_output) != KEY_BYTES:
        raise WrongSecret
    return HKDF(
        algorithm=hashes.SHA256(),
        length=KEY_BYTES,
        salt=vault_id.encode(),
        info=f"autodo passkey slot {slot_id}".encode(),
    ).derive(prf_output)


def wrap_passkey(
    vault_id: str, slot: PasskeySlot, prf_output: bytes, data_key: bytes
) -> PasskeySlot:
    """``slot`` with ``data_key`` wrapped under its PRF output, bound to vault and slot."""
    nonce = secrets.token_bytes(NONCE_BYTES)
    kek = passkey_kek(vault_id, slot.id, prf_output)
    wrapped = AESGCM(kek).encrypt(nonce, data_key, _aad(vault_id, slot.id))
    return replace(slot, nonce=nonce, wrapped=wrapped)


def unwrap_passkey(vault_id: str, slot: PasskeySlot, prf_output: bytes) -> bytes:
    """The data key from a passkey slot, or :class:`WrongSecret` (VLT-002.d)."""
    kek = passkey_kek(vault_id, slot.id, prf_output)
    try:
        return AESGCM(kek).decrypt(slot.nonce, slot.wrapped, _aad(vault_id, slot.id))
    except InvalidTag:
        raise WrongSecret from None


def user_handle(vault_id: str, user: str) -> bytes:
    """The WebAuthn user handle of ``user``: stable per vault, and not the name itself."""
    return hmac.new(vault_id.encode(), f"autodo user {user}".encode(), "sha256").digest()[:16]


# ── recovery key ────────────────────────────────────────────────────────────
def encode_recovery_key(raw: bytes) -> str:
    """32 bytes as 13 groups of 4 Crockford base32 characters."""
    text = base64.b32encode(raw).decode().rstrip("=").translate(_CROCKFORD_ENCODE)
    return "-".join(text[i : i + RECOVERY_GROUP] for i in range(0, len(text), RECOVERY_GROUP))


def decode_recovery_key(text: str) -> bytes:
    """Accept dashes, spaces, lower case and Crockford look-alikes; raise WrongSecret if invalid."""
    cleaned = "".join(c for c in text.upper() if c.isalnum())
    cleaned = cleaned.replace("O", "0").replace("I", "1").replace("L", "1")
    standard = cleaned.translate(_CROCKFORD_DECODE)
    try:
        raw = base64.b32decode(standard + "=" * (-len(standard) % 8))
    except ValueError:
        raise WrongSecret from None
    if len(raw) != KEY_BYTES:
        raise WrongSecret
    return raw


def last_group(recovery_key: str) -> str:
    return recovery_key.rsplit("-", 1)[-1]


def group_matches(recovery_key: str, typed: str) -> bool:
    cleaned = "".join(c for c in typed.upper() if c.isalnum())
    cleaned = cleaned.replace("O", "0").replace("I", "1").replace("L", "1")
    return hmac.compare_digest(cleaned.encode(), last_group(recovery_key).encode())


# ── keys ────────────────────────────────────────────────────────────────────
def purpose_key(data_key: bytes, purpose: str) -> bytes:
    if purpose not in PURPOSES:
        raise ValueError(f"unknown key purpose {purpose!r}")
    return HKDF(
        algorithm=hashes.SHA256(),
        length=KEY_BYTES,
        salt=None,
        info=f"autodo/{purpose}/v1".encode(),
    ).derive(data_key)


@dataclass(frozen=True)
class Keys:
    """The unlocked data key and its purpose keys. Held in memory only (VLT-002, VLT-004)."""

    vault_id: str
    data_key: bytes = field(repr=False)

    def __post_init__(self) -> None:
        for value in (self.data_key, *(purpose_key(self.data_key, p) for p in PURPOSES)):
            redaction.register(value.hex())

    @property
    def db(self) -> bytes:
        return purpose_key(self.data_key, "db")

    @property
    def objects(self) -> bytes:
        return purpose_key(self.data_key, "objects")

    @property
    def names(self) -> bytes:
        return purpose_key(self.data_key, "names")

    @property
    def cloud(self) -> bytes:
        """Seals the cloud storage driver's credentials in ``/state`` (STO-014, STO-015)."""
        return purpose_key(self.data_key, "cloud")


@dataclass(frozen=True)
class NewVault:
    """A vault built in memory, not yet written (the setup wizard commits it at the end)."""

    header: Header
    keys: Keys
    recovery_key: str = field(repr=False)


def build(user: str, password: str, kdf: KdfParams = DEFAULT_KDF) -> NewVault:
    """A fresh data key, a slot for ``user`` and a recovery slot (VLT-001)."""
    vault_id = secrets.token_hex(16)
    data_key = secrets.token_bytes(KEY_BYTES)
    recovery_raw = secrets.token_bytes(KEY_BYTES)
    recovery_key = encode_recovery_key(recovery_raw)
    redaction.register(recovery_key)
    redaction.register(password)
    slots = (
        wrap(vault_id, new_slot_id(), user, password.encode(), data_key, kdf),
        wrap(vault_id, RECOVERY_SLOT, None, recovery_raw, data_key, kdf),
    )
    return NewVault(Header(vault_id, slots), Keys(vault_id, data_key), recovery_key)


def new_slot_id() -> str:
    return f"user-{secrets.token_hex(8)}"


HeaderListener = Callable[[Header], None]


class Vault:
    """The vault header in a storage backend, and the operations on its slots."""

    def __init__(self, backend: StorageBackend, kdf: KdfParams = DEFAULT_KDF) -> None:
        self.backend = backend
        self.kdf = kdf
        self._lock = threading.Lock()
        self._listeners: list[HeaderListener] = []
        self._dummy = wrap("dummy", "dummy", None, b"dummy", secrets.token_bytes(KEY_BYTES), kdf)

    def on_change(self, listener: HeaderListener) -> None:
        """Call ``listener`` with the new header after every slot change (VLT-001)."""
        self._listeners.append(listener)

    def exists(self) -> bool:
        return self.backend.stat(HEADER_NAME) is not None

    def header(self) -> Header:
        try:
            return Header.from_bytes(self.backend.get(HEADER_NAME))
        except ObjectMissing:
            raise NoVault from None

    def header_bytes(self) -> bytes:
        try:
            return self.backend.get(HEADER_NAME)
        except ObjectMissing:
            raise NoVault from None

    def save(self, header: Header) -> None:
        self.backend.put(HEADER_NAME, header.to_bytes())
        for listener in self._listeners:
            listener(header)

    # ── unlock ──────────────────────────────────────────────────────────────
    def unlock_user(self, name: str, password: str) -> Keys:
        """Unwrap ``name``'s slot. An unknown name costs one argon2id run too (D2)."""
        header = self.header()
        slot = header.user_slot(name)
        if slot is None:
            with contextlib.suppress(WrongSecret):
                unwrap("dummy", self._dummy, password.encode())
            raise WrongSecret
        keys = Keys(header.vault_id, unwrap(header.vault_id, slot, password.encode()))
        redaction.register(password)
        return keys

    def unlock_recovery(self, recovery_key: str) -> Keys:
        header = self.header()
        slot = header.recovery_slot
        if slot is None:
            raise WrongSecret
        return Keys(
            header.vault_id, unwrap(header.vault_id, slot, decode_recovery_key(recovery_key))
        )

    # ── slot changes ────────────────────────────────────────────────────────
    def _check(self, header: Header, keys: Keys) -> None:
        if header.vault_id != keys.vault_id:
            raise VaultError("these keys belong to another vault")

    def set_user_password(self, keys: Keys, name: str, password: str) -> None:
        """Add ``name``'s slot or replace it (USR-001, USR-002)."""
        with self._lock:
            header = self.header()
            self._check(header, keys)
            old = header.user_slot(name)
            slot_id = old.id if old is not None else new_slot_id()
            slot = wrap(header.vault_id, slot_id, name, password.encode(), keys.data_key, self.kdf)
            redaction.register(password)
            self.save(header.with_slot(slot))

    def remove_user(self, name: str) -> None:
        """Remove ``name``'s slot and their passkeys (USR-003, USR-010.e)."""
        with self._lock:
            header = self.header()
            slot = header.user_slot(name)
            if slot is None:
                raise VaultError(f"there is no user {name!r}")
            header = header.without(slot.id)
            self.save(replace(header, passkeys=tuple(p for p in header.passkeys if p.user != name)))

    # ── passkeys (USR-010) ──────────────────────────────────────────────────
    def unlock_passkey(self, slot: PasskeySlot, prf_output: bytes) -> Keys:
        header = self.header()
        return Keys(header.vault_id, unwrap_passkey(header.vault_id, slot, prf_output))

    def add_passkey(self, keys: Keys, slot: PasskeySlot, prf_output: bytes) -> PasskeySlot:
        with self._lock:
            header = self.header()
            self._check(header, keys)
            if slot.user not in header.users:
                raise VaultError(f"there is no user {slot.user!r}")
            made = wrap_passkey(header.vault_id, slot, prf_output, keys.data_key)
            self.save(header.with_passkey(made))
            return made

    def update_passkey(self, slot_id: str, sign_count: int, last_used: str) -> None:
        """Note a passkey's use: its sign count and when (CFG-032)."""
        with self._lock:
            header = self.header()
            found = next((p for p in header.passkeys if p.id == slot_id), None)
            if found is not None:
                self.save(
                    header.with_passkey(replace(found, sign_count=sign_count, last_used=last_used))
                )

    def remove_passkey(self, user: str, slot_id: str) -> bool:
        with self._lock:
            header = self.header()
            found = next((p for p in header.passkeys if p.id == slot_id and p.user == user), None)
            if found is None:
                return False
            self.save(header.without_passkey(slot_id))
            return True

    def replace_recovery_key(self, keys: Keys) -> tuple[Header, str]:
        """A new recovery slot and its key; the header is not saved (the sheet confirms it)."""
        header = self.header()
        self._check(header, keys)
        raw = secrets.token_bytes(KEY_BYTES)
        key = encode_recovery_key(raw)
        redaction.register(key)
        slot = wrap(header.vault_id, RECOVERY_SLOT, None, raw, keys.data_key, self.kdf)
        return header.with_slot(slot), key

    def commit_recovery(self, keys: Keys, header: Header) -> None:
        with self._lock:
            current = self.header()
            self._check(current, keys)
            slot = header.recovery_slot
            if slot is None:
                raise VaultError("the new header has no recovery slot")
            self.save(current.with_slot(slot))
