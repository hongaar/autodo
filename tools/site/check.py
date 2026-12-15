"""Checks on the rendered site (WWW-007, WWW-008). Each returns problems as ``<page>: <what>``."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup, Tag

CSP = (
    "default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; "
    "base-uri 'none'; form-action 'none'"
)
NAV = ("/", "/#install", "/docs/", "/changelog/")
_FORBIDDEN = ("script", "style", "iframe", "object", "embed", "form", "base")
_ASSETS: dict[str, tuple[str, ...]] = {
    "link": ("href",),
    "img": ("src", "srcset"),
    "source": ("src", "srcset"),
    "video": ("src", "poster"),
    "audio": ("src",),
    "track": ("src",),
    "use": ("href", "xlink:href"),
    "image": ("href", "xlink:href"),
}
_CSS_URL = re.compile(
    r"""@import\s+(?:url\()?\s*['"]?([^'")\s;]+)|url\(\s*['"]?([^'")\s]+)""", re.I
)


def off_site(url: str) -> bool:
    """Not a path on this site: another origin, a protocol-relative URL, a data: URL."""
    u = url.strip().lower()
    return u.startswith("//") or bool(re.match(r"^[a-z][a-z0-9+.-]*:", u))


def _tags(soup: BeautifulSoup) -> list[Tag]:
    return list(soup.find_all(True))


def check_policy(page: str, html: str) -> list[str]:
    """WWW-007: the CSP is there, and nothing runs or loads from elsewhere."""
    soup = BeautifulSoup(html, "html.parser")
    problems: list[str] = []
    metas = list(soup.find_all("meta"))
    policies = [
        str(m.get("content", ""))
        for m in metas
        if str(m.get("http-equiv", "")).lower() == "content-security-policy"
    ]
    if policies != [CSP]:
        problems.append(f"{page}: content security policy missing or not exactly {CSP!r}")
    for tag in _tags(soup):
        if tag.name in _FORBIDDEN:
            problems.append(f"{page}: <{tag.name}> element is not allowed")
        for attr in tag.attrs:
            if attr == "style" or attr.lower().startswith("on"):
                problems.append(f"{page}: {attr}= attribute on <{tag.name}> is not allowed")
        for attr in _ASSETS.get(tag.name, ()):
            value = tag.get(attr)
            urls = [u.split()[0] for u in str(value).split(",") if u.strip()] if value else []
            problems += [
                f"{page}: <{tag.name}> loads {u} from another origin" for u in urls if off_site(u)
            ]
    return problems


def check_css(name: str, css: str) -> list[str]:
    urls = [a or b for a, b in _CSS_URL.findall(css)]
    return [f"{name}: loads {u} from another origin" for u in urls if off_site(u)]


def check_structure(page: str, html: str) -> list[str]:
    """WWW-008: language, one h1, landmarks, a skip link first, the navigation."""
    soup = BeautifulSoup(html, "html.parser")
    problems: list[str] = []
    root = soup.find("html")
    if not isinstance(root, Tag) or root.get("lang") != "en":
        problems.append(f'{page}: <html lang="en"> missing')
    if len(soup.find_all("h1")) != 1:
        problems.append(f"{page}: needs exactly one <h1>")
    for landmark in ("header", "nav", "main", "footer"):
        if not soup.find(landmark):
            problems.append(f"{page}: <{landmark}> landmark missing")
    main = soup.find("main")
    first = soup.find(["a", "button", "input", "select", "textarea"])
    if not (
        isinstance(main, Tag)
        and isinstance(first, Tag)
        and first.get("href") == f"#{main.get('id')}"
    ):
        problems.append(f"{page}: the first focusable element must be a skip link to <main>")
    nav = soup.find("nav")
    hrefs: set[str] = (
        {str(a.get("href")) for a in nav.find_all("a")} if isinstance(nav, Tag) else set()
    )
    problems += [f"{page}: navigation has no link to {h}" for h in NAV if h not in hrefs]
    return problems
