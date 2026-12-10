"""The shell: who is here, the areas and the area in view (API-006, UIX-025 to UIX-027)."""

from __future__ import annotations

from typing import Literal

from autodo.adapters.web.api.contracts import Done, Endpoint, Model, Stock


class Area(Model):
    id: int
    name: str
    stock: Stock


class Shell(Model):
    user: str
    """The login name."""
    name: str
    """What autodo calls the user: ``you.name`` from the settings store, the login name until
    they give one (CFG-023)."""
    language: Literal["en", "nl"]
    theme: Literal["light", "dark"] | None
    """``None`` follows the device (UIX-006)."""
    areas: list[Area]
    """The areas in the order of the scope tree."""
    area: int | None
    """The area in view, ``None`` for All areas."""


class AreaChoice(Model):
    area: int | None


class StockChoice(Model):
    stock: Stock


ENDPOINTS = [
    Endpoint("shell.get", "GET", "/shell", Shell),
    Endpoint("shell.area", "PUT", "/shell/area", Done, body=AreaChoice),
    Endpoint("shell.stock", "PUT", "/shell/areas/{area}", Done, body=StockChoice),
    Endpoint("shell.logout", "POST", "/shell/logout", Done),
]
