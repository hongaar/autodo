"""The encrypted raw object store (ING-009, VLT-003.b, VLT-003.c)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from autodo.adapters.storage.local_dir import LocalDir
from autodo.core import vault
from autodo.core.objects import ObjectIntegrityError, ObjectStore, object_name
from tests.fixtures.instance import FAST_KDF, PASSWORD

MARKER = b"SYNTHETIC-MARKER-7f3a autodo test content"


def _store(path: Path, keys: vault.Keys | None = None) -> ObjectStore:
    keys = keys or vault.build("alex", PASSWORD, FAST_KDF).keys
    return ObjectStore(LocalDir(path), keys)


def _files(path: Path) -> list[Path]:
    return [p for p in path.rglob("*") if p.is_file()]


@pytest.mark.spec("ING-009.a")
def test_store_and_read_back(tmp_path: Path) -> None:
    store = _store(tmp_path / "s")
    sha = store.put(MARKER)
    assert sha == hashlib.sha256(MARKER).hexdigest()
    assert store.get(sha) == MARKER


@pytest.mark.spec("ING-009.b")
def test_identical_content_is_stored_once(tmp_path: Path) -> None:
    store = _store(tmp_path / "s")
    sha = store.put(MARKER)
    (only,) = _files(tmp_path / "s")
    before = only.stat().st_mtime_ns, only.read_bytes()
    assert store.put(MARKER) == sha
    assert _files(tmp_path / "s") == [only]
    assert (only.stat().st_mtime_ns, only.read_bytes()) == before


@pytest.mark.spec("ING-009.c")
def test_names_reveal_nothing(tmp_path: Path) -> None:
    sha = hashlib.sha256(MARKER).hexdigest()
    first, second = _store(tmp_path / "a"), _store(tmp_path / "b")
    first.put(MARKER)
    second.put(MARKER)
    (a,) = _files(tmp_path / "a")
    (b,) = _files(tmp_path / "b")
    for path in (a, b):
        assert sha not in str(path)
    assert a.name != b.name


@pytest.mark.spec("VLT-003.b")
def test_objects_are_encrypted(tmp_path: Path) -> None:
    keys = vault.build("alex", PASSWORD, FAST_KDF).keys
    store = _store(tmp_path / "s", keys)
    sha = store.put(MARKER)
    for path in _files(tmp_path / "s"):
        assert MARKER not in path.read_bytes()
        assert b"SYNTHETIC-MARKER" not in path.read_bytes()
    from autodo.core.objects import encrypt

    name = object_name(keys, sha)
    one, two = encrypt(keys, name, MARKER), encrypt(keys, name, MARKER)
    assert one[4:16] != two[4:16]  # a fresh nonce each time
    assert one != two


@pytest.mark.spec("VLT-003.c", "ING-009.d")
def test_a_tampered_object_is_refused(tmp_path: Path) -> None:
    store = _store(tmp_path / "s")
    sha = store.put(MARKER)
    (path,) = _files(tmp_path / "s")
    data = bytearray(path.read_bytes())
    data[-1] ^= 0x01
    path.write_bytes(bytes(data))
    with pytest.raises(ObjectIntegrityError) as caught:
        store.get(sha)
    assert sha in str(caught.value)


@pytest.mark.spec("ING-009.d")
def test_swapped_or_missing_objects_are_refused(tmp_path: Path) -> None:
    store = _store(tmp_path / "s")
    first = store.put(MARKER)
    second = store.put(b"another synthetic object")
    first_path = tmp_path / "s" / object_name(store.keys, first)
    second_path = tmp_path / "s" / object_name(store.keys, second)
    first_path.write_bytes(second_path.read_bytes())  # someone else's ciphertext
    with pytest.raises(ObjectIntegrityError):
        store.get(first)
    second_path.unlink()
    with pytest.raises(ObjectIntegrityError) as caught:
        store.get(second)
    assert second in str(caught.value)
