"""Find things in a rendered page by what they mean, not by how they look.

UI tests look elements up by ``data-*`` attributes, ``id``, ``role``, ``aria-*`` attributes, text
and the elements that carry meaning (headings, links, buttons, form fields, landmarks, dialogs),
never by class names or layout tags (``div``, ``span``, ``li``, ``tr``, ``section`` …), so
restyling a page doesn't break its tests::

    rows = select(html, "[data-check]")
    assert text(one(html, "[data-job=backup]")).startswith("Backup")

The selector check rejects class selectors (``.banner``) and layout tags (``li``). Add a
``data-testid`` (or a meaningful ``data-*`` attribute) to the template when nothing else fits.
"""

from __future__ import annotations

import re

from bs4 import BeautifulSoup, Tag

_BRACKETS = re.compile(r"\[[^\]]*\]|\([^)]*\)")
_COMPOUND = re.compile(r"[^\s>+~,]+")
SEMANTIC = frozenset(
    {
        *("a", "button", "input", "select", "textarea", "option", "form", "label", "fieldset"),
        *("legend", "nav", "main", "header", "footer", "aside", "dialog", "details", "summary"),
        *("title", "h1", "h2", "h3", "h4", "h5", "h6", "table", "th", "img", "svg", "kbd"),
    }
)
_TAG = re.compile(r"^[a-z][a-z0-9]*")


def _check(selector: str) -> str:
    bare = _BRACKETS.sub("[]", selector)
    for compound in _COMPOUND.findall(bare):
        tag = _TAG.match(compound)
        if "." in compound or (tag and tag.group() not in SEMANTIC):
            raise AssertionError(
                f"select by data-*, id, role, aria-* or a meaningful element: {selector!r}"
            )
    return selector


def parse(html: str | Tag) -> Tag:
    return html if isinstance(html, Tag) else BeautifulSoup(html, "html.parser")


def select(html: str | Tag, selector: str) -> list[Tag]:
    """Every element matching ``selector``, in document order."""
    return list(parse(html).select(_check(selector)))


def one(html: str | Tag, selector: str) -> Tag:
    """The only element matching ``selector``; fails when there are none or several."""
    found = select(html, selector)
    assert len(found) == 1, f"{selector!r}: expected one element, found {len(found)}"
    return found[0]


def maybe(html: str | Tag, selector: str) -> Tag | None:
    """The first element matching ``selector``, or None."""
    found = select(html, selector)
    return found[0] if found else None


def text(element: str | Tag) -> str:
    """Visible text with whitespace collapsed (screen-reader-only text included)."""
    return re.sub(r"\s+", " ", parse(element).get_text(" ")).strip()


def texts(html: str | Tag, selector: str) -> list[str]:
    return [text(e) for e in select(html, selector)]


def attr(element: Tag, name: str) -> str:
    value = element.get(name)
    assert value is not None, f"no {name} attribute"
    return value if isinstance(value, str) else " ".join(value)
