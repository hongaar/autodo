"""Every visible text comes from the key table (LNG-002.a)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.ui_texts import all_problems, table_problems, template_problems


@pytest.mark.spec("LNG-002.a")
def test_every_text_comes_from_the_table() -> None:
    problems = all_problems()
    assert not problems, "\n".join(str(p) for p in problems[:50])


@pytest.mark.spec("LNG-002.a")
def test_the_check_finds_text_written_in_place(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text(
        '<p>{{ t("common.save") }}</p>\n<p>Written in place</p>\n'
        '<a title="A tooltip" href="/x">{{ t("common.back") }}</a>\n'
        '{{ ui.status("ok", "All good") }}\n<div class="btn btn-sm" data-x="y"></div>\n'
    )
    found = {(p.line, p.what.split(": ", 1)[1]) for p in template_problems(page)}
    assert (2, "'Written in place'") in found
    assert any(line == 3 and "A tooltip" in what for line, what in found)
    assert any(line == 4 and "All good" in what for line, what in found)
    assert len(found) == 3


@pytest.mark.spec("LNG-002.a")
def test_the_check_finds_missing_and_unused_keys() -> None:
    texts = {
        "a.used": ("Used", "Gebruikt"),
        "a.unused": ("Unused", "Ongebruikt"),
        "a.half": ("Half", " "),
        "a.fields": ("Hi {name}", "Hoi {naam}"),
    }
    used = {k: [("x.html", 1)] for k in ("a.used", "a.half", "a.fields", "a.missing")}
    what = {p.what for p in table_problems(texts, used)}
    assert "key 'a.missing' is not in texts.py" in what
    assert "key 'a.unused' is not used" in what
    assert "key 'a.half' needs both an English and a Dutch text" in what
    assert "key 'a.fields' has a Dutch field English lacks" in what
