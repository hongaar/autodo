"""Each screen's contract, both sides (API-004): the answers of every implemented endpoint match it,
and the frontend's generated types follow it. Synthetic world only."""

from __future__ import annotations

import importlib
import re
import warnings
from collections.abc import Iterator
from pathlib import Path
from typing import cast

import pytest
from fastapi import FastAPI
from starlette.routing import Mount

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo.adapters.web.api import modules
from autodo.adapters.web.api.contracts import Endpoint
from autodo.adapters.web.app import create_web_app
from tests.fixtures.instance import PASSWORD
from tests.fixtures.site import ORIGIN, make_site
from tools import contract
from tools.world import load, seeded

ROOT = Path(__file__).resolve().parents[3]


def contracts() -> dict[str, list[Endpoint]]:
    return {
        name: importlib.import_module(f"{contract.PACKAGE}.{name}").ENDPOINTS
        for name in contract.screens()
    }


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    claimed = seeded(tmp_path / "state")
    site = make_site(claimed.instance, claimed.clock)
    app = create_web_app(site.context())
    test = TestClient(app, base_url=ORIGIN, client=("127.0.0.1", 50000), follow_redirects=False)
    login = {"user": load(ROOT)["user"]["login"], "password": PASSWORD, "next": ""}
    assert (
        test.post("/api/firstrun/login", json=login, headers={"Origin": ORIGIN}).status_code == 200
    )
    added = test.post(
        "/api/office/profile/phones", json={"name": "Pixel 8"}, headers={"Origin": ORIGIN}
    )
    # A phone's question for news takes its own key; every other endpoint ignores it (USR-014).
    test.headers["Authorization"] = f"Bearer {added.json()['key']}"
    yield test
    claimed.instance.close()


def mounted(test: TestClient) -> set[tuple[str, str]]:
    """Every (method, path) the API serves, from its own description of itself."""
    app = getattr(test, "app")  # noqa: B009
    api = cast(
        "FastAPI", next(r.app for r in app.routes if isinstance(r, Mount) and r.path == "/api")
    )
    paths: dict[str, dict[str, object]] = api.openapi()["paths"]
    return {(method.upper(), path) for path, item in paths.items() for method in item}


@pytest.mark.spec("API-004.a")
def test_answers_match_the_contract(client: TestClient) -> None:
    routes = mounted(client)
    declared = {(e.method, e.path) for endpoints in contracts().values() for e in endpoints}
    assert routes <= declared, f"endpoints without a contract: {sorted(routes - declared)}"
    checked = 0
    for endpoints in contracts().values():
        for e in endpoints:
            if (e.method, e.path) not in routes or e.method != "GET" or "{" in e.path:
                continue
            if e.path.startswith("/firstrun/setup"):
                continue  # answers only while the instance is unclaimed (CFG-020)
            if e.answer is None:
                continue  # an event stream, which answers until it ends (API-008)
            answer = client.get(f"/api{e.path}")
            assert answer.status_code == 200, (e.name, answer.text)
            e.answer.model_validate(answer.json())
            checked += 1
    assert checked >= 1


def test_every_endpoint_module_has_a_contract() -> None:
    for name in modules():
        module = importlib.import_module(f"autodo.adapters.web.api.{name}")
        if getattr(module, "router", None) is not None:
            assert name in contract.screens(), f"api/{name}.py has no api/contracts/{name}.py"


def test_contract_paths_belong_to_their_screen() -> None:
    for name, endpoints in contracts().items():
        for e in endpoints:
            assert e.name.startswith(f"{name}."), e.name
            assert re.match(rf"^/{name}(/|$)", e.path), e.path


@pytest.mark.spec("API-004.b")
def test_frontend_types_follow_the_contract(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert contract.run(ROOT, check=True) == 0, capsys.readouterr().out
    stale = tmp_path / contract.target("mail", tmp_path).relative_to(tmp_path)
    stale.parent.mkdir(parents=True)
    stale.write_text(contract.generate("mail").replace("sender: string", "from: string"))
    assert contract.run(tmp_path, check=True) == 1
    out = capsys.readouterr().out
    assert "contract of mail is out of date" in out
    assert contract.run(tmp_path, check=False) == 0
    assert contract.run(tmp_path, check=True) == 0
