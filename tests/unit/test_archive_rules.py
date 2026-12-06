"""Folder trees and retention dates of the archive (core/archive; ARC-006, ARC-008, ARC-012)."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from autodo.core.archive.folders import (
    FolderRejected,
    Placement,
    Tree,
    check_name,
    names_of,
    resolve,
)
from autodo.core.archive.retention import keep_until, kept
from autodo.ports.archive import Document, Folder


def tree() -> Tree:
    return Tree(
        [
            Folder(1, 1, None, "Insurance"),
            Folder(2, 1, 1, "Car"),
            Folder(3, 1, 2, "Claims"),
            Folder(4, 1, None, None, subject_id=9),
        ],
        {9: "Family car"},
    )


def test_paths_and_order() -> None:
    t = tree()
    assert [t.path(i) for i in t.ordered()] == [
        "Family car",
        "Insurance",
        "Insurance / Car",
        "Insurance / Car / Claims",
    ]
    assert t.path(None) == "Unsorted"
    assert t.find(" insurance /CAR ") == 2


def test_resolving_an_answer() -> None:
    t = tree()
    assert resolve(t, "Insurance / Car") == Placement(2)
    assert resolve(t, "Insurance / Home") == Placement(None, 1, "Home")
    assert resolve(t, "Taxes") == Placement(None, None, "Taxes")
    assert resolve(t, "Insurance / Car / Claims / Old") == Placement()
    assert resolve(t, "Nowhere / Deep") == Placement()
    assert resolve(t, "") == Placement()
    assert resolve(t, "Unsorted") == Placement()
    assert resolve(t, "Insurance", within=4) == Placement()
    assert resolve(t, "Family car / Papers", within=4) == Placement(None, 4, "Papers")


def test_placing_folders() -> None:
    t = tree()
    with pytest.raises(FolderRejected, match="at most 3 deep"):
        t.check_place(3, "Older")
    with pytest.raises(FolderRejected, match="into itself"):
        t.check_place(2, "Insurance", folder_id=1)
    with pytest.raises(FolderRejected, match="already"):
        t.check_place(None, "INSURANCE")
    with pytest.raises(FolderRejected, match="at most 3 deep"):
        t.check_place(4, "Insurance", folder_id=1)
    t.check_place(4, "Car", folder_id=2)


def test_names() -> None:
    assert check_name("  Car   papers ") == "Car papers"
    for bad in ("", "a/b", "x" * 81):
        with pytest.raises(FolderRejected):
            check_name(bad)
    assert names_of(["A", "a", "B", "C"], 3, 12, check_name) == ["A", "B", "C"]
    assert names_of(["A", "a", "B"], 3, 12, check_name) is None
    assert names_of(["A", "B", "C"], 3, 12, check_name) == ["A", "B", "C"]
    assert names_of(["A", "B/C", "D"], 3, 12, check_name) is None
    assert names_of("A, B, C", 3, 12, check_name) is None


def document(doc_type: str, day: date | None) -> Document:
    filed = datetime(2027, 5, 1, tzinfo=UTC)
    return Document(
        1,
        1,
        "t",
        doc_type,
        day,
        None,
        None,
        None,
        None,
        2,
        "k",
        "f",
        "m",
        "0" * 64,
        1,
        None,
        None,
        None,
        filed,
    )


def test_keep_until() -> None:
    assert keep_until(document("invoice", date(2027, 1, 20))) == date(2034, 12, 31)
    assert keep_until(document("statement", None)) == date(2034, 12, 31)
    assert keep_until(document("letter", date(2027, 1, 20))) is None
    invoice = document("receipt", date(2027, 1, 20))
    assert kept(invoice, date(2034, 12, 31)) == date(2034, 12, 31)
    assert kept(invoice, date(2035, 1, 1)) is None
