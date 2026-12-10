"""The app and its API behind a TestClient (platform/web-api). Synthetic only."""

from __future__ import annotations

import dataclasses
import warnings
from collections.abc import Iterator
from pathlib import Path

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo.adapters.web.app import create_web_app
from tests.fixtures import site as sites
from tests.fixtures.site import ORIGIN, Site, fake_build

site = sites.site
fresh = sites.fresh


def app_client(site: Site, built: Path | None = None) -> TestClient:
    """A client of the app, served from ``built`` (a fake build) or the site's own."""
    context = site.context()
    if built is not None:
        context = dataclasses.replace(context, built=built)
    return TestClient(
        create_web_app(context),
        base_url=ORIGIN,
        client=("127.0.0.1", 50000),
        follow_redirects=False,
    )


def log_in(site: Site, client: TestClient, name: str = "alex") -> TestClient:
    response = site.login(client, name)
    assert response.status_code == 200, response.text
    return client


@pytest.fixture
def built(tmp_path: Path) -> Path:
    return fake_build(tmp_path / "built")


@pytest.fixture
def app(site: Site, built: Path) -> Iterator[TestClient]:
    """``alex`` logged in."""
    yield log_in(site, app_client(site, built))
