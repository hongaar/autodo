"""Who makes the changes, in Connections (SHR-012 to SHR-014): the API behind the sharing row and
its sheets, on two computers sharing one vault through a fake Google Drive. Synthetic only."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.instance import Instance
from autodo.sharing import Mode
from tests.fixtures.instance import PASSWORD, claim
from tests.fixtures.sharing import Pair, add_todo, connect_google, drivers, pair, titles
from tests.fixtures.site import ORIGIN, make_site


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pair]:
    found = pair(tmp_path)
    try:
        yield found
    finally:
        found.close()


def client(p: Pair, instance: Instance, name: str) -> TestClient:
    return make_site(instance, p.clock).logged_in(name)


def sharing(app: TestClient) -> dict[str, Any] | None:
    found = app.get("/api/office/connections")
    assert found.status_code == 200, found.text
    return found.json()["storage"]["sharing"]


def post(app: TestClient, path: str, body: object = None) -> Any:
    return app.post(path, json=body, headers={"Origin": ORIGIN})


def settle(p: Pair, *instances: Instance) -> None:
    p.clock.advance(seconds=31)
    p.tick(*instances)


@pytest.mark.spec("SHR-012.a", "SHR-004.b")
def test_asking_and_handing_over(p: Pair) -> None:
    alex, sam = client(p, p.alex, "alex"), client(p, p.sam, "sam")
    reader = sharing(sam)
    assert reader is not None
    assert (reader["state"], reader["who"], reader["machine"]) == ("reader", "alex", "alex-laptop")
    assert post(sam, "/api/office/connections/backup").status_code == 423
    assert post(sam, "/api/office/sharing/ask").is_success
    assert sharing(sam)["state"] == "asking"  # type: ignore[index]
    p.tick(p.alex)
    holder = sharing(alex)
    assert holder is not None
    assert (holder["state"], holder["who"], holder["machine"]) == ("asked", "sam", "sam-laptop")
    assert post(alex, "/api/office/sharing/hand_over").is_success
    p.tick(p.sam)
    settle(p, p.sam)
    assert p.sam.sharing.mode is Mode.HOLDER
    assert sharing(sam)["state"] == "here"  # type: ignore[index]


@pytest.mark.spec("SHR-012.b")
def test_taking_over_asks_first(p: Pair) -> None:
    sam = client(p, p.sam, "sam")
    p.clock.advance(minutes=11)
    p.tick(p.sam)
    gone = sharing(sam)
    assert gone is not None and (gone["state"], gone["machine"]) == ("holder_gone", "alex-laptop")
    unconfirmed = post(sam, "/api/office/sharing/take_over", {})
    assert (unconfirmed.status_code, unconfirmed.json()["error"]["code"]) == (422, "confirm")
    assert p.sam.sharing.mode is Mode.READER
    assert post(sam, "/api/office/sharing/take_over", {"confirm": True}).is_success
    assert p.sam.sharing.mode is Mode.CLAIMING
    assert sharing(sam)["state"] == "claiming"  # type: ignore[index]


@pytest.mark.spec("SHR-012.c")
def test_alone(tmp_path: Path) -> None:
    claimed = claim(tmp_path / "solo", cloud_drivers=drivers(*_google(tmp_path)))
    try:
        connect_google(claimed.instance)
        claimed.instance.run_job("sync")
        app = make_site(claimed.instance, claimed.clock).logged_in("alex")
        assert sharing(app) is None
    finally:
        claimed.instance.close()


def _google(tmp_path: Path) -> tuple[Any, Path]:
    from tests.fixtures.fake_drive import FakeGoogle

    return FakeGoogle(), tmp_path / "solo-proton"


def fork(p: Pair) -> None:
    """sam takes over from a vanished alex and publishes; alex, offline, kept working."""
    p.clock.advance(minutes=11)
    p.tick(p.sam)
    p.sam.sharing.take_over("sam")
    settle(p, p.sam)
    add_todo(p.sam, "synthetic todo on sam's branch")
    p.sam.run_job("sync")
    add_todo(p.alex, "synthetic todo on alex's branch")
    p.tick(p.alex)
    p.tick(p.sam)


@pytest.mark.spec("SHR-013.a", "SHR-013.b")
def test_two_versions(p: Pair) -> None:
    fork(p)
    sam = client(p, p.sam, "sam")
    found = sharing(sam)
    assert found is not None and found["state"] == "two_versions"
    versions = {v["machine"]: v for v in found["versions"]}
    assert set(versions) == {"alex-laptop", "sam-laptop"}
    assert all({"papers", "mails", "payments", "at"} <= set(v) for v in versions.values())
    picked = post(sam, "/api/office/sharing/choose", {"stem": versions["sam-laptop"]["stem"]})
    assert picked.is_success
    assert p.sam.sharing.mode is Mode.HOLDER
    after = sharing(sam)
    assert after is not None and after["state"] == "here"
    (aside,) = after["set_aside"]
    assert aside["machine"] == "alex-laptop"
    gone = post(sam, "/api/office/sharing/set_aside/delete", {"stem": aside["stem"]})
    assert gone.is_success
    assert sharing(sam)["set_aside"] == []  # type: ignore[index]


@pytest.fixture
def other(p: Pair, tmp_path: Path) -> Iterator[Instance]:
    """Another vault in the same Google account, of the user ``kim``."""
    kim = claim(
        tmp_path / "kim", p.clock, user="kim", cloud_drivers=drivers(p.google, tmp_path / "kp")
    ).instance
    kim.sharing.note_user("kim")
    kim.rename("kim", "kim-laptop")
    add_todo(kim, "synthetic todo in kim's vault")
    connect_google(kim, "kim")
    kim.run_job("sync")
    yield kim
    kim.close()


@pytest.mark.spec("SHR-014.a")
def test_replacing_from_the_sheet(p: Pair, other: Instance) -> None:
    alex = client(p, p.alex, "alex")
    found = alex.get("/api/office/sharing/other/google_drive").json()
    assert found["vaults"] == [{"id": other.keys.vault_id, "users": ["kim"]}]
    body = {"vault": other.keys.vault_id, "user": "kim", "password": PASSWORD, "acknowledge": True}
    assert post(alex, "/api/office/sharing/other/google_drive", body).is_success
    p.alex.login("kim", PASSWORD)
    assert titles(p.alex) == ["synthetic todo in kim's vault"]


@pytest.mark.spec("SHR-014.b")
def test_unsaved_changes_need_the_acknowledgement(p: Pair, other: Instance) -> None:
    add_todo(p.alex, "synthetic change not synced")
    alex = client(p, p.alex, "alex")
    assert alex.get("/api/office/sharing/other/google_drive").json()["unsaved"] is True
    body = {"vault": other.keys.vault_id, "user": "kim", "password": PASSWORD}
    refused = post(alex, "/api/office/sharing/other/google_drive", body)
    assert (refused.status_code, refused.json()["error"]["code"]) == (422, "unsaved")
    assert p.alex.keys.vault_id != other.keys.vault_id
    acknowledged = {**body, "acknowledge": True}
    assert post(alex, "/api/office/sharing/other/google_drive", acknowledged).is_success
    p.alex.login("kim", PASSWORD)
    assert titles(p.alex) == ["synthetic todo in kim's vault"]
