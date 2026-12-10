"""Errors of the API as stable codes, never sentences (API-003). The frontend holds the texts."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from fastapi.responses import JSONResponse

FIELD_CODES = {
    "missing": "missing",
    "string_too_long": "too_long",
    "string_too_short": "too_short",
    "too_long": "too_long",
    "too_short": "too_short",
    "literal_error": "unknown",
    "enum": "unknown",
    "greater_than": "too_small",
    "greater_than_equal": "too_small",
    "less_than": "too_large",
    "less_than_equal": "too_large",
}
"""Pydantic's error types mapped to the API's field codes; anything else is ``wrong_type``
for parsing errors and ``invalid`` otherwise."""


class ApiError(Exception):
    """An answer with an error code: ``raise ApiError(404, "not_found")``."""

    def __init__(
        self,
        status: int,
        code: str,
        fields: Mapping[str, str] | None = None,
        detail: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.fields = dict(fields or {})
        self.detail = None if detail is None else dict(detail)
        """Numbers and keys the frontend needs to say why, never a sentence (SET-012)."""


def body(
    code: str, fields: Mapping[str, str] | None = None, detail: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    error: dict[str, Any] = {"code": code}
    if fields:
        error["fields"] = dict(fields)
    if detail is not None:
        error["detail"] = dict(detail)
    return {"error": error}


def answer(
    status: int,
    code: str,
    fields: Mapping[str, str] | None = None,
    detail: Mapping[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(body(code, fields, detail), status_code=status)


def field_code(kind: str) -> str:
    if kind in FIELD_CODES:
        return FIELD_CODES[kind]
    if kind.endswith(("_type", "_parsing")):
        return "wrong_type"
    return "invalid"


def fields_of(errors: Sequence[Any]) -> dict[str, str]:
    """``{"area": "wrong_type"}`` from FastAPI's validation errors: the last part of each place."""
    found: dict[str, str] = {}
    for error in errors:
        place = [str(p) for p in error.get("loc", ()) if p not in ("body", "query", "path")]
        name = place[-1] if place else "body"
        found.setdefault(name, field_code(str(error.get("type", ""))))
    return found
