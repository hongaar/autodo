"""The calendar feed: a calendar app subscribes to it with its secret link (CAL-001, CAL-002)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse, Response

if TYPE_CHECKING:
    from autodo.adapters.web.app import Web

LOCKED = "The app is locked. Log in once to unlock it."  # text-ok: read by calendar apps


def routes(app: FastAPI, web: Web) -> None:
    @app.get("/calendar/{name}")
    def calendar_feed(request: Request, name: str) -> Response:  # pyright: ignore[reportUnusedFunction]
        instance = web.instance
        if not instance.unlocked:
            return PlainTextResponse(LOCKED, 503)
        client = request.client.host if request.client else None
        base = str(request.base_url).rstrip("/")
        found = instance.calendar.fetch(name.removesuffix(".ics"), client, base)
        if found is None:
            return PlainTextResponse("Not found", 404)  # text-ok
        return Response(found, media_type="text/calendar; charset=utf-8")
