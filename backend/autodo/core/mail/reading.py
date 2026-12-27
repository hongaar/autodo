"""A mail for reading (MIN-014, MIN-015): blocks of words and named links, never HTML.

Built from the HTML part when there is one, else from the text part. Images, scripts, styles,
forms, hidden text and spacer characters are left out; a table row of two short cells becomes a
label with its value; a link keeps its own words and only an ``http``, ``https`` or ``mailto``
address. The app renders the blocks as text: nothing here is ever rendered as HTML.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Literal
from urllib.parse import urlsplit

Kind = Literal["heading", "paragraph", "item", "quote", "pair"]

_SAFE = ("http://", "https://", "mailto:")
_DROP = frozenset(
    {"script", "style", "head", "title", "noscript", "template", "svg", "form", "select",
     "textarea", "button", "object", "iframe", "map"}
)  # fmt: skip
_VOID = frozenset(
    {"br", "img", "hr", "meta", "link", "input", "wbr", "col", "area", "base", "source", "track",
     "embed", "param"}
)  # fmt: skip
_BREAK = frozenset(
    {"p", "div", "br", "tr", "table", "ul", "ol", "dl", "dt", "dd", "pre", "hr", "section",
     "article", "header", "footer", "main", "aside", "nav", "center", "figure", "figcaption",
     "address", "tbody", "thead", "tfoot", "caption"}
)  # fmt: skip
_HEADINGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
_HIDDEN = re.compile(
    r"display:none|visibility:hidden|mso-hide:all|opacity:0(?![.\d])"
    r"|max-height:0(?![.\d])|max-width:0(?![.\d])"
)
_SIZE = re.compile(r"(?:^|;)font-size:([^;!]+)")
_NO_SIZE = re.compile(r"0(?:\.0*)?(?:[a-z%]+)?")
_OF_PARENT = re.compile(r"[\d.]+(?:em|%)|inherit|smaller|larger")
_SPACERS = dict.fromkeys(map(ord, "​‌‍⁠﻿­͏᠎"), None)
_TOP = 3
"""How many blocks at the top may be left out for only repeating the subject."""
_LABEL = 40
"""The longest label of a label and its value, in characters."""
_URL = re.compile(r"https?://[^\s<>()\[\]\"']+")
_NAMED = re.compile(r"\s*[(<]\s*(https?://[^\s<>()]+|mailto:[^\s<>()]+)\s*[)>]")
_ITEM = re.compile(r"^\s*(?:[-*•·▪◦]|\d{1,2}[.)])\s+")


@dataclass(frozen=True, slots=True)
class Run:
    """Words, or a link's own words with its address."""

    text: str
    href: str | None = None


@dataclass(frozen=True, slots=True)
class Block:
    kind: Kind
    runs: tuple[Run, ...]
    label: str = ""
    """The label of a ``pair``; its runs are the value."""

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


def site(href: str) -> str:
    """The site a link goes to (``shop.example.com``), or the address of a ``mailto:`` link."""
    if href.startswith("mailto:"):
        return href[len("mailto:") :].split("?", 1)[0]
    host = urlsplit(href).hostname or href
    return host.removeprefix("www.")


def _safe(href: str | None) -> str | None:
    if not href:
        return None
    href = href.strip()
    return href if href.lower().startswith(_SAFE) else None


def _clean(text: str) -> str:
    return text.translate(_SPACERS).replace("\u00a0", " ")


def _squash(runs: list[Run]) -> tuple[Run, ...]:
    """Collapse white space across runs, join neighbours and drop empty ones."""
    out: list[Run] = []
    for run in runs:
        text = re.sub(r"\s+", " ", _clean(run.text))
        if out and out[-1].text.endswith(" ") and text.startswith(" "):
            text = text[1:]
        if not out and run.href is None:
            text = text.lstrip()
        if not text:
            continue
        if out and out[-1].href == run.href:
            out[-1] = Run(out[-1].text + text, run.href)
        else:
            out.append(Run(text, run.href))
    while out and out[-1].href is None and not out[-1].text.strip():
        out.pop()
    if out and out[-1].href is None:
        out[-1] = Run(out[-1].text.rstrip(), None)
    if out and out[0].href is not None:
        out[0] = Run(out[0].text.lstrip(), out[0].href)
    if out and out[-1].href is not None:
        out[-1] = Run(out[-1].text.rstrip(), out[-1].href)
    return tuple(r for r in out if r.text)


