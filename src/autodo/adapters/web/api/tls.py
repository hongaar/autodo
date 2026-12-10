"""The certificate's fingerprint for the ``/tls`` screen (CTR-004.c), without a session."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import APIRouter, Depends

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts.tls import Certificate

if TYPE_CHECKING:
    from autodo.adapters.web.app import Web

router = APIRouter()
WebApp = Annotated["Web", Depends(_deps.web)]


@router.get("/tls", response_model=Certificate)
def certificate(web: WebApp) -> Certificate:
    runtime = web.context.runtime
    if runtime is None:
        raise ApiError(404, "not_found")
    return Certificate(fingerprint=runtime.fingerprint)
