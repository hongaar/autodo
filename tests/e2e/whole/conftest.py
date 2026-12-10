"""The whole app in a real browser against the synthetic world (docs/redesign/push.md §5): every
scenario of the new screens that a person can see, one module per screen. Each test gets a fresh
instance seeded with the world; a test that needs more arranges it on that instance first.
Needs the built frontend: `npm run build` in frontend/ (the gate builds it)."""

from __future__ import annotations

import secrets
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta

import pytest
from playwright.sync_api import Browser, BrowserContext, Page

from autodo.instance import Instance
from autodo.ports.jobs import JobStatus
from tests.e2e.test_next_app import PHONE, WIDE, App, log_in, new_context
from tests.e2e.test_next_app import app as app  # the fixture, used by name

__all__ = ["PHONE", "WIDE", "World", "app", "world"]


@dataclass
class World:
    app: App
    browser: Browser
    contexts: list[BrowserContext]

    @property
    def instance(self) -> Instance:
        return self.app.site.instance  # type: ignore[attr-defined]

    @property
    def url(self) -> str:
        return self.app.url

    def now(self) -> datetime:
        return self.instance.clock()

    def open(
        self, at: str = "/next/", viewport: dict[str, int] | None = None, **options: object
    ) -> Page:
        """Log in as ``alex`` in a new browser and open ``at``."""
        context = new_context(self.browser, viewport=viewport or WIDE, **options)
        self.contexts.append(context)
        return log_in(context, self.url, at)

    def move_to(self, at: datetime) -> None:
        """Set the instance's clock."""
        self.app.site.clock.now = at  # type: ignore[attr-defined]

    def area(self, name: str) -> int:
        return next(a.id for a in self.instance.scopes.areas() if a.name == name)

    def refusing_mailbox(self, user: str, since: timedelta) -> None:
        """A mailbox on this computer whose server refused the login ``since`` ago."""
        instance = self.instance
        made = instance.mail.add_connection(
            "alex",
            user,
            "imap.example.com",
            "993",
            "tls",
            user,
            secrets.token_urlsafe(9),
            str(self.area("Household")),
            False,
        )
        with instance.store.session() as session:
            session.record_mail_sweep(made.id, self.now() - since, "login failed", None)

    def job(self, job: str, status: JobStatus, message: str = "") -> None:
        """A finished run of ``job`` now."""
        instance = self.instance
        with instance.store.session() as session:
            now = instance.clock()
            run = session.start_job_run(job, f"job:{job}", instance.instance_id, None, now)
            session.finish_job_run(run, status, message, now)


@pytest.fixture
def world(app: App, browser: Browser) -> Iterator[World]:
    made = World(app, browser, [])
    yield made
    for context in made.contexts:
        context.close()
