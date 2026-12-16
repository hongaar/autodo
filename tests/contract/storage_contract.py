"""The shared contract every storage backend driver must pass (STO-001, design D5)."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import cast

import pytest

from autodo.ports.storage import (
    InvalidInboxPath,
    InvalidName,
    InvalidPapersPath,
    ObjectMissing,
    StorageBackend,
    inbox_of,
    movable,
    papers_of,
)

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


UNSAFE_INBOX_PATHS = ("../x", "/abs", "a//b", "a/./b", "", "a/..", "a\\b", "a\nb")


def check_inbox(
    backend: StorageBackend,
    drop: Callable[[str, bytes], None],
    provider_calls: Callable[[], int],
) -> None:
    """A driver with the ``inbox`` ability lists nested files, reads and moves them, refuses paths
    outside the inbox before contacting the provider, and keeps object names out of it
    (STO-016.a). ``drop`` puts a file in the inbox folder the way a user would."""
    inbox = inbox_of(backend)
    assert inbox is not None
    drop("Scan 12 March.PDF", b"synthetic scan")
    drop("bank/Statement Q1.xml", b"<synthetic/>")
    listed = inbox.inbox_list()
    assert [(e.path, e.size) for e in listed] == [
        ("Scan 12 March.PDF", len(b"synthetic scan")),
        ("bank/Statement Q1.xml", len(b"<synthetic/>")),
    ]
    assert inbox.inbox_get("bank/Statement Q1.xml") == b"<synthetic/>"
    inbox.inbox_move("bank/Statement Q1.xml", "archive/bank/Statement Q1 (2).xml")
    assert [e.path for e in inbox.inbox_list()] == [
        "Scan 12 March.PDF",
        "archive/bank/Statement Q1 (2).xml",
    ]
    inbox.inbox_move("archive/bank/Statement Q1 (2).xml", "bank/Statement Q1.xml")
    assert [e.path for e in inbox.inbox_list()] == ["Scan 12 March.PDF", "bank/Statement Q1.xml"]
    before = provider_calls()
    for path in UNSAFE_INBOX_PATHS:
        with pytest.raises(InvalidInboxPath):
            inbox.inbox_get(path)
        with pytest.raises(InvalidInboxPath):
            inbox.inbox_move("Scan 12 March.PDF", path)
        with pytest.raises(InvalidInboxPath):
            inbox.inbox_move(path, "archive/x")
    for name in ("inbox/x", "inbox"):
        with pytest.raises(InvalidName):
            backend.put(name, b"x")
        with pytest.raises(InvalidName):
            backend.get(name)
        with pytest.raises(InvalidName):
            backend.delete(name)
    assert provider_calls() == before
    assert not [a for a in dir(backend) if a.startswith("inbox_") and a not in INBOX_METHODS]
    assert not [n for n in backend.list() if n.startswith("inbox")]


INBOX_METHODS = {"inbox_location", "inbox_list", "inbox_get", "inbox_move"}
"""The whole ``inbox`` ability: nothing writes new content or deletes there (STO-016)."""


UNSAFE_PAPERS_PATHS = ("../vault.json", "/etc/passwd", "", "a//b", "a/./b", "a\\b", "C:/x")


def check_papers(
    backend: object,
    provider_calls: Callable[[], int],
    user_move: Callable[[str, str], None] | None = None,
) -> None:
    """A driver with the ``papers`` ability writes a nested plain file, lists it, reads it back,
    replaces it, removes it, and refuses paths outside its papers folder before contacting the
    provider (STO-017.a). With ``user_move``, which moves a file as a user would, a driver that
    gives ids lists the moved file with the id it had."""
    papers = papers_of(backend)
    assert papers is not None
    path = "Household/Bills/Energy/Example bill.pdf"
    assert papers.papers_fingerprint(path) is None
    first = papers.papers_put(path, b"%PDF-1.4 synthetic one")
    assert first and papers.papers_fingerprint(path) == first
    (listed,) = papers.papers_list()
    assert (listed.path, listed.size, listed.fingerprint) == (path, 22, first)
    assert papers.papers_get(path) == b"%PDF-1.4 synthetic one"
    if user_move is not None:
        moved = "Household/Bills/Energy/Example bill (renamed).pdf"
        user_move(path, moved)
        (again,) = papers.papers_list()
        assert again.path == moved and again.id == listed.id
        user_move(moved, path)
    second = papers.papers_put(path, b"%PDF-1.4 synthetic, a longer second")
    assert second != first and papers.papers_fingerprint(path) == second
    if (mover := movable(backend)) is not None:  # STO-022: a moved folder keeps its files
        mover.papers_move("Archive/Papers")
        papers.papers_path = "Archive/Papers"
        assert papers.papers_fingerprint(path) == second
    papers.papers_remove(path)
    assert papers.papers_fingerprint(path) is None
    papers.papers_remove(path)  # gone already: nothing to do
    before = provider_calls()
    for bad in UNSAFE_PAPERS_PATHS:
        with pytest.raises(InvalidPapersPath):
            papers.papers_put(bad, b"x")
        with pytest.raises(InvalidPapersPath):
            papers.papers_remove(bad)
        with pytest.raises(InvalidPapersPath):
            papers.papers_fingerprint(bad)
        with pytest.raises(InvalidPapersPath):
            papers.papers_get(bad)
    assert provider_calls() == before
    if isinstance(listing := getattr(backend, "list", None), Callable):
        names = cast("list[str]", listing())
        assert not [n for n in names if "papers" in n]


def run_contract(backend: StorageBackend) -> None:
    check_basic_operations(backend)
    check_unsafe_names(backend)
    check_atomic_puts(backend)
