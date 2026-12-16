"""The Inbox folder of the papers folder does not follow symbolic links (INB-003, security review
#408 finding #413): a link to a file or folder outside the Inbox is neither listed nor read."""

from __future__ import annotations

from pathlib import Path

import pytest

from autodo.adapters.storage.papers_dir import PapersDir
from autodo.ports.storage import ObjectMissing


@pytest.fixture
def setup(tmp_path: Path) -> tuple[PapersDir, Path]:
    secret = tmp_path / "state" / "tls"
    secret.mkdir(parents=True)
    (secret / "ca.key").write_bytes(b"not a paper")
    papers = tmp_path / "papers"
    inbox = papers / "Inbox"
    (inbox / "Bills").mkdir(parents=True)
    (inbox / "Scan.pdf").write_bytes(b"%PDF scan")
    (inbox / "Bills" / "Water.pdf").write_bytes(b"%PDF water")
    return PapersDir(papers), secret


def test_links_in_the_inbox_are_not_listed(setup: tuple[PapersDir, Path]) -> None:
    folder, secret = setup
    (folder.inbox / "ca.key").symlink_to(secret / "ca.key")
    (folder.inbox / "tls").symlink_to(secret, target_is_directory=True)
    (folder.inbox / "Bills" / "linked.pdf").symlink_to(folder.inbox / "Scan.pdf")
    assert [e.path for e in folder.inbox_list()] == ["Bills/Water.pdf", "Scan.pdf"]


def test_links_in_the_inbox_are_not_read(setup: tuple[PapersDir, Path]) -> None:
    folder, secret = setup
    (folder.inbox / "ca.key").symlink_to(secret / "ca.key")
    (folder.inbox / "tls").symlink_to(secret, target_is_directory=True)
    assert folder.inbox_get("Bills/Water.pdf") == b"%PDF water"
    with pytest.raises(ObjectMissing):
        folder.inbox_get("ca.key")
    with pytest.raises(ObjectMissing):
        folder.inbox_get("tls/ca.key")
    with pytest.raises(ObjectMissing):
        folder.inbox_get("Bills")


def test_a_linked_inbox_folder_is_not_followed(tmp_path: Path) -> None:
    elsewhere = tmp_path / "state"
    elsewhere.mkdir()
    (elsewhere / "ca.key").write_bytes(b"not a paper")
    papers = tmp_path / "papers"
    papers.mkdir()
    (papers / "Inbox").symlink_to(elsewhere, target_is_directory=True)
    folder = PapersDir(papers)
    assert folder.inbox_list() == []
    with pytest.raises(ObjectMissing):
        folder.inbox_get("ca.key")


@pytest.mark.spec("ARC-033.a")
def test_links_in_the_papers_folder_are_neither_listed_nor_read(
    setup: tuple[PapersDir, Path],
) -> None:
    """Read back (ARC-033): only regular files under the papers folder, never through a link."""
    folder, secret = setup
    area = folder.root / "Household"
    area.mkdir()
    (area / "Bill.pdf").write_bytes(b"%PDF bill")
    (area / "ca.key").symlink_to(secret / "ca.key")
    (area / "tls").symlink_to(secret, target_is_directory=True)
    assert [e.path for e in folder.papers_list()] == ["Household/Bill.pdf"]
    assert folder.papers_get("Household/Bill.pdf") == b"%PDF bill"
    for path in ("Household/ca.key", "Household/tls/ca.key"):
        with pytest.raises(ObjectMissing):
            folder.papers_get(path)
