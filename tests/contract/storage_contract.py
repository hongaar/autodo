"""The shared contract every storage backend driver must pass (STO-001, design D5)."""

from __future__ import annotations

import threading

import pytest

from autodo.ports.storage import InvalidName, ObjectMissing, StorageBackend

UNSAFE_NAMES = ("../x", "/abs", "a//b", "a/./b", "UPPER", "", "a/..", "a b")


def check_basic_operations(backend: StorageBackend) -> None:
    """Put, get, overwrite, list by prefix, stat, delete and missing objects (STO-001.a)."""
    assert backend.stat("a/one") is None
    with pytest.raises(ObjectMissing):
        backend.get("a/one")
    backend.put("a/one", b"first")
    backend.put("a/two", b"2")
    backend.put("b/three", b"3")
    assert backend.get("a/one") == b"first"
    backend.put("a/one", b"second")
    assert backend.get("a/one") == b"second"
    assert backend.list("a/") == ["a/one", "a/two"]
    assert backend.list() == ["a/one", "a/two", "b/three"]
    info = backend.stat("a/one")
    assert info is not None and info.size == len(b"second") and info.name == "a/one"
    backend.delete("a/two")
    assert backend.stat("a/two") is None
    with pytest.raises(ObjectMissing):
        backend.delete("a/two")
    assert backend.list("a/") == ["a/one"]


def check_unsafe_names(backend: StorageBackend) -> None:
    for name in UNSAFE_NAMES:
        with pytest.raises(InvalidName):
            backend.put(name, b"x")
        with pytest.raises(InvalidName):
            backend.get(name)


def check_atomic_puts(backend: StorageBackend, rounds: int = 200) -> None:
    """A reader never sees a partial object while it is overwritten (STO-001.b)."""
    old, new = b"o" * 200_000, b"n" * 200_000
    backend.put("atomic", old)
    seen: set[bytes] = set()
    stop = threading.Event()

    def read() -> None:
        while not stop.is_set():
            seen.add(backend.get("atomic"))

    reader = threading.Thread(target=read)
    reader.start()
    try:
        for i in range(rounds):
            backend.put("atomic", new if i % 2 == 0 else old)
    finally:
        stop.set()
        reader.join()
    assert seen <= {old, new}


def run_contract(backend: StorageBackend) -> None:
    check_basic_operations(backend)
    check_unsafe_names(backend)
    check_atomic_puts(backend)
