"""The vault's key slots, recovery key and redaction (VLT-001, VLT-004.b)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest

from autodo.adapters.storage.local_dir import LocalDir
from autodo.core import redaction, vault
from autodo.core.vault import (
    HEADER_NAME,
    Header,
    Vault,
    WrongSecret,
    decode_recovery_key,
    encode_recovery_key,
    group_matches,
    unwrap,
)
from tests.fixtures.instance import FAST_KDF, PASSWORD


@pytest.fixture
def stored(tmp_path: Path) -> tuple[Vault, vault.NewVault]:
    new = vault.build("alex", PASSWORD, FAST_KDF)
    backend = LocalDir(tmp_path / "storage")
    backend.put(HEADER_NAME, new.header.to_bytes())
    return Vault(backend, FAST_KDF), new


@pytest.mark.spec("VLT-001.a")
def test_header_holds_only_wrapped_keys(stored: tuple[Vault, vault.NewVault]) -> None:
    store, new = stored
    raw = store.header_bytes()
    body = json.loads(raw)
    assert body["vault_id"] == new.header.vault_id
    slots = body["slots"]
    assert [s["user"] for s in slots] == ["alex", None]
    for slot in slots:
        assert slot["kdf"]["type"] == "argon2id"
        assert slot["salt"] and slot["nonce"] and slot["wrapped"]
    text = raw.decode()
    data_key = new.keys.data_key
    recovery_raw = decode_recovery_key(new.recovery_key)
    for secret in (data_key.hex(), data_key.hex().upper(), new.recovery_key, PASSWORD,
                   recovery_raw.hex()):  # fmt: skip
        assert secret not in text
    import base64
    import hashlib

    assert base64.b64encode(data_key).decode() not in text
    assert hashlib.sha256(PASSWORD.encode()).hexdigest() not in text
    assert "argon2id$" not in text  # no encoded password hash


@pytest.mark.spec("VLT-001.b")
def test_each_slot_unwraps_the_same_data_key(stored: tuple[Vault, vault.NewVault]) -> None:
    store, new = stored
    by_password = store.unlock_user("alex", PASSWORD)
    by_recovery = store.unlock_recovery(new.recovery_key)
    assert by_password.data_key == by_recovery.data_key == new.keys.data_key


@pytest.mark.spec("VLT-001.c")
def test_slots_cannot_be_moved(stored: tuple[Vault, vault.NewVault]) -> None:
    store, new = stored
    slot = store.header().user_slot("alex")
    assert slot is not None
    other = vault.build("sam", PASSWORD, FAST_KDF)
    with pytest.raises(WrongSecret):  # copied into another vault
        unwrap(other.header.vault_id, slot, PASSWORD.encode())
    from dataclasses import replace

    with pytest.raises(WrongSecret):  # relabelled as another slot
        unwrap(new.header.vault_id, replace(slot, id="user-0000000000000000"), PASSWORD.encode())
    recovery = store.header().recovery_slot
    assert recovery is not None
    relabelled = replace(recovery, id=slot.id, user="alex")
    header = Header(new.header.vault_id, (relabelled,))
    store.backend.put(HEADER_NAME, header.to_bytes())
    with pytest.raises(WrongSecret):
        store.unlock_recovery(new.recovery_key)


def test_wrong_password_and_unknown_user(stored: tuple[Vault, vault.NewVault]) -> None:
    store, _ = stored
    with pytest.raises(WrongSecret):
        store.unlock_user("alex", "not the password")
    with pytest.raises(WrongSecret):
        store.unlock_user("nobody", PASSWORD)


def test_recovery_key_encoding_round_trips() -> None:
    raw = bytes(range(32))
    text = encode_recovery_key(raw)
    groups = text.split("-")
    assert len(groups) == 13 and all(len(g) == 4 for g in groups)
    assert decode_recovery_key(text) == raw
    assert decode_recovery_key(text.lower().replace("-", " ")) == raw
    assert group_matches(text, groups[-1].lower())
    assert not group_matches(text, groups[0])
    with pytest.raises(WrongSecret):
        decode_recovery_key("ABCD-EFGH")


@pytest.mark.spec("VLT-004.b")
def test_vault_material_is_redacted_in_logs(
    stored: tuple[Vault, vault.NewVault], caplog: pytest.LogCaptureFixture
) -> None:
    store, new = stored
    keys = store.unlock_user("alex", PASSWORD)
    for value in (
        PASSWORD,
        new.recovery_key,
        keys.data_key.hex(),
        keys.restic_password,
        keys.db.hex(),
    ):
        assert redaction.redact(f"before {value} after") == "before [secret] after"
    logger = logging.getLogger("autodo.test")
    logger.addFilter(redaction.SecretRedactingFilter())
    with caplog.at_level(logging.INFO, logger="autodo.test"):
        logger.info("password is %s and key %s", PASSWORD, keys.restic_password)
    assert PASSWORD not in caplog.text
    assert keys.restic_password not in caplog.text
    assert caplog.text.count("[secret]") == 2
