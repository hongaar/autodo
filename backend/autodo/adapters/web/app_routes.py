"""Serving the app at the root (API-007, UIX-022, UIX-023).

``npm run build`` in ``frontend/`` writes the app into ``built/``. A built file is served as it
is; any other path is the entry page, so a reload on a screen's address opens that screen. The
entry page gets the user's theme and the language on its root element, so it never flashes in
the other theme and needs no inline script (WEB-003).
"""

from __future__ import annotations

import html
import mimetypes
import re
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
)
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web.phone import asset_links as app_link_statement
from autodo.adapters.web.returns import RETURNS

if TYPE_CHECKING:
    from autodo.adapters.web.app import Web

OPEN = ("login", "recovery", "tls")
"""Screens that need no session (CFG-021, CTR-004.c); ``setup`` only while unclaimed (CFG-020)."""
ROOT_TAG = re.compile(r"<html[^>]*>", re.IGNORECASE)
NOT_BUILT = "The app is not built. Run `npm run build` in frontend/."  # text-ok: for developers


def safe_next(target: str) -> str | None:
    """``target`` when it is an address of the app, else ``None`` (no open redirect).
    Never an open page such as the login itself, so a login always leaves it. Of the API, only
    the addresses a sign-in elsewhere comes back to (API-010.b)."""
    path = target.split("?")[0]
    if (
        target.startswith("/")
        and path.strip("/") not in (*OPEN, "setup")
        and (path in RETURNS or not target.startswith(("//", "/api/")))
        and "\\" not in target
        and "//" not in target
    ):
        return target
    return None


def browser_language(accept: str | None) -> str:
    """Dutch when the browser prefers ``nl`` over English, else English (LNG-001.c)."""
    for part in (accept or "").split(","):
        tag = part.split(";")[0].strip().lower()
        if tag.startswith("nl"):
            return "nl"
        if tag.startswith("en"):
            return "en"
    return "en"


def entry_page(
    index: Path,
    language: str,
    theme: str | None,
    text: str | None = None,
    motion: str | None = None,
) -> str:
    page = index.read_text(encoding="utf-8")
    attrs = f'lang="{html.escape(language)}"'
    if theme in ("light", "dark"):
        attrs += f' data-theme="{theme}"'
    if text == "large":
        attrs += ' data-text="large"'
    if motion == "off":
        attrs += ' data-motion="off"'
    return ROOT_TAG.sub(f"<html {attrs}>", page, count=1)


def routes(app: FastAPI, web: Web, built: Path) -> None:
    instance = web.instance
    root = built.resolve()

    @app.get("/.well-known/assetlinks.json")
    def asset_links() -> Response:  # pyright: ignore[reportUnusedFunction]
        """The Android app may use this site's passkeys (WEB-008)."""
        return JSONResponse(app_link_statement())

    @app.get("/{path:path}")
    def page(request: Request, path: str) -> Response:  # pyright: ignore[reportUnusedFunction]
        index = root / "index.html"
        target = (root / path).resolve()
        if path and target.is_file() and target.is_relative_to(root) and target != index:
            kind = mimetypes.guess_type(target.name)[0]
            response = FileResponse(target, media_type=kind)
            if path.startswith("assets/"):
                response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            return response
        if path.startswith(("api/", "assets/")):
            raise StarletteHTTPException(404)
        screen = path.strip("/")
        theme: str | None = None
        text: str | None = None
        motion: str | None = None
        if not instance.claimed():
            language = browser_language(request.headers.get("accept-language"))
        elif screen == "setup":
            raise StarletteHTTPException(404)
        else:
            language = instance.language()
            if screen not in OPEN:
                user = web.user(request)
                if user is None:
                    here = "/" + path + (f"?{request.url.query}" if request.url.query else "")
                    return RedirectResponse(f"/login?next={quote(here, safe='/')}", status_code=303)
                theme = instance.theme(user)
                text, motion = instance.look(user)
        if not index.is_file():
            return PlainTextResponse(NOT_BUILT, status_code=503)
        return HTMLResponse(entry_page(index, language, theme, text, motion))
