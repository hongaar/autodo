"""Safe Markdown in chat replies (CHT-014.b).

These check the renderer's own elements, so they look tags up by name on the parsed output.
"""

from __future__ import annotations

import pytest
from bs4 import Tag

from autodo.adapters.web.markdown import render
from tests.fixtures.html import parse, text


def tags(html: str, name: str) -> list[Tag]:
    return list(parse(html).find_all(name))


@pytest.mark.spec("CHT-014.b")
def test_safe_markdown() -> None:
    html = str(
        render("**Due:** [the item](/items/1), [elsewhere](https://example.com) <script>x</script>")
    )
    assert text(tags(html, "strong")[0]) == "Due:"
    assert tags(html, "a")[0]["href"] == "/items/1"
    assert text(tags(html, "a")[0]) == "the item"
    assert "[elsewhere](https://example.com)" in text(html)
    assert tags(html, "script") == []
    assert "<script>x</script>" in text(html)


def test_lists_paragraphs_and_code() -> None:
    html = str(render("Three are due:\n\n- one\n- `two`\n\n1. first\n2. second\n\nBye"))
    assert [text(li) for li in tags(str(tags(html, "ul")[0]), "li")] == ["one", "two"]
    assert text(tags(html, "code")[0]) == "two"
    assert [text(li) for li in tags(str(tags(html, "ol")[0]), "li")] == ["first", "second"]


@pytest.mark.parametrize(
    "target", ["//example.com/x", "javascript:alert(1)", '/items/1"onmouseover=x', "items/1"]
)
def test_only_plain_internal_paths_become_links(target: str) -> None:
    assert tags(str(render(f"[x]({target})")), "a") == []
