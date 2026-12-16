"""Every registered storage driver passes the contract; a broken one does not (STO-001)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from autodo.adapters.storage.local_dir import LocalDir
from autodo.adapters.storage.papers_dir import PapersDir
from autodo.ports.storage import Capabilities, ObjectInfo, StorageBackend, inbox_of, papers_of
from tests.contract.storage_contract import (
    check_atomic_puts,
    check_basic_operations,
    check_inbox,
    check_papers,
    check_unsafe_names,
)
from tests.fixtures.cloud import FakeProton, google_folder, proton_folder
from tests.fixtures.fake_drive import FakeGoogle

DRIVERS: dict[str, Callable[[Path], StorageBackend]] = {
    "local_dir": lambda p: LocalDir(p / "s"),
    "google_drive": lambda p: google_folder(FakeGoogle()),
    "proton_drive": lambda p: proton_folder(FakeProton(p)),
}
ROUNDS = {"proton_drive": 6}
"""Each Proton put starts the CLI; a few overwrites under a reader still prove atomicity."""


@pytest.mark.spec("STO-001.a", "STO-001.b", "STO-001.c")
@pytest.mark.parametrize("driver", sorted(DRIVERS))
def test_registered_drivers_pass(driver: str, tmp_path: Path) -> None:
    backend = DRIVERS[driver](tmp_path)
    check_basic_operations(backend)
    check_unsafe_names(backend)
    check_atomic_puts(backend, rounds=ROUNDS.get(driver, 200))


@pytest.mark.spec("STO-016.a")
@pytest.mark.parametrize("driver", sorted(DRIVERS))
def test_drivers_with_the_inbox_ability_pass(driver: str, tmp_path: Path) -> None:
    backend = DRIVERS[driver](tmp_path)
    if driver != "proton_drive":
        assert inbox_of(backend) is None  # google_drive (STO-015) and local_dir have none
        return
    proton = FakeProton(tmp_path / "inbox-proton")
    backend = proton_folder(proton)

    def drop(path: str, data: bytes) -> None:
        target = proton.state / "drive" / "my-files" / "autodo papers" / "Inbox" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    check_inbox(backend, drop, lambda: len(proton.calls()))


@pytest.mark.spec("STO-017.a")
@pytest.mark.parametrize("driver", sorted(DRIVERS))
def test_drivers_with_the_papers_ability_pass(driver: str, tmp_path: Path) -> None:
    if driver == "local_dir":
        assert papers_of(DRIVERS[driver](tmp_path)) is None
        return
    if driver == "google_drive":
        google = FakeGoogle()
        backend = google_folder(google)
        check_papers(backend, lambda: len(google.requests), google_move(google))
        return
    proton = FakeProton(tmp_path / "papers-proton")
    (proton.state / "uids").touch()
    root = proton.state / "drive" / "my-files" / "autodo papers"
    check_papers(proton_folder(proton), lambda: len(proton.calls()), disk_move(root))


def disk_move(root: Path) -> Callable[[str, str], None]:
    def move(old: str, new: str) -> None:
        (root / new).parent.mkdir(parents=True, exist_ok=True)
        (root / old).rename(root / new)

    return move


def google_move(google: FakeGoogle) -> Callable[[str, str], None]:
    """Rename a file, keeping its folder: autodo can't see folders a user made (STO-025)."""

    def move(old: str, new: str) -> None:
        name = old.rsplit("/", 1)[-1]
        (found,) = [f for f in google.files.values() if f.name == name and f.content]
        found.name = new.rsplit("/", 1)[-1]

    return move


def test_the_folder_on_this_computer_passes(tmp_path: Path) -> None:
    folder = PapersDir(tmp_path / "papers")
    (tmp_path / "papers").mkdir()
    check_papers(folder, lambda: 0, disk_move(tmp_path / "papers"))
    assert list((tmp_path / "papers").iterdir()) == []
    assert not (tmp_path / "vault.json").exists()


@pytest.mark.spec("STO-001.c")
def test_unsafe_names_never_touch_the_folder(tmp_path: Path) -> None:
    backend = LocalDir(tmp_path / "s")
    check_unsafe_names(backend)
    assert list((tmp_path / "s").iterdir()) == []
    assert not (tmp_path / "x").exists()


class TornWrites:
    """A test driver whose put leaves a partly written object visible (STO-001.d)."""

    driver = "torn"
    capabilities = Capabilities()

    def __init__(self, inner: LocalDir) -> None:
        self.inner = inner

    def describe(self) -> str:
        return "torn"

    def get(self, name: str) -> bytes:
        return self.inner.get(name)

    def put(self, name: str, data: bytes) -> None:
        path = self.inner.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as handle:  # in place: readers can see half a file
            for start in range(0, len(data), 4096):
                handle.write(data[start : start + 4096])
                handle.flush()

    def list(self, prefix: str = "") -> list[str]:
        return self.inner.list(prefix)

    def delete(self, name: str) -> None:
        self.inner.delete(name)

    def stat(self, name: str) -> ObjectInfo | None:
        return self.inner.stat(name)


@pytest.mark.spec("STO-001.d")
def test_the_suite_catches_a_broken_driver(tmp_path: Path) -> None:
    broken = TornWrites(LocalDir(tmp_path / "s"))
    check_basic_operations(broken)  # the simple checks alone don't notice
    with pytest.raises(AssertionError):
        check_atomic_puts(broken, rounds=400)
