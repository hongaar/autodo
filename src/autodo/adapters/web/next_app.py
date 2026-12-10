"""Serving the new app under ``/next/`` (API-001, UIX-022, UIX-023, design D2).

``npm run build`` in ``frontend/`` writes the app into ``next/``. A built file is served as it
is; any other path is the entry page, so a reload on a screen's address opens that screen. The
entry page gets the user's theme and the language on its root element, so it never flashes in
the other theme and needs no inline script (WEB-003).
"""

from __future__ import annotations

import html
import mimetypes
import re
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
)
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web.app import LoginRequired, Web

PREFIX = "/next"
OPEN = ("login", "recovery")
"""Pages of the new app that need no session (CFG-021); ``setup`` only while unclaimed (CFG-020)."""
ROOT_TAG = re.compile(r"<html[^>]*>", re.IGNORECASE)
NOT_BUILT = (
    "The new app is not built. Run `npm run build` in frontend/."  # text-ok: a note for developers
)


def safe_next(target: str) -> str | None:
    """``target`` when it is an address of the new app, else ``None`` (no open redirect)."""
    if (
        (target == PREFIX or target.startswith(PREFIX + "/"))
        and "//" not in target
        and "\\" not in target
    ):
        return target
    return None


def entry_page(index: Path, language: str, theme: str | None) -> str:
    page = index.read_text(encoding="utf-8")
    attrs = f'lang="{html.escape(language)}"'
    if theme in ("light", "dark"):
        attrs += f' data-theme="{theme}"'
    return ROOT_TAG.sub(f"<html {attrs}>", page, count=1)


def routes(app: FastAPI, web: Web, built: Path) -> None:
    instance = web.instance
    root = built.resolve()

    @app.get(PREFIX)
    def bare() -> Response:  # pyright: ignore[reportUnusedFunction]
        return RedirectResponse(PREFIX + "/", status_code=307)

    @app.get(PREFIX + "/{path:path}")
    def page(request: Request, path: str) -> Response:  # pyright: ignore[reportUnusedFunction]
        index = root / "index.html"
        if not index.is_file():
            return PlainTextResponse(NOT_BUILT, status_code=503)
        target = (root / path).resolve()
        if path and target.is_file() and target.is_relative_to(root) and target != index:
            kind = mimetypes.guess_type(target.name)[0]
            response = FileResponse(target, media_type=kind)
            if path.startswith("assets/"):
                response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            return response
        page_name = path.strip("/")
        if page_name == "setup":
            if instance.claimed():
                raise StarletteHTTPException(404)
            return HTMLResponse(entry_page(index, instance.language(), None))
        if page_name in OPEN:
            return HTMLResponse(entry_page(index, instance.language(), None))
        try:
            viewer = web.viewer(request)
        except LoginRequired:
            where = quote(f"{PREFIX}/{path}", safe="/")
            return RedirectResponse(f"{PREFIX}/login?next={where}", status_code=303)
        return HTMLResponse(entry_page(index, instance.language(), viewer.theme))
