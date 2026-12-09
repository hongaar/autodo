"""The new app and its API behind a TestClient (platform/web-api). Synthetic only."""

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
from tests.integration.web import conftest as web
from tests.integration.web.conftest import ORIGIN, Site

site = web.site
fresh = web.fresh

ENTRY = """<!doctype html>
<html lang="en">
<head><link rel="stylesheet" href="/next/assets/app.css"></head>
<body><div id="root"></div><script type="module" src="/next/assets/app.js"></script></body>
</html>
"""


def fake_build(folder: Path) -> Path:
    """What ``npm run build`` leaves behind, small: an entry page and two assets."""
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text(ENTRY, encoding="utf-8")
    (folder / "assets" / "app.js").write_text("export {};\n", encoding="utf-8")
    (folder / "assets" / "app.css").write_text("body{}\n", encoding="utf-8")
    return folder


def next_client(site: Site, built: Path | None, on: bool = True) -> TestClient:
    context = site.context()
    if built is not None:
        context = dataclasses.replace(context, next_ui=on, next_dir=built)
    else:
        context = dataclasses.replace(context, next_ui=on)
    return TestClient(
        create_web_app(context),
        base_url=ORIGIN,
        client=("127.0.0.1", 50000),
        follow_redirects=False,
    )


def log_in(site: Site, client: TestClient, name: str = "alex") -> TestClient:
    response = site.login(client, name)
    assert response.status_code == 303, response.text  # type: ignore[attr-defined]
    return client


@pytest.fixture
def built(tmp_path: Path) -> Path:
    return fake_build(tmp_path / "next")


@pytest.fixture
def app(site: Site, built: Path) -> Iterator[TestClient]:
    """``alex`` logged in to an instance with the new app switched on."""
    yield log_in(site, next_client(site, built))
