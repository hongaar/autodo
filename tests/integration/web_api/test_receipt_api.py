"""The receipt's API (ACT-009, ACT-011, ACT-012) over the synthetic world's filed paper."""

from __future__ import annotations

import dataclasses
import warnings
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo.adapters.web.app import create_web_app
from tests.fixtures.instance import PASSWORD
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]
from tools.world import seeded


@pytest.fixture
def world(tmp_path: Path) -> Iterator[TestClient]:
    claimed = seeded(tmp_path / "state")
    site = _site(claimed.instance, claimed.clock)
    app = create_web_app(dataclasses.replace(site.context(), next_ui=True))
    client = TestClient(app, base_url=ORIGIN, client=("127.0.0.1", 50000), follow_redirects=False)
    login = {"username": "alex", "password": PASSWORD}
    assert client.post("/login", data=login, headers={"Origin": ORIGIN}).status_code == 303
    yield client
    claimed.instance.close()


def post(client: Any, path: str) -> Any:
    return client.post(path, headers={"Origin": ORIGIN})


def lines(client: Any, **query: str) -> list[dict[str, Any]]:
    answer = client.get("/api/receipt", params=query)
    assert answer.status_code == 200, answer.text
    return [line for day in answer.json()["days"] for line in day["lines"]]


@pytest.mark.spec("ACT-009.a", "ACT-009.b", "ACT-011.a", "ACT-011.c", "ACT-012.a")
def test_the_receipt_over_the_api(world: TestClient) -> None:
    every = lines(world)
    codes = {(line["code"], line["undo"]) for line in every}
    assert {("file_paper", "can"), ("backup", "never")} <= codes
    [paper] = lines(world, place="papers")
    assert (paper["titles"], paper["how"], paper["stamp"]) == (
        ["De Regenboog, trip form"],
        "own",
        "filed",
    )
    assert world.get("/api/receipt").json()["counts"]["papers"] == 1
    assert post(world, f"/api/receipt/lines/{paper['id']}/put-back").status_code == 200
    [paper] = lines(world, place="papers")
    assert (paper["undo"], paper["stamp"]) == ("done", "put_back")
    assert world.get("/api/receipt").json()["counts"]["papers"] == 0
    assert post(world, f"/api/receipt/lines/{paper['id']}/undo").status_code == 200
    assert lines(world, place="papers")[0]["undo"] == "can"
    assert all(line["how"] == "asked" for line in lines(world, how="asked"))
    backup = next(line for line in every if line["code"] == "backup")
    assert post(world, f"/api/receipt/lines/{backup['id']}/put-back").status_code == 409
    assert post(world, "/api/receipt/lines/a999/put-back").status_code == 404
    members = world.get(f"/api/receipt/lines/{paper['id']}/members").json()["lines"]
    assert [m["titles"] for m in members] == [["De Regenboog, trip form"]]
