"""What a phone may ask with its own key, without a session (USR-014)."""

from __future__ import annotations

from autodo.adapters.web.api.contracts import Endpoint, Model


class News(Model):
    """Whether autodo is locked, and how many things need someone; never what they are."""

    locked: bool
    waiting: int
    marks: list[str]
    """One opaque mark per waiting thing, the same as long as that thing waits."""


ENDPOINTS = [Endpoint("phones.news", "GET", "/phones/news", News)]
