"""The docs for people who use autodo (WWW-012): ``site/docs/<slug>.md``, one article each.

An article starts with ``# Title`` and a first paragraph that sums it up. Every ``##`` and ``###``
heading gets an id: the one written as ``{#id}`` at its end, else one made from its words. The app
links to ``autodo.now/docs/<slug>#<id>``; :func:`check_links` fails the build when such a link
names an article or an id that doesn't exist.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from bs4 import BeautifulSoup
from markdown_it import MarkdownIt
from markdown_it.rules_core import StateCore

from tools.site.inputs import InputError

_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_EXPLICIT = re.compile(r"\s*\{#([a-z0-9]+(?:-[a-z0-9]+)*)\}\s*$")
#: A link to the docs, with or without https://, as the app writes it in code and texts.
DOC_LINK = re.compile(r"autodo\.now/docs(?:/([a-z0-9-]+))?/?(?:#([A-Za-z0-9_-]+))?")
#: Where the app's own links live: the screens and the backend's messages.
APP_SOURCES = (Path("frontend/src"), Path("backend/autodo"))
_APP_SUFFIXES = {".py", ".ts", ".tsx", ".json"}


@dataclass(frozen=True)
class Heading:
    level: int
    id: str
    text: str


@dataclass(frozen=True)
class Article:
    slug: str
    title: str
    summary: str
    html: str
    headings: tuple[Heading, ...]

    @property
    def path(self) -> str:
        return f"docs/{self.slug}/index.html"

    @property
    def url(self) -> str:
        return f"/docs/{self.slug}/"


def heading_id(text: str) -> str:
    """The id of a heading without an explicit ``{#id}``: its words, lowercase, joined by ``-``."""
    words = re.sub(r"[^a-z0-9]+", "-", re.sub(r"[`*_]", "", text.lower()))
    return words.strip("-")


def _ids(state: StateCore) -> None:
    """Core rule, before inline parsing: give each h2 and h3 its id, and drop a ``{#id}`` suffix."""
    tokens = state.tokens
    for i, token in enumerate(tokens):
        if token.type != "heading_open" or token.tag not in ("h2", "h3"):
            continue
        inline = tokens[i + 1]
        m = _EXPLICIT.search(inline.content)
        if m:
            inline.content = inline.content[: m.start()]
            token.attrSet("id", m.group(1))
        else:
            token.attrSet("id", heading_id(inline.content))


def markdown() -> MarkdownIt:
    """CommonMark with tables; no raw HTML and no images, so an article loads nothing (WWW-007)."""
    md = MarkdownIt("commonmark", {"html": False}).enable("table").disable("image")
    md.core.ruler.before("inline", "heading_ids", _ids)
    return md


def _article(md: MarkdownIt, path: Path) -> Article:
    text = path.read_text(encoding="utf-8")
    first, _, rest = text.partition("\n")
    if not first.startswith("# "):
        raise InputError(f"docs/{path.name}: the first line must be '# Title'")
    tokens = md.parse(rest)
    if any(t.type == "heading_open" and t.tag == "h1" for t in tokens):
        raise InputError(f"docs/{path.name}: only the first line may be a '# ' heading")
    if not tokens or tokens[0].type != "paragraph_open":
        raise InputError(f"docs/{path.name}: the title must be followed by a one-paragraph summary")
    summary = tokens[1].content
    headings: list[Heading] = []
    seen: set[str] = set()
    for i, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag in ("h2", "h3"):
            anchor = str(token.attrGet("id"))
            if not anchor:
                raise InputError(f"docs/{path.name}: a heading has no words to make an id from")
            if anchor in seen:
                raise InputError(f"docs/{path.name}: two headings have the id {anchor!r}")
            seen.add(anchor)
            headings.append(Heading(int(token.tag[1]), anchor, tokens[i + 1].content))
    html = md.renderer.render(tokens, md.options, {})
    return Article(path.stem, first[2:].strip(), summary, html, tuple(headings))


def load_docs(folder: Path) -> list[Article]:
    """The articles in the order ``docs.toml`` lists them. Every listed file must exist, and every
    ``.md`` file must be listed."""
    index = folder / "docs.toml"
    if not index.is_file():
        return []
    order: object = tomllib.loads(index.read_text(encoding="utf-8")).get("articles")
    names = cast(list[object], order) if isinstance(order, list) else []
    if not names or not all(isinstance(s, str) for s in names):
        raise InputError("docs/docs.toml: articles must be a list of article names")
    slugs = [str(s) for s in names]
    for slug in slugs:
        if not _SLUG.match(slug):
            raise InputError(f"docs/docs.toml: {slug!r} is not lowercase words joined by '-'")
        if not (folder / f"{slug}.md").is_file():
            raise InputError(f"docs/docs.toml: lists {slug!r}, but docs/{slug}.md doesn't exist")
    unlisted = sorted(p.stem for p in folder.glob("*.md") if p.stem not in slugs)
    if unlisted:
        raise InputError(f"docs/docs.toml: doesn't list {', '.join(unlisted)}")
    md = markdown()
    return [_article(md, folder / f"{slug}.md") for slug in slugs]


def app_links(roots: Iterable[Path]) -> list[tuple[str, str | None, str | None]]:
    """Every link to the docs in the app's source: ``(file:line, article, anchor)``."""
    found: list[tuple[str, str | None, str | None]] = []
    for root in roots:
        for path in sorted(p for p in root.rglob("*") if p.suffix in _APP_SUFFIXES):
            if "node_modules" in path.parts or not path.is_file():
                continue
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            for n, line in enumerate(lines, 1):
                for m in DOC_LINK.finditer(line):
                    found.append((f"{path.as_posix()}:{n}", m.group(1), m.group(2)))
    return found


def _ids_in(html: str) -> set[str]:
    soup = BeautifulSoup(html, "html.parser")
    return {str(tag.get("id")) for tag in soup.find_all(id=True)}


def check_links(
    files: dict[str, bytes], links: Iterable[tuple[str, str | None, str | None]]
) -> list[str]:
    """Problems with links to the docs: an article not built, or an anchor it doesn't have."""
    problems: list[str] = []
    for where, slug, anchor in links:
        page = f"docs/{slug}/index.html" if slug else "docs/index.html"
        target = f"autodo.now/docs/{slug or ''}" + (f"#{anchor}" if anchor else "")
        if page not in files:
            problems.append(f"{where}: links to {target}, but there is no such article")
        elif anchor and anchor not in _ids_in(files[page].decode()):
            problems.append(f"{where}: links to {target}, but that article has no #{anchor}")
    return problems


def site_links(files: dict[str, bytes]) -> list[tuple[str, str | None, str | None]]:
    """Links from one site page to the docs (``/docs/...``), checked like the app's."""
    found: list[tuple[str, str | None, str | None]] = []
    for name, data in sorted(files.items()):
        if not name.endswith(".html"):
            continue
        soup = BeautifulSoup(data.decode(), "html.parser")
        for a in soup.find_all("a", href=True):
            href = str(a["href"])
            if not href.startswith("/docs"):
                continue
            m = re.match(r"^/docs(?:/([a-z0-9-]+))?/?(?:#([A-Za-z0-9_-]+))?$", href)
            found.append((name, m.group(1), m.group(2)) if m else (name, href, None))
    return found
