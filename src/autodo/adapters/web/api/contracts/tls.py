"""The certificate screen at ``/tls`` (CTR-004.c): shown without login, also before setup."""

from __future__ import annotations

from autodo.adapters.web.api.contracts import Endpoint, Model


class Certificate(Model):
    fingerprint: str
    """The SHA-256 fingerprint of this computer's certificate authority."""


ENDPOINTS = [Endpoint("tls.get", "GET", "/tls", Certificate)]
