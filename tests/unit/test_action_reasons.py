"""The reasons autodo gives on its actions are plain words in the person's language: they show
on Today's cards, so none names a tool, category or internal type."""

from __future__ import annotations

import ast
import re
from datetime import date
from pathlib import Path

import pytest

from autodo.core import reasons as rs
from autodo.core.mail import triage as tr

BACKEND = Path(__file__).resolve().parents[2] / "backend" / "autodo"
TABLES = (rs.REASONS, tr.REASONS)
INTERNAL = re.compile(r"\b[a-z]+[._][a-z_]+\b")
"""A tool name (``todo.create``) or an internal key (``doc_type``, ``this_computer``)."""
TYPES = ("triaged", "fyi", "noise", "doc_type", "camt", "mt940", "autodo")


def test_both_languages_have_every_reason() -> None:
    for table in TABLES:
        assert set(table["en"]) == set(table["nl"])


@pytest.mark.parametrize("language", ["en", "nl"])
def test_no_reason_names_a_tool_category_or_type(language: str) -> None:
    for table in TABLES:
        for text in table[language].values():
            assert not INTERNAL.search(text), text
            assert not any(word in text.lower() for word in TYPES), text


def test_dutch_words_and_dates() -> None:
    assert rs.reason("bank.ends", "nl", bank="Bank X", date=date(2027, 3, 4)) == (
        "Je toestemming om Bank X te lezen loopt af op 4 maart 2027."
    )
    assert rs.reason("deadline.due", "en", date=date(2027, 3, 4), title="Passport: Alex") == (
        "“Passport: Alex” falls on March 4, 2027."
    )
    assert rs.reason("id.holder", "nl", paper=rs.reason("id.id_card", "nl")) == (
        "De scan van een ID-kaart noemt de houder."
    )
    assert rs.reason("vat.read", "de") == rs.reason("vat.read", "en")


def test_a_model_reason_then_ours() -> None:
    assert rs.then("a bank mail", "ledger.attachment", "en", name="june.xml") == (
        "a bank mail. The attachment june.xml is a bank statement."
    )
    assert (
        rs.then("", "ledger.attachment", "nl", name="j.xml")
        == "De bijlage j.xml is een bankafschrift."
    )


def _fixed(node: ast.expr) -> bool:
    """Text written into the code: a string or f-string, also as a fallback after ``or``."""
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str) and bool(node.value)
    if isinstance(node, ast.JoinedStr):
        return True
    if isinstance(node, ast.BoolOp):
        return any(_fixed(v) for v in node.values)
    if isinstance(node, ast.IfExp):
        return _fixed(node.body) or _fixed(node.orelse)
    if isinstance(node, ast.BinOp):
        return _fixed(node.left) or _fixed(node.right)
    return False


def _reason_of(call: ast.Call) -> ast.expr | None:
    for kw in call.keywords:
        if kw.arg == "reason":
            return kw.value
    return call.args[3] if len(call.args) > 3 else None


def test_no_fixed_reason_is_passed_to_an_action() -> None:
    """Every reason given to ``assistant.request`` or ``archive.file`` comes from the tables
    above, or from a model, never as fixed text in the code."""
    fixed = []
    for path in sorted(BACKEND.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                continue
            owner = node.func.value
            name = owner.attr if isinstance(owner, ast.Attribute) else getattr(owner, "id", "")
            if (node.func.attr, name) not in {("request", "assistant"), ("file", "archive")}:
                continue
            given = _reason_of(node)
            if given is not None and _fixed(given):
                fixed.append(f"{path.relative_to(BACKEND)}:{node.lineno}")
    assert fixed == []
