"""The JSON API of the new app under ``/api`` (ADR 0018, platform/web-api).

A driving adapter like the page routes: endpoints call the instance's services and hold no
logic (P6). Every module of this package whose name does not start with ``_`` and that has a
``router`` is mounted, so a screen adds ``api/<name>.py`` and ``api/contracts/<name>.py`` and
edits no shared list (design D1).
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import TYPE_CHECKING

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web.api import _errors

if TYPE_CHECKING:
    from autodo.adapters.web.app import Web

STATUS_CODES = {400: "bad_request", 404: "not_found", 405: "not_allowed", 409: "conflict"}


def modules() -> list[str]:
    """The names of the endpoint modules, one per screen."""
    return sorted(
        m.name for m in pkgutil.iter_modules(__path__) if not m.name.startswith("_") and not m.ispkg
    )


def build(web: Web) -> FastAPI:
    """The API as its own app, mounted at ``/api``: its own errors, the page's middleware."""
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    api.state.web = web
    for name in modules():
        module = importlib.import_module(f"{__name__}.{name}")
        router = getattr(module, "router", None)
        if router is not None:
            api.include_router(router)

    @api.exception_handler(_errors.ApiError)
    async def _api_error(_request: Request, exc: _errors.ApiError) -> Response:  # pyright: ignore[reportUnusedFunction]
        return _errors.answer(exc.status, exc.code, exc.fields, exc.detail)

    @api.exception_handler(RequestValidationError)
    async def _invalid(_request: Request, exc: RequestValidationError) -> Response:  # pyright: ignore[reportUnusedFunction]
        return _errors.answer(422, "invalid", _errors.fields_of(exc.errors()))

    @api.exception_handler(StarletteHTTPException)
    async def _http(_request: Request, exc: StarletteHTTPException) -> Response:  # pyright: ignore[reportUnusedFunction]
        return _errors.answer(exc.status_code, STATUS_CODES.get(exc.status_code, "failed"))

    return api
