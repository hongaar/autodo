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
    picture: bool
    """Whether the user has a picture (USR-011), served by ``office.picture_of``."""
    language: Literal["en", "nl"]
    """The instance's ``region.language`` (LNG-001)."""
    time_format: Literal["24h", "12h"]
    """The instance's ``region.time_format`` (LNG-012)."""
    theme: Literal["light", "dark"] | None
    """``None`` follows the device (UIX-006)."""
    text_size: Literal["normal", "large"]
    """The user's ``look.text_size`` (UIX-030)."""
    motion: bool
    """The user's ``look.motion``: ``False`` keeps the page still (UIX-030)."""
    areas: list[Area]
    """The areas in the order of the scope tree."""
    area: int | None
    """The area in view, ``None`` for All areas."""


class AreaChoice(Model):
    area: int | None


ENDPOINTS = [
    Endpoint("shell.get", "GET", "/shell", Shell),
    Endpoint("shell.area", "PUT", "/shell/area", Done, body=AreaChoice),
    Endpoint("shell.logout", "POST", "/shell/logout", Done),
    Endpoint("shell.events", "GET", "/shell/events", None),
]
