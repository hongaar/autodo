"""The docs for people who use autodo (WWW-012): ``site/docs/<slug>.md``, one article each.

An article starts with ``# Title`` and a first paragraph that sums it up. Every ``##`` and ``###``
heading gets an id: the one written as ``{#id}`` at its end, else one made from its words. The app
links to ``autodo.now/docs/<slug>#<id>``; :func:`check_links` fails the build when such a link
names an article or an id that doesn't exist.

An article can follow the reader's choices, without a script (WWW-014)::

    ::: choose Services on the NAS
    - [always] **autodo**: that's me.
    - [x] ollama: **Ollama**: ticked when the page opens.
    - [ ] bridge: **Proton Bridge**: not ticked.
    :::

    ::: with bridge
    Anything here, headings too, shows only while bridge is ticked.
    :::

The same ``::: with <name>`` and ``:::`` lines work inside a code block, around whole lines of it.
``site.css`` hides what isn't ticked, with one rule per name.

A long code block can start closed, behind a button with its own words (WWW-016): write
``fold Show script`` after the backticks that open it. A click on the opened text selects it all.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from bs4 import BeautifulSoup
from markdown_it import MarkdownIt
from markdown_it.common.utils import escapeHtml
from markdown_it.renderer import RendererHTML
from markdown_it.rules_block import StateBlock
from markdown_it.rules_core import StateCore
from markdown_it.token import Token
from markdown_it.utils import EnvType, OptionsDict

from tools.site.inputs import InputError

_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_EXPLICIT = re.compile(r"\s*\{#([a-z0-9]+(?:-[a-z0-9]+)*)\}\s*$")
_CHOOSE = re.compile(r"^::: choose (\S.*)$")
_WITH = re.compile(r"^::: with ([a-z]+)$")
_FOLD = re.compile(r"^fold (\S.*)$")
_CHOICE = re.compile(r"^- \[(always|x| )\] (?:([a-z]+): )?(\*\*.+)$")
_END = ":::"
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
    #: The choice this heading's section shows with, if it is part of one.
    needs: str | None = None


@dataclass(frozen=True)
class Article:
    slug: str
    title: str
    summary: str
    html: str
    headings: tuple[Heading, ...]
    choices: tuple[str, ...] = ()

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


def _line(state: StateBlock, n: int) -> str:
    return state.src[state.bMarks[n] + state.tShift[n] : state.eMarks[n]].rstrip()


def _choices(state: StateBlock, start: int, end: int, silent: bool) -> bool:
    """Block rule for ``::: choose <label>`` and ``::: with <name>``, up to the next ``:::``."""
    opening = _line(state, start)
    if not opening.startswith(_END):
        return False
    choose, shown = _CHOOSE.match(opening), _WITH.match(opening)
    if not (choose or shown):
        raise InputError(f"{opening!r} opens or closes nothing")
    if silent:
        return True
    stop = next((n for n in range(start + 1, end) if _line(state, n) == _END), None)
    if stop is None:
        raise InputError(f"{opening!r} is never closed with ':::'")
    if shown:
        name = shown.group(1)
        state.env.setdefault("used", set()).add(name)
        state.push("with_open", "div", 1).attrs = {"data-with": name}
        line_max, state.lineMax = state.lineMax, stop
        state.md.block.tokenize(state, start + 1, stop)
        state.lineMax = line_max
        state.push("with_close", "div", -1)
    elif choose:
        lines = [_line(state, n) for n in range(start + 1, stop)]
        state.push("html_block", "", 0).content = _picker(state, choose.group(1), lines)
    state.line = stop + 1
    return True


def _picker(state: StateBlock, label: str, lines: Sequence[str]) -> str:
    """The checkboxes of a ``::: choose`` block. Plain inputs: the stylesheet does the rest."""
    boxes: list[str] = []
    names: list[str] = state.env.setdefault("choices", [])
    for line in lines:
        m = _CHOICE.match(line)
        if not m or (m.group(1) == "always") == bool(m.group(2)):
            raise InputError(f"{line!r} is not a choice like '- [x] name: **Name**: what it does'")
        ticked, name, text = m.groups()
        if name in names:
            raise InputError(f"two choices are called {name!r}")
        if name:
            names.append(name)
        attrs = f' id="with-{name}"' if name else " disabled"
        attrs += "" if ticked == " " else " checked"
        words = state.md.renderInline(text)
        boxes.append(f'<label><input type="checkbox"{attrs}><span>{words}</span></label>\n')
    legend = f'<legend class="sr">{escapeHtml(label)}</legend>\n'
    return f'<fieldset class="choices" data-choices>\n{legend}{"".join(boxes)}</fieldset>\n'


def _fence(
    self: RendererHTML, tokens: Sequence[Token], idx: int, options: OptionsDict, env: EnvType
) -> str:
    """A code block. Lines between ``::: with <name>`` and ``:::`` get a span of their own, and
    ``fold <words>`` after the opening fence puts the block behind a button with those words."""
    out: list[str] = []
    opened: str | None = None
    for line in tokens[idx].content.splitlines():
        shown = _WITH.match(line)
        if shown and opened is None:
            opened = line
            env.setdefault("used", set()).add(shown.group(1))
            out.append(f'<span data-with="{shown.group(1)}">')
        elif line == _END and opened is not None:
            opened = None
            out.append("</span>")
        elif line.startswith(_END):
            raise InputError(f"{line!r} opens or closes nothing in a code block")
        else:
            out.append(escapeHtml(line) + "\n")
    if opened is not None:
        raise InputError(f"{opened!r} is never closed with ':::'")
    block = f"<pre><code>{''.join(out)}</code></pre>\n"
    fold = _FOLD.match(tokens[idx].info.strip())
    if not fold:
        return block
    words = f"<summary>{escapeHtml(fold.group(1))}</summary>"
    return f'<details class="fold">\n{words}\n{block}</details>\n'


def markdown() -> MarkdownIt:
    """CommonMark with tables; no raw HTML and no images, so an article loads nothing (WWW-007)."""
    md = MarkdownIt("commonmark", {"html": False}).enable("table").disable("image")
    md.core.ruler.before("inline", "heading_ids", _ids)
    md.block.ruler.before(
        "fence", "choices", _choices, {"alt": ["paragraph", "reference", "blockquote", "list"]}
    )
    md.add_render_rule("fence", _fence)
    return md


def _article(md: MarkdownIt, path: Path) -> Article:
    try:
        return _read(md, path)
    except InputError as exc:
        raise InputError(f"docs/{path.name}: {exc}") from exc


def _read(md: MarkdownIt, path: Path) -> Article:
    text = path.read_text(encoding="utf-8")
    first, _, rest = text.partition("\n")
    if not first.startswith("# "):
        raise InputError("the first line must be '# Title'")
    env: dict[str, object] = {}
    tokens = md.parse(rest, env)
    if any(t.type == "heading_open" and t.tag == "h1" for t in tokens):
        raise InputError("only the first line may be a '# ' heading")
    if not tokens or tokens[0].type != "paragraph_open":
        raise InputError("the title must be followed by a one-paragraph summary")
    summary = tokens[1].content
    headings: list[Heading] = []
    seen: set[str] = set()
    needs: str | None = None
    for i, token in enumerate(tokens):
        if token.type in ("with_open", "with_close"):
            needs = str(token.attrGet("data-with")) if token.nesting == 1 else None
        if token.type == "heading_open" and token.tag in ("h2", "h3"):
            anchor = str(token.attrGet("id"))
            if not anchor:
                raise InputError("a heading has no words to make an id from")
            if anchor in seen:
                raise InputError(f"two headings have the id {anchor!r}")
            seen.add(anchor)
            headings.append(Heading(int(token.tag[1]), anchor, tokens[i + 1].content, needs))
    html = md.renderer.render(tokens, md.options, env)
    choices = tuple(cast(list[str], env.get("choices", [])))
    unknown = sorted(cast(set[str], env.get("used") or set[str]()) - set(choices))
    if unknown:
        raise InputError(f"'::: with {unknown[0]}' names no choice of this article")
    return Article(path.stem, first[2:].strip(), summary, html, tuple(headings), choices)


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


def check_choices(articles: Iterable[Article], css: str) -> list[str]:
    """WWW-014: the stylesheet hides what isn't ticked, so it needs a rule for every choice."""
    return [
        f"site.css: no rule hides [data-with={name}] while #with-{name} isn't ticked ({a.path})"
        for a in articles
        for name in a.choices
        if f'.columns:has(#with-{name}:not(:checked)) [data-with="{name}"]' not in css
    ]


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
