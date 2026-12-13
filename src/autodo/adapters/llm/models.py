"""Model lists from AI services (CON-016, CON-019.b).

Each list is one GET to the service's own declared host (CON-002): ``/v1/models`` for Anthropic
and OpenAI-compatible servers, ``/api/v1/models`` for OpenRouter and LM Studio, which also say
which models make vectors. Errors name the HTTP status only, never the key (CON-003).
"""

from __future__ import annotations

import time
from decimal import Decimal, InvalidOperation
from typing import Any, cast
from urllib.parse import urlsplit, urlunsplit

import httpx2 as httpx

from autodo.adapters.llm.http import guarded_client
from autodo.ports.llm import (
    HostRefused,
    ModelInfo,
    PriceSource,
    ProviderError,
    ProviderKind,
    Service,
    Unreachable,
)

ANTHROPIC_VERSION = "2023-06-01"
PER_MILLION_MICRO = 10**12
"""A price per token times this is micro-units per million tokens."""
HTTP_UNAUTHORIZED, HTTP_FORBIDDEN = 401, 403
REFUSED = "the service refused the key"


def _root(base_url: str) -> str:
    """The base URL without a trailing ``/v1``, ``/api/v1`` or ``/``."""
    parts = urlsplit(base_url.rstrip("/"))
    path = parts.path
    for tail in ("/api/v1", "/v1"):
        if path.endswith(tail):
            path = path[: -len(tail)]
            break
    return urlunsplit((parts.scheme, parts.netloc, path, "", ""))


def _price(value: Any) -> int | None:
    """A price per token, as OpenRouter gives it, in micro-units per million tokens."""
    try:
        price = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if price < 0:
        return None
    return int((price * PER_MILLION_MICRO).to_integral_value())


def _get(service: Service, url: str, headers: dict[str, str], timeout_s: float) -> Any:
    client, _guard = guarded_client(service.base_url, timeout_s, None)
    started = time.monotonic()
    try:
        with client:
            response = client.get(url, headers=headers)
    except HostRefused:
        raise
    except httpx.HTTPError as exc:
        ms = round((time.monotonic() - started) * 1000)
        raise Unreachable(f"could not reach {service.host} ({type(exc).__name__})", None, ms) from None
    if response.status_code in (HTTP_UNAUTHORIZED, HTTP_FORBIDDEN):
        raise ProviderError(f"{REFUSED} (HTTP {response.status_code})")
    if response.status_code >= 300:  # noqa: PLR2004 - any non-2xx answer
        raise ProviderError(f"the model list answered HTTP {response.status_code}")
    try:
        return response.json()
    except ValueError:
        raise ProviderError("the model list was not JSON") from None


def _items(body: Any) -> list[dict[str, Any]]:
    data: Any = body
    if isinstance(body, dict):
        found = cast(dict[str, Any], body)
        data = found.get("data", found.get("models"))
    if not isinstance(data, list):
        raise ProviderError("the model list held no models")
    items = [cast(dict[str, Any], d) for d in cast(list[Any], data) if isinstance(d, dict)]
    return [d for d in items if d.get("id") or d.get("key")]


def _dict(value: Any) -> dict[str, Any]:
    return cast(dict[str, Any], value) if isinstance(value, dict) else {}


def _anthropic(service: Service, timeout_s: float) -> list[ModelInfo]:
    headers = {"x-api-key": service.api_key or "", "anthropic-version": ANTHROPIC_VERSION}
    body = _get(service, _root(service.base_url) + "/v1/models?limit=1000", headers, timeout_s)
    return [
        ModelInfo(str(d["id"]), str(d.get("display_name") or d["id"])) for d in _items(body)
    ]


def _bearer(service: Service) -> dict[str, str]:
    return {"Authorization": f"Bearer {service.api_key}"} if service.api_key else {}


def _openrouter(service: Service, timeout_s: float) -> list[ModelInfo]:
    body = _get(service, _root(service.base_url) + "/api/v1/models", _bearer(service), timeout_s)
    found: list[ModelInfo] = []
    for d in _items(body):
        pricing = _dict(d.get("pricing"))
        price_in, price_out = _price(pricing.get("prompt")), _price(pricing.get("completion"))
        priced = price_in is not None and price_out is not None
        outputs: list[Any] = _dict(d.get("architecture")).get("output_modalities") or ["text"]
        found.append(
            ModelInfo(
                str(d["id"]),
                str(d.get("name") or d["id"]),
                embedding="embeddings" in outputs and "text" not in outputs,
                price_in_micro=price_in,
                price_out_micro=price_out,
                price_source=PriceSource.SERVICE if priced else PriceSource.UNKNOWN,
            )
        )
    return found


def _lm_studio(service: Service, timeout_s: float) -> list[ModelInfo] | None:
    """LM Studio's own list, which tells chat and embedding models apart; ``None`` elsewhere."""
    try:
        body = _get(service, _root(service.base_url) + "/api/v1/models", _bearer(service), timeout_s)
    except ProviderError:
        return None
    try:
        items = _items(body)
    except ProviderError:
        return None
    if not items or not any("type" in d for d in items):
        return None
    return [
        ModelInfo(
            str(d.get("key") or d["id"]),
            str(d.get("display_name") or d.get("key") or d["id"]),
            embedding=str(d.get("type")) in ("embedding", "embeddings"),
        )
        for d in items
        if str(d.get("type")) in ("llm", "vlm", "embedding", "embeddings")
    ]


def _openai(service: Service, timeout_s: float) -> list[ModelInfo]:
    if service.local:
        native = _lm_studio(service, timeout_s)
        if native is not None:
            return native
    body = _get(service, _root(service.base_url) + "/v1/models", _bearer(service), timeout_s)
    return [
        ModelInfo(str(d["id"]), str(d["id"]), embedding="embed" in str(d["id"]).lower())
        for d in _items(body)
    ]


def list_models(service: Service, timeout_s: float) -> list[ModelInfo]:
    """The models the service reports, priced only by the service itself (CON-016)."""
    kind = ProviderKind(service.kind)
    if kind is ProviderKind.ANTHROPIC:
        return _anthropic(service, timeout_s)
    if kind is ProviderKind.OPENROUTER:
        return _openrouter(service, timeout_s)
    return _openai(service, timeout_s)


def exchange_code(base_url: str, code: str, verifier: str, timeout_s: float) -> str:
    """POST the sign-in code and its verifier to OpenRouter for a key (CON-017)."""
    client, _guard = guarded_client(base_url, timeout_s, None)
    try:
        with client:
            response = client.post(
                base_url.rstrip("/") + "/auth/keys",
                json={"code": code, "code_verifier": verifier, "code_challenge_method": "S256"},
            )
    except HostRefused:
        raise
    except httpx.HTTPError as exc:
        raise Unreachable(f"could not reach OpenRouter ({type(exc).__name__})") from None
    if response.status_code >= 300:  # noqa: PLR2004 - any non-2xx answer
        raise ProviderError(f"the code was refused (HTTP {response.status_code})")
    try:
        key = response.json().get("key")
    except (ValueError, AttributeError):
        key = None
    if not isinstance(key, str) or not key:
        raise ProviderError("the answer held no key")
    return key