def _tiny(style: str, parent: bool) -> bool:
    """Whether an element's own words have font size 0. Unlike the other ways to hide, words
    inside it with a size of their own do show: mail templates set 0 on a box to close gaps."""
    sizes = _SIZE.findall(style)
    if not sizes or (_OF_PARENT.fullmatch(sizes[-1]) and not _NO_SIZE.fullmatch(sizes[-1])):
        return parent
    return bool(_NO_SIZE.fullmatch(sizes[-1]))


@dataclass
class _Row:
    start: int
    cells: list[tuple[int, int]] = field(default_factory=list[tuple[int, int]])
    cell: int | None = None


class _Reader(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[Block] = []
        self.runs: list[Run] = []
        self.stack: list[tuple[str, bool, bool]] = []
        """The open tags: the name, whether it hides all inside it, whether it has font size 0."""
        self.hidden = 0
        self.href: str | None = None
        self.heading = 0
        self.item = 0
        self.quote = 0
        self.rows: list[_Row] = []

    def _kind(self) -> Kind:
        if self.heading:
            return "heading"
        if self.item:
            return "item"
        if self.quote:
            return "quote"
        return "paragraph"

    def _in_tiny(self) -> bool:
        return bool(self.stack) and self.stack[-1][2]

    def flush(self) -> None:
        runs = _squash(self.runs)
        self.runs = []
        if runs and any(r.text.strip() for r in runs):
            self.blocks.append(Block(self._kind(), runs))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        style = (values.get("style") or "").lower().replace(" ", "")
        hides = tag in _DROP or "hidden" in values or bool(_HIDDEN.search(style))
        if tag in _VOID:
            if tag in ("br", "hr") and not self.hidden:
                self.flush()
            return
        self.stack.append((tag, hides, _tiny(style, self._in_tiny())))
        if hides:
            self.hidden += 1
        if self.hidden:
            return
        if tag in _BREAK or tag in _HEADINGS or tag in ("li", "blockquote", "td", "th"):
            self.flush()
        if tag in _HEADINGS:
            self.heading += 1
        elif tag == "li":
            self.item += 1
        elif tag == "blockquote":
            self.quote += 1
        elif tag == "tr":
            self.rows.append(_Row(len(self.blocks)))
        elif tag in ("td", "th") and self.rows:
            self.rows[-1].cell = len(self.blocks)
        elif tag == "a":
            self.href = _safe(values.get("href"))

    def handle_endtag(self, tag: str) -> None:
        if tag in _VOID or not any(t == tag for t, _, _ in self.stack):
            return
        while self.stack:
            open_tag, hid, _ = self.stack.pop()
            if hid:
                self.hidden -= 1
            elif not self.hidden:
                self._close(open_tag)
            if open_tag == tag:
                break

    def _close(self, tag: str) -> None:
        if tag in _BREAK or tag in _HEADINGS or tag in ("li", "blockquote", "td", "th"):
            self.flush()
        if tag in _HEADINGS:
            self.heading = max(0, self.heading - 1)
        elif tag == "li":
            self.item = max(0, self.item - 1)
        elif tag == "blockquote":
            self.quote = max(0, self.quote - 1)
        elif tag == "a":
            self.href = None
        elif tag in ("td", "th") and self.rows and self.rows[-1].cell is not None:
            row = self.rows[-1]
            assert row.cell is not None  # noqa: S101 - checked above
            row.cells.append((row.cell, len(self.blocks)))
            row.cell = None
        elif tag == "tr" and self.rows:
            self._pair(self.rows.pop())

    def _pair(self, row: _Row) -> None:
        """A row of two short cells becomes a label with its value (MIN-014.b)."""
        filled = [(a, b) for a, b in row.cells if b > a]
        if len(filled) != 2 or any(b - a != 1 for a, b in filled):
            return
        if filled[0][0] != row.start or filled[1][1] != len(self.blocks):
            return
        label, value = self.blocks[filled[0][0]], self.blocks[filled[1][0]]
        if label.kind != "paragraph" or value.kind != "paragraph":
            return
        words = label.text.strip().rstrip(":").strip()
        if len(words) > _LABEL or any(r.href for r in label.runs):
            return
        self.blocks[row.start :] = [Block("pair", value.runs, words)]

    def handle_data(self, data: str) -> None:
        if not self.hidden and not self._in_tiny():
            self.runs.append(Run(data, self.href))


def _from_html(html: str) -> list[Block]:
    reader = _Reader()
    reader.feed(html)
    reader.close()
    reader.flush()
    return reader.blocks


def _links(line: str) -> list[Run]:
    """A text line with ``words (address)``, ``words <address>`` and bare addresses as links."""
    runs: list[Run] = []
    rest = line
    while rest:
        named = _NAMED.search(rest)
        bare = _URL.search(rest)
        if named and (bare is None or named.start(1) <= bare.start()):
            before = rest[: named.start()]
            href = named.group(1).rstrip(".,;:!?")
            words = before.strip()
            if words and len(words) <= 60:
                runs.append(Run(before[: len(before) - len(before.lstrip())]))
                runs.append(Run(words, href))
            else:
                runs.append(Run(before + " "))
                runs.append(Run(site(href), href))
            rest = rest[named.end() :]
        elif bare:
            href = bare.group(0).rstrip(".,;:!?")
            runs.append(Run(rest[: bare.start()]))
            runs.append(Run(site(href), href))
            rest = rest[bare.start() + len(href) :]
        else:
            runs.append(Run(rest))
            rest = ""
    return runs


def _from_text(text: str) -> list[Block]:
    blocks: list[Block] = []
    for part in re.split(r"\n\s*\n", _clean(text).replace("\r\n", "\n")):
        lines = [line.rstrip() for line in part.split("\n") if line.strip()]
        para: list[Run] = []
        for line in lines:
            if _ITEM.match(line):
                if para:
                    blocks.append(Block("paragraph", _squash(para)))
                    para = []
                blocks.append(Block("item", _squash(_links(_ITEM.sub("", line)))))
                continue
            quoted = line.lstrip().startswith(">")
            if quoted:
                blocks.append(Block("quote", _squash(_links(line.lstrip().lstrip("> ")))))
                continue
            if para:
                para.append(Run("\n"))
            para.extend(_links(line))
        if para:
            runs = _squash_lines(para)
            if runs:
                blocks.append(Block("paragraph", runs))
    return [b for b in blocks if b.runs]


def _squash_lines(runs: list[Run]) -> tuple[Run, ...]:
    """Like :func:`_squash`, but keeps the line breaks of a text paragraph."""
    out: list[Run] = []
    for run in runs:
        text = run.text if run.text == "\n" else re.sub(r"[ \t]+", " ", run.text)
        if not text:
            continue
        if out and out[-1].href == run.href and run.href is None:
            out[-1] = Run(out[-1].text + text)
        else:
            out.append(Run(text, run.href))
    cleaned = [Run(re.sub(r" ?\n ?", "\n", r.text), r.href) for r in out]
    if cleaned and cleaned[0].href is None:
        cleaned[0] = Run(cleaned[0].text.lstrip(), None)
    if cleaned and cleaned[-1].href is None:
        cleaned[-1] = Run(cleaned[-1].text.rstrip(), None)
    return tuple(r for r in cleaned if r.text)


def _same(a: str, b: str) -> bool:
    def norm(s: str) -> str:
        return re.sub(r"[\W_]+", " ", s.casefold()).strip()

    return bool(norm(a)) and norm(a) == norm(b)


def tidy(blocks: list[Block], subject: str) -> list[Block]:
    """Leave out empty blocks, repeated neighbours and blocks at the top that repeat the subject."""
    kept: list[Block] = []
    for block in blocks:
        if not block.text.strip() and block.kind != "pair":
            continue
        if kept and kept[-1] == block:
            continue
        kept.append(block)
    top = [b for b in kept[:_TOP] if b.kind != "pair" and _same(b.text, subject)]
    return [b for b in kept if not any(b is t for t in top)]


def read(html: str | None, text: str | None, subject: str) -> list[Block]:
    """The mail for reading: from its HTML part when there is one, else from its text part."""
    if html is not None and html.strip():
        blocks = tidy(_from_html(html), subject)
        if blocks:
            return blocks
    return tidy(_from_text(text or ""), subject)
