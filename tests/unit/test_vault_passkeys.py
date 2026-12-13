"""Passkey slots in the vault header (VLT-001.d, VLT-002.d, USR-010.c, USR-010.e)."""

from __future__ import annotations

import base64
import dataclasses
import secrets
from pathlib import Path

import pytest

from autodo.adapters.storage.local_dir import LocalDir
from autodo.core import auth, vault
from autodo.core.vault import HEADER_NAME, PasskeySlot, Vault, WrongSecret, passkey_kek
from tests.fixtures.instance import FAST_KDF, PASSWORD


@pytest.fixture
def stored(tmp_path: Path) -> tuple[Vault, vault.NewVault]:
    new = vault.build("alex", PASSWORD, FAST_KDF)
    backend = LocalDir(tmp_path / "storage")
    backend.put(HEADER_NAME, new.header.to_bytes())
    return Vault(backend, FAST_KDF), new


def slot(user: str = "alex") -> PasskeySlot:
    return PasskeySlot(
        id=f"passkey-{secrets.token_hex(8)}",
        user=user,
        credential_id=secrets.token_bytes(16),
        public_key=secrets.token_bytes(77),
        sign_count=0,
        host="autodo.example.com",
        label="Laptop",
        added="2026-12-01T09:00:00+00:00",
        last_used=None,
        prf_salt=secrets.token_bytes(32),
        nonce=b"",
        wrapped=b"",
    )


def spellings(data: bytes) -> list[str]:
    return [
        data.hex(),
        data.hex().upper(),
        base64.b64encode(data).decode(),
        base64.urlsafe_b64encode(data).rstrip(b"=").decode(),
    ]


@pytest.mark.spec("VLT-001.d")
def test_a_passkey_slot_holds_no_secret(stored: tuple[Vault, vault.NewVault]) -> None:
    store, new = stored
    prf = secrets.token_bytes(32)
    made = store.add_passkey(new.keys, slot(), prf)
    text = store.header_bytes().decode()
    [found] = store.header().passkeys_of("alex")
    assert found.credential_id == made.credential_id
    assert found.public_key and found.prf_salt and found.wrapped and found.host
    kek = passkey_kek(new.header.vault_id, made.id, prf)
    for secret in (prf, kek, new.keys.data_key):
        for spelled in spellings(secret):
            assert spelled not in text


@pytest.mark.spec("VLT-002.d")
def test_a_passkey_unlocks(stored: tuple[Vault, vault.NewVault]) -> None:
    store, new = stored
    prf = secrets.token_bytes(32)
    made = store.add_passkey(new.keys, slot(), prf)
    assert store.unlock_passkey(made, prf).data_key == new.keys.data_key
    with pytest.raises(WrongSecret):
        store.unlock_passkey(made, secrets.token_bytes(32))
    with pytest.raises(WrongSecret):
        store.unlock_passkey(made, b"short")
    with pytest.raises(WrongSecret):  # bound to its slot id, like the password slots
        store.unlock_passkey(dataclasses.replace(made, id="passkey-other"), prf)


@pytest.mark.spec("USR-010.e")
def test_removing_a_user_drops_their_slots(stored: tuple[Vault, vault.NewVault]) -> None:
    store, new = stored
    store.set_user_password(new.keys, "sam", PASSWORD)
    store.add_passkey(new.keys, slot("sam"), secrets.token_bytes(32))
    store.add_passkey(new.keys, slot("alex"), secrets.token_bytes(32))
    store.remove_user("sam")
    assert store.header().passkeys_of("sam") == ()
    assert len(store.header().passkeys_of("alex")) == 1


@pytest.mark.spec("USR-010.c")
@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("192.168.1.20", None),
        ("[::1]", None),
        ("127.0.0.1", None),
        ("localhost", "localhost"),
        ("Autodo.Example.com", "autodo.example.com"),
        ("elsewhere.example.com", None),
    ],
)
def test_only_a_host_name_on_the_certificate(host: str, expected: str | None) -> None:
    assert auth.passkey_host(host, ("autodo.example.com",)) == expected
